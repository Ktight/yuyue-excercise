<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'
import { courseTemplatesApi, type CourseTemplate } from '@/api/modules/courses'
import { classTemplatesApi, type ClassTemplate, type ClassTemplateScope, type LifecycleStatus } from '@/api/modules/training'
import TrainerPageScaffold from '@/components/trainer/TrainerPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'

const route=useRoute(),auth=useAuthStore()
const items=ref<ClassTemplate[]>([]),courses=ref<CourseTemplate[]>([])
const loading=ref(true),refreshing=ref(false),coursesLoading=ref(true),coursesRefreshing=ref(false)
const errorMessage=ref(''),courseError=ref(''),notice=ref(''),busyId=ref('')
const scope=ref<''|ClassTemplateScope>(''),status=ref<''|LifecycleStatus>(''),courseTemplateId=ref('')
let listGeneration=0,courseGeneration=0
const pageId=computed(()=>String(route.meta.pageId||'T14'))
const isTrainer=computed(()=>auth.user?.role==='trainer')
const hasFilters=computed(()=>Boolean(scope.value||status.value||courseTemplateId.value))
const visibleCourses=computed(()=>courses.value.filter(item=>item.company_id===auth.user?.company_id&&item.status==='active'))

function safeError(error:unknown,fallback:string){
  if(!axios.isAxiosError(error)||!error.response)return'无法连接服务器，请稍后重试。'
  const code=error.response.data?.error?.code
  const stable:Record<string,string>={class_template_name_conflict:'同一范围内已存在同名模板。',class_template_must_be_disabled:'请先停用模板再删除。',class_template_has_history:'模板已有历史档案引用，不能删除。',class_template_unavailable:'该模板当前不可用。'}
  if(stable[code])return stable[code]
  if(error.response.status===401)return'登录状态已失效，请重新登录。'
  if(error.response.status===403)return'当前账号无权维护这份模板。'
  if(error.response.status===404)return'模板不存在或已不在当前范围。'
  if(error.response.status===409)return'模板状态已变化，请刷新后重试。'
  return fallback
}
function visible(item:ClassTemplate){
  if(item.company_id!==auth.user?.company_id||!['active','disabled'].includes(item.status))return false
  if(item.scope==='personal')return item.creator_id===auth.user?.id
  return item.scope==='company_shared'&&item.status==='active'
}
function manageable(item:ClassTemplate){return isTrainer.value&&item.company_id===auth.user?.company_id&&item.scope==='personal'&&item.creator_id===auth.user?.id&&['active','disabled'].includes(item.status)}
function listParams(){return{...(scope.value?{scope:scope.value}:{}),...(status.value?{status:status.value}:{}),...(courseTemplateId.value&&visibleCourses.value.some(item=>item.id===courseTemplateId.value)?{course_template_id:Number(courseTemplateId.value)}:{})}}
async function loadCourses(){
  if(!isTrainer.value){coursesLoading.value=false;return false}
  const generation=++courseGeneration,first=!courses.value.length;coursesLoading.value=first;coursesRefreshing.value=!first;courseError.value=''
  try{const result=await courseTemplatesApi.getList({status:'active'});if(generation!==courseGeneration)return false;courses.value=result.filter(item=>item.company_id===auth.user?.company_id&&item.status==='active');if(courseTemplateId.value&&!courses.value.some(item=>item.id===courseTemplateId.value)){courseTemplateId.value='';++listGeneration;void load()}return true}
  catch{if(generation===courseGeneration)courseError.value='课程选项暂时无法读取，可单独重试。';return false}
  finally{if(generation===courseGeneration){coursesLoading.value=false;coursesRefreshing.value=false}}
}
async function load(){
  if(!isTrainer.value){loading.value=false;return false}
  const generation=++listGeneration,first=!items.value.length;loading.value=first;refreshing.value=!first;errorMessage.value=''
  try{const result=await classTemplatesApi.list(listParams());if(generation!==listGeneration)return false;items.value=result.filter(visible);return true}
  catch(error){if(generation===listGeneration)errorMessage.value=safeError(error,'模板暂时无法加载，请稍后重试。');return false}
  finally{if(generation===listGeneration){loading.value=false;refreshing.value=false}}
}
async function rereadAfterConflict(id:string){
  try{const current=await classTemplatesApi.get(id);if(visible(current)){const index=items.value.findIndex(item=>item.id===id);if(index>=0)items.value.splice(index,1,current);else items.value.push(current)}else items.value=items.value.filter(item=>item.id!==id)}catch{/* 保留未确认前的当前行，由列表重读决定最终状态。 */}
  return load()
}
async function setStatus(item:ClassTemplate,next:LifecycleStatus){
  if(!manageable(item)||busyId.value||!['active','disabled'].includes(next)||item.status===next)return
  busyId.value=item.id;errorMessage.value='';notice.value=''
  try{const latest=await classTemplatesApi.get(item.id);if(latest.id!==item.id||!manageable(latest)||!['active','disabled'].includes(latest.status)){errorMessage.value='模板归属或状态已变化，未执行操作。';return}if(latest.status===next){const index=items.value.findIndex(value=>value.id===item.id);if(index>=0)items.value.splice(index,1,latest);notice.value='模板状态已同步。';return}const saved=await classTemplatesApi.update(item.id,{status:next});if(saved.id!==item.id||!manageable(saved)||saved.status!==next){await rereadAfterConflict(item.id);errorMessage.value='模板写入结果无法确认，已重新核对当前事实。';return}const index=items.value.findIndex(value=>value.id===item.id);if(index>=0)items.value.splice(index,1,saved);showToast(next==='disabled'?'模板已停用':'模板已启用');const refreshed=await load();if(!refreshed)notice.value='状态已保存，但列表刷新失败，请重试刷新。'}
  catch(error){const message=safeError(error,'模板状态暂时无法更新。');if(axios.isAxiosError(error)&&[404,409].includes(error.response?.status??0))await rereadAfterConflict(item.id);errorMessage.value=message}
  finally{busyId.value=''}
}
async function remove(item:ClassTemplate){
  if(!manageable(item)||busyId.value||item.status!=='disabled')return
  busyId.value=item.id
  try{try{await showConfirmDialog({title:'删除停用模板',message:'仅未被历史档案引用的停用模板可以删除。删除后不可恢复。'})}catch{return}
    errorMessage.value='';notice.value='';const latest=await classTemplatesApi.get(item.id)
    if(latest.id!==item.id||!manageable(latest)||latest.status!=='disabled'){errorMessage.value='模板最新状态不允许删除，已保留当前模板。';return}
    await classTemplatesApi.remove(item.id);items.value=items.value.filter(value=>value.id!==item.id);showToast('模板已删除');const refreshed=await load();if(!refreshed)notice.value='模板已删除，但列表刷新失败，请重试刷新。'
  }catch(error){const message=safeError(error,'该模板暂时无法删除，请稍后重试。');if(axios.isAxiosError(error)&&[404,409].includes(error.response?.status??0))await rereadAfterConflict(item.id);errorMessage.value=message}finally{busyId.value=''}
}
function clearFilters(){scope.value='';status.value='';courseTemplateId.value='';void load()}
onMounted(()=>{if(isTrainer.value){void loadCourses();void load()}else{loading.value=false;coursesLoading.value=false}})
watch(()=>route.fullPath,()=>{if(isTrainer.value){void loadCourses();void load()}})
</script>

<template>
  <TrainerPageScaffold available :page-id="pageId" title="课时模板" kicker="快速备课" description="套用模板时会复制一份独立内容，之后修改模板不会改变既有档案。">
    <p v-if="!isTrainer" class="error" role="alert">当前角色不能使用训练师课时模板。</p>
    <template v-else>
      <section class="panel filters" aria-label="模板筛选">
        <label>范围<select v-model="scope"><option value="">全部</option><option value="personal">我的模板</option><option value="company_shared">公司共享</option></select></label>
        <label>状态<select v-model="status"><option value="">全部</option><option value="active">启用</option><option value="disabled">停用</option></select></label>
        <label>关联课程<select v-model="courseTemplateId" data-testid="course-filter" :disabled="coursesLoading"><option value="">全部课程</option><option v-for="item in visibleCourses" :key="item.id" :value="item.id">{{item.name}}</option></select></label>
        <button type="button" :disabled="refreshing" @click="load">{{refreshing?'筛选中…':'筛选'}}</button><button v-if="hasFilters" type="button" @click="clearFilters">清除筛选</button>
        <router-link to="/trainer/class-templates/new"><button type="button">新建个人模板</button></router-link>
      </section>
      <p v-if="courseError" class="error" role="status">{{courseError}} <button data-testid="retry-courses" type="button" @click="loadCourses">重试课程选项</button></p><p v-else-if="coursesRefreshing" role="status">正在刷新课程选项…</p>
      <p v-if="errorMessage" class="error" role="alert">{{errorMessage}} <button type="button" @click="load">重试模板列表</button></p><p v-if="notice" class="notice" role="status">{{notice}}</p>
      <section class="panel list-panel"><p v-if="loading">正在加载模板…</p><p v-else-if="refreshing" role="status">正在刷新模板，当前列表暂时保留…</p><div v-if="!loading&&!items.length" class="empty"><strong>{{hasFilters?'没有符合筛选条件的模板':'还没有课时模板'}}</strong><p>{{hasFilters?'请调整或清除筛选条件。':'可以先新建一份个人模板。'}}</p></div><div v-else-if="!loading" class="list"><article v-for="item in items" :key="item.id" class="row" :data-template-status="item.status"><div><strong>{{item.name}}</strong><small>{{item.scope==='personal'?'个人模板':'公司共享'}} · {{item.course_template_name||'不限课程'}}</small><span class="status">{{item.status==='active'?'启用':'停用'}}</span></div><div v-if="manageable(item)" class="actions"><router-link :to="`/trainer/class-templates/${item.id}/edit`"><button type="button">编辑</button></router-link><button v-if="item.status==='active'" type="button" :disabled="Boolean(busyId)" @click="setStatus(item,'disabled')">停用</button><template v-else><button type="button" :disabled="Boolean(busyId)" @click="setStatus(item,'active')">启用</button><button type="button" :disabled="Boolean(busyId)" @click="remove(item)">删除</button></template></div><span v-else class="readonly">只读</span></article></div></section>
    </template>
  </TrainerPageScaffold>
</template>

<style scoped>.filters{display:grid;grid-template-columns:repeat(3,minmax(130px,1fr)) auto auto auto;gap:10px;align-items:end}.filters label{display:grid;gap:5px}.filters a,.actions a{text-decoration:none}.list-panel{margin-top:12px}.row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center}.row small{display:block;color:#6b7280;margin-top:4px}.status,.readonly{display:inline-block;margin-top:7px;padding:3px 8px;border:1px solid #e5e7eb;border-radius:999px;background:#f8f9fa;font-size:12px}.row[data-template-status="disabled"] .status{background:#f3f4f6;color:#6b7280}.actions{display:flex;gap:8px;flex-wrap:wrap}.error{color:#991b1b}.notice{color:#374151}.empty p{margin-bottom:0;color:#6b7280}@media(max-width:720px){.filters{grid-template-columns:1fr 1fr}.filters label:first-child{grid-column:1/-1}.row{grid-template-columns:1fr}}
</style>
