<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showToast } from 'vant'
import { courseTemplatesApi, type CourseTemplate } from '@/api/modules/courses'
import { classTemplatesApi, emptyPoseSequence, type ClassTemplate, type ClassTemplateCreate, type ClassTemplateUpdate, type PoseSequence } from '@/api/modules/training'
import PoseSequenceEditor from '@/components/training/PoseSequenceEditor.vue'
import TrainerPageScaffold from '@/components/trainer/TrainerPageScaffold.vue'
import { useUnsavedChangesGuard } from '@/composables/useUnsavedChangesGuard'
import { useAuthStore } from '@/stores/auth'

type FormState={name:string;course_template_id:string;pose_sequence:PoseSequence;notes_template:string;status:'active'|'disabled'}
const route=useRoute(),router=useRouter(),auth=useAuthStore()
const saving=ref(false),loading=ref(true),coursesLoading=ref(true),coursesRefreshing=ref(false),writeLocked=ref(false)
const courses=ref<CourseTemplate[]>([]),loaded=ref<ClassTemplate|null>(null),errorMessage=ref(''),courseError=ref(''),notice=ref('')
const fieldErrors=reactive<Record<string,string>>({}),baseline=ref(''),serverBaseline=ref<ClassTemplateUpdate>({}),bypassDirty=ref(false)
let loadGeneration=0,courseGeneration=0,lastIdentity=''
const rawId=computed(()=>String(route.params.id??'')),isCreate=computed(()=>route.name==='trainer-class-template-create'||!rawId.value||rawId.value==='new')
const routeIdentity=computed(()=>isCreate.value?'new':`edit:${rawId.value}`),isTrainer=computed(()=>auth.user?.role==='trainer')
const editable=computed(()=>isTrainer.value&&(isCreate.value||Boolean(loaded.value)))
const form=reactive<FormState>({name:'',course_template_id:'',pose_sequence:emptyPoseSequence(),notes_template:'',status:'active'})
const plainPose=()=>JSON.parse(JSON.stringify(form.pose_sequence)) as PoseSequence
const plainValues=():ClassTemplateUpdate=>({name:form.name.trim(),course_template_id:form.course_template_id?Number(form.course_template_id):null,pose_sequence:plainPose(),notes_template:form.notes_template.trim(),status:form.status})
const snapshot=()=>JSON.stringify(plainValues()),dirty=computed(()=>Boolean(baseline.value)&&snapshot()!==baseline.value)
useUnsavedChangesGuard(dirty,bypassDirty)

function safeError(error:unknown,fallback:string){
  if(!axios.isAxiosError(error)||!error.response)return'无法连接服务器，请保留输入后重试。'
  const code=error.response.data?.error?.code
  const stable:Record<string,string>={class_template_name_conflict:'同一范围内已存在同名模板。',class_template_unavailable:'该模板当前不可用。',class_template_must_be_disabled:'请先停用模板再继续。',class_template_has_history:'模板已有历史档案引用，不能删除。'}
  if(stable[code])return stable[code]
  if(error.response.status===401)return'登录状态已失效，请重新登录。'
  if(error.response.status===403)return'当前账号无权维护这份模板。'
  if(error.response.status===404)return'模板不存在或已不在当前范围。'
  if(error.response.status===409)return'模板状态已变化，当前输入已保留。'
  return fallback
}
function assignFieldErrors(error:unknown){Object.keys(fieldErrors).forEach(key=>delete fieldErrors[key]);if(!axios.isAxiosError(error)||error.response?.status!==400)return;const fields=error.response.data?.error?.details?.fields as Record<string,unknown>|undefined;const safe:Record<string,string>={name:'请检查模板名称。',course_template_id:'请选择当前公司启用的课程。',pose_sequence:'请检查体式分组、名称和时长。',notes_template:'请检查评语初稿。',status:'请选择有效的模板状态。'};for(const key of Object.keys(fields??{}))if(safe[key])fieldErrors[key]=safe[key]}
function validOwned(item:ClassTemplate){return item.id===rawId.value&&item.company_id===auth.user?.company_id&&item.scope==='personal'&&item.creator_id===auth.user?.id&&['active','disabled'].includes(item.status)}
function courseValid(){return!form.course_template_id||courses.value.some(item=>item.id===form.course_template_id&&item.company_id===auth.user?.company_id&&item.status==='active')}
function poseValid(){const value=form.pose_sequence;if(!value||typeof value!=='object'||Object.keys(value).sort().join(',')!=='cooldown,main,warmup')return false;return(['warmup','main','cooldown'] as const).every(group=>Array.isArray(value[group])&&value[group].every(item=>item&&typeof item==='object'&&Object.keys(item).sort().join(',')==='assists,duration,name,notes,variations'&&typeof item.name==='string'&&Boolean(item.name.trim())&&typeof item.duration==='number'&&Number.isFinite(item.duration)&&item.duration>0&&typeof item.notes==='string'&&typeof item.variations==='string'&&typeof item.assists==='string'))}
function validate(){Object.keys(fieldErrors).forEach(key=>delete fieldErrors[key]);if(!form.name.trim()||form.name.trim().length>120)fieldErrors.name='模板名称需为 1 到 120 个字符。';if(!poseValid())fieldErrors.pose_sequence='体式必须包含热身、主体、放松三组，并填写有效名称和时长。';if(!courseValid())fieldErrors.course_template_id='请选择当前公司启用的课程。';if(!['active','disabled'].includes(form.status))fieldErrors.status='请选择有效的模板状态。';return!Object.keys(fieldErrors).length}
function valuesFrom(item:ClassTemplate):ClassTemplateUpdate{return{name:item.name,course_template_id:item.course_template_id?Number(item.course_template_id):null,pose_sequence:JSON.parse(JSON.stringify(item.pose_sequence)),notes_template:item.notes_template,status:item.status}}
function hydrate(item:ClassTemplate){loaded.value=item;const values=valuesFrom(item);Object.assign(form,{...values,course_template_id:values.course_template_id==null?'':String(values.course_template_id)});serverBaseline.value=values}
function resetRoute(){loaded.value=null;writeLocked.value=false;errorMessage.value='';notice.value='';Object.keys(fieldErrors).forEach(key=>delete fieldErrors[key]);Object.assign(form,{name:'',course_template_id:'',pose_sequence:emptyPoseSequence(),notes_template:'',status:'active'});baseline.value='';serverBaseline.value={};bypassDirty.value=false}
async function loadCourses(){if(!isTrainer.value){coursesLoading.value=false;return false}const generation=++courseGeneration,first=!courses.value.length;coursesLoading.value=first;coursesRefreshing.value=!first;courseError.value='';try{const result=await courseTemplatesApi.getList({status:'active'});if(generation!==courseGeneration)return false;courses.value=result.filter(item=>item.company_id===auth.user?.company_id&&item.status==='active');return true}catch{if(generation===courseGeneration)courseError.value='课程选项暂时无法读取，可单独重试。';return false}finally{if(generation===courseGeneration){coursesLoading.value=false;coursesRefreshing.value=false}}}
async function load(){
  const identity=routeIdentity.value,changed=identity!==lastIdentity,saved=!changed&&baseline.value?JSON.parse(JSON.stringify(form)) as FormState:null;if(changed){lastIdentity=identity;resetRoute()}
  const generation=++loadGeneration;loading.value=true;errorMessage.value='';if(!isTrainer.value){loading.value=false;errorMessage.value='当前角色不能维护个人课时模板。';return false}
  void loadCourses()
  try{if(isCreate.value){if(!saved)baseline.value=snapshot();return true}const item=await classTemplatesApi.get(rawId.value);if(generation!==loadGeneration)return false;if(!validOwned(item)){writeLocked.value=true;errorMessage.value='该模板不属于当前训练师或已不在当前公司，当前页面只读。';return false}hydrate(item);if(saved)Object.assign(form,saved);else baseline.value=snapshot();return true}
  catch(error){if(generation===loadGeneration){errorMessage.value=safeError(error,'模板暂时无法加载，请稍后重试。');if(!isCreate.value)writeLocked.value=true}return false}
  finally{if(generation===loadGeneration)loading.value=false}
}
function changedKeys(current:ClassTemplateUpdate,base:ClassTemplateUpdate){return(Object.keys(current) as Array<keyof ClassTemplateUpdate>).filter(key=>JSON.stringify(current[key])!==JSON.stringify(base[key]))}
async function save(){
  if(saving.value||!isTrainer.value||!editable.value||!validate())return
  saving.value=true;errorMessage.value='';notice.value='';const draft=plainValues()
  try{if(isCreate.value){const payload:ClassTemplateCreate={name:draft.name!,scope:'personal',course_template_id:draft.course_template_id??null,pose_sequence:JSON.parse(JSON.stringify(draft.pose_sequence)) as PoseSequence,notes_template:draft.notes_template};await classTemplatesApi.create(payload)}else{
      let latest:ClassTemplate;try{latest=await classTemplatesApi.get(rawId.value)}catch(error){writeLocked.value=true;errorMessage.value=safeError(error,'保存前无法确认模板事实，当前输入已保留。');return}
      if(!validOwned(latest)){writeLocked.value=true;errorMessage.value='模板归属或状态已变化，当前输入已保留但不能继续保存。';return}
      const initialChanged=changedKeys(draft,serverBaseline.value),latestValues=valuesFrom(latest),patch:ClassTemplateUpdate={}
      for(const key of initialChanged)if(JSON.stringify(draft[key])!==JSON.stringify(latestValues[key]))Object.assign(patch,{[key]:draft[key]})
      if(!Object.keys(patch).length){hydrate(latest);baseline.value=snapshot();notice.value='已同步模板的最新内容，没有需要保存的变化。';return}
      serverBaseline.value=latestValues;const saved=await classTemplatesApi.update(rawId.value,patch),expectedStatus=(patch.status??latest.status) as 'active'|'disabled'
      if(!validOwned(saved)||saved.status!==expectedStatus){writeLocked.value=true;errorMessage.value='模板写入结果无法确认，当前输入已保留，请重新核对模板。';return}
      hydrate(saved)
    }
    baseline.value=snapshot();bypassDirty.value=true;showToast('模板已保存');await router.push('/trainer/class-templates')
  }catch(error){assignFieldErrors(error);errorMessage.value=safeError(error,'模板暂时无法保存，请保留输入后重试。');if(axios.isAxiosError(error)&&[404,409].includes(error.response?.status??0)&&!isCreate.value){try{const current=await classTemplatesApi.get(rawId.value);if(!validOwned(current))writeLocked.value=true}catch{writeLocked.value=true}}}
  finally{saving.value=false}
}
onMounted(load);watch(()=>route.fullPath,()=>{void load()})
</script>

<template>
  <TrainerPageScaffold available page-id="T15" :title="isCreate?'新建课时模板':'编辑课时模板'" kicker="结构化备课" description="个人模板仅本人维护；公司共享模板只能查看和套用。" back-to="/trainer/class-templates">
    <p v-if="loading">正在加载模板事实…</p><template v-else><p v-if="errorMessage" class="error" role="alert">{{errorMessage}} <button v-if="isTrainer" type="button" @click="load">重新核对模板</button></p><p v-if="notice" role="status">{{notice}}</p><p v-if="courseError" class="error" role="status">{{courseError}} <button type="button" @click="loadCourses">重试课程选项</button></p><p v-else-if="coursesRefreshing" role="status">正在刷新课程选项…</p>
      <section v-if="!editable" class="panel readonly"><strong>此模板当前只读</strong><p>归属、公司或状态事实未确认时不能保存。</p></section>
      <form v-else class="panel stack" @submit.prevent="save"><div class="form-grid"><label>模板名称<input v-model="form.name" data-testid="template-name" maxlength="120" :disabled="writeLocked" required><small v-if="fieldErrors.name">{{fieldErrors.name}}</small></label><label>关联课程模板<select v-model="form.course_template_id" data-testid="course-select" :disabled="coursesLoading||writeLocked"><option value="">不限课程</option><option v-for="item in courses" :key="item.id" :value="item.id">{{item.name}}</option></select><small v-if="fieldErrors.course_template_id">{{fieldErrors.course_template_id}}</small></label><label v-if="!isCreate">状态<select v-model="form.status" :disabled="writeLocked"><option value="active">启用</option><option value="disabled">停用</option></select><small v-if="fieldErrors.status">{{fieldErrors.status}}</small></label><label class="full">评语初稿<textarea v-model="form.notes_template" data-testid="notes-template" :disabled="writeLocked"></textarea><small v-if="fieldErrors.notes_template">{{fieldErrors.notes_template}}</small></label></div><PoseSequenceEditor v-model="form.pose_sequence" :disabled="saving||writeLocked"/><small v-if="fieldErrors.pose_sequence">{{fieldErrors.pose_sequence}}</small><button type="submit" :disabled="saving||writeLocked">{{saving?'保存中…':'保存模板'}}</button></form>
    </template>
  </TrainerPageScaffold>
</template>

<style scoped>.error{color:#a33f3f}.readonly p{margin-bottom:0;color:#758178}small{display:block;color:#a33f3f}</style>
