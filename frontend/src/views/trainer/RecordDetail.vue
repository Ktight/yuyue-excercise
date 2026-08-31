<script setup lang="ts">
import axios from 'axios'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'

import { studentFeedbacksApi, type StudentFeedback } from '@/api/modules/feedback'
import { classMediaApi, classRecordsApi, classTemplatesApi, type ClassMedia, type ClassRecord } from '@/api/modules/training'
import { schedulesApi, type CourseSchedule } from '@/api/modules/courses'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import TrainerPageScaffold from '@/components/trainer/TrainerPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'

const route=useRoute(),router=useRouter(),auth=useAuthStore()
const record=ref<ClassRecord|null>(null),schedule=ref<CourseSchedule|null>(null),media=ref<ClassMedia[]>([]),feedback=ref<StudentFeedback|null>(null)
const coreLoading=ref(false),scheduleLoading=ref(false),mediaLoading=ref(false),feedbackLoading=ref(false)
const coreError=ref(''),scheduleError=ref(''),mediaError=ref(''),feedbackError=ref('')
const savingTemplate=ref(false),mediaWriting=ref(false),failedMediaIds=ref(new Set<string>())
let coreGeneration=0,scheduleGeneration=0,mediaGeneration=0,feedbackGeneration=0

const isAdmin=computed(()=>route.path.startsWith('/admin'))
const pageId=computed(()=>String(route.meta.pageId??(isAdmin.value?'ADM34':'T13')))
const back=computed(()=>isAdmin.value?'/admin/class-records':'/trainer/records')
const currentId=computed(()=>String(route.params.id??''))
const canRead=computed(()=>auth.user?.role==='trainer'&&!isAdmin.value)
const scheduleMaintainable=computed(()=>schedule.value?.id===record.value?.schedule_id&&(schedule.value?.status==='published'||schedule.value?.status==='completed')&&schedule.value.trainer_id===auth.user?.id)
const canEdit=computed(()=>canRead.value&&record.value?.id===currentId.value&&record.value.trainer_id===auth.user?.id&&scheduleMaintainable.value)

function errorMessage(error:unknown,fallback:string) {
  if(!axios.isAxiosError(error)||!error.response)return fallback
  if(error.response.status===401)return'登录状态已失效，请重新登录'
  if(error.response.status===403)return'当前账号无权执行此操作'
  if(error.response.status===404)return'记录不存在或已不在当前训练师范围'
  if(error.response.status===409)return'记录状态已变化，请刷新后重试'
  return fallback
}
function mediaSource(item:ClassMedia) {
  if(item.storage_state!=='available'||failedMediaIds.value.has(item.id))return''
  return item.media_type==='image'?(item.thumbnail_access_url||item.access_url||''):(item.access_url||'')
}
function mediaState(item:ClassMedia){if(item.storage_state==='uploading')return{label:'处理中',retry:false};if(item.storage_state==='pending_delete')return{label:'等待删除',retry:false};if(item.storage_state==='upload_failed')return{label:'上传失败',retry:true};return{label:'可查看',retry:!mediaSource(item)}}
function markMediaFailed(id:string){failedMediaIds.value=new Set([...failedMediaIds.value,id])}

async function loadCore(id=currentId.value) {
  if(!canRead.value||!id)return false
  const generation=++coreGeneration
  coreLoading.value=true;coreError.value=''
  try {
    const next=await classRecordsApi.get(id)
    if(generation!==coreGeneration||id!==currentId.value)return false
    if(next.id!==id||next.trainer_id!==auth.user?.id){record.value=null;coreError.value='档案不存在或已不在当前训练师范围';return false}
    record.value=next;return true
  } catch(error) {
    if(generation===coreGeneration&&id===currentId.value)coreError.value=errorMessage(error,'档案加载失败，请稍后重试')
    return false
  } finally {if(generation===coreGeneration)coreLoading.value=false}
}
async function loadSchedule(item=record.value,id=currentId.value){if(!item||item.id!==id)return false;const generation=++scheduleGeneration;scheduleLoading.value=true;scheduleError.value='';try{const next=await schedulesApi.getDetail(item.schedule_id);if(generation!==scheduleGeneration||id!==currentId.value||record.value?.id!==id)return false;if(next.id!==item.schedule_id||next.trainer_id!==auth.user?.id){schedule.value=null;scheduleError.value='场次事实无法确认，档案暂时只读';return false}schedule.value=next;return true}catch(error){if(generation===scheduleGeneration&&id===currentId.value)scheduleError.value=errorMessage(error,'场次事实暂时无法读取，档案保持只读');return false}finally{if(generation===scheduleGeneration)scheduleLoading.value=false}}
async function loadMedia(id=currentId.value) {
  if(!canRead.value||!id)return false
  const generation=++mediaGeneration
  mediaLoading.value=true;mediaError.value=''
  try {
    const next=await classMediaApi.list(id)
    if(generation!==mediaGeneration||id!==currentId.value)return false
    media.value=next;failedMediaIds.value=new Set();return true
  } catch(error) {
    if(generation===mediaGeneration&&id===currentId.value)mediaError.value=errorMessage(error,'媒体加载失败，请稍后重试')
    return false
  } finally {if(generation===mediaGeneration)mediaLoading.value=false}
}
async function loadFeedback(id=currentId.value) {
  if(!canRead.value||!id)return false
  const generation=++feedbackGeneration
  feedbackLoading.value=true;feedbackError.value=''
  try {
    const results=await studentFeedbacksApi.list({class_record_id:Number(id)})
    if(generation!==feedbackGeneration||id!==currentId.value)return false
    const matching=results.filter(item=>String(item.class_record_id)===id)
    if(results.length!==matching.length||matching.length>1){feedback.value=null;feedbackError.value='反馈数据暂时无法确认，请重试';return false}
    feedback.value=matching[0]??null;return true
  } catch(error) {
    if(generation===feedbackGeneration&&id===currentId.value)feedbackError.value=errorMessage(error,'反馈加载失败，请稍后重试')
    return false
  } finally {if(generation===feedbackGeneration)feedbackLoading.value=false}
}
async function loadAll(id=currentId.value){if(!await loadCore(id))return;await loadSchedule(record.value,id);if(id!==currentId.value)return;void loadMedia(id);void loadFeedback(id)}
async function refreshMedia() {
  if(mediaWriting.value||!canRead.value)return
  mediaWriting.value=true
  try{await loadMedia()}finally{mediaWriting.value=false}
}
async function recheckOwnership() {
  if(!canEdit.value)return false
  const id=currentId.value
  try {
    const latest=await classRecordsApi.get(id)
    if(id!==currentId.value||latest.id!==id||latest.trainer_id!==auth.user?.id)return false
    const latestSchedule=await schedulesApi.getDetail(latest.schedule_id)
    if(latestSchedule.id!==latest.schedule_id||latestSchedule.trainer_id!==auth.user?.id||!(latestSchedule.status==='published'||latestSchedule.status==='completed'))return false
    record.value=latest;schedule.value=latestSchedule;return true
  } catch(error){showToast(errorMessage(error,'无法确认档案归属，请稍后重试'));return false}
}
async function reorderMedia(item:ClassMedia,direction:-1|1){if(mediaWriting.value||!canEdit.value)return;const index=media.value.findIndex(value=>value.id===item.id),target=index+direction;if(index<0||target<0||target>=media.value.length)return;const recordId=currentId.value;mediaWriting.value=true;try{if(!await recheckOwnership())return;const first=media.value[index],second=media.value[target];const [updatedFirst,updatedSecond]=await Promise.all([classMediaApi.update(recordId,first.id,{sort_order:second.sort_order}),classMediaApi.update(recordId,second.id,{sort_order:first.sort_order})]);if(recordId!==currentId.value)return;const replacements=new Map([[updatedFirst.id,updatedFirst],[updatedSecond.id,updatedSecond]]);media.value=media.value.map(value=>replacements.get(value.id)??value).sort((a,b)=>a.sort_order-b.sort_order);showToast('媒体顺序已保存')}catch(error){showToast(errorMessage(error,'媒体顺序保存失败'));await loadMedia(recordId)}finally{mediaWriting.value=false}}
async function saveTemplate() {
  if(!record.value||!canEdit.value||savingTemplate.value)return
  const name=window.prompt('模板名称',`${record.value.theme}模板`)?.trim()
  if(!name)return
  savingTemplate.value=true
  try {
    await classTemplatesApi.create({name,scope:'personal',pose_sequence:structuredClone(record.value.pose_sequence),notes_template:record.value.trainer_notes})
    showToast('已复制为个人模板，后续修改互不影响')
  } catch(error){showToast(errorMessage(error,'保存个人模板失败'))}
  finally{savingTemplate.value=false}
}
async function editCaption(item:ClassMedia) {
  if(mediaWriting.value||!canEdit.value||!media.value.some(value=>value.id===item.id))return
  const recordId=currentId.value
  const caption=window.prompt('媒体说明',item.caption)?.trim()
  if(caption===undefined)return
  mediaWriting.value=true
  try {
    if(!await recheckOwnership())return
    const current=media.value.find(value=>value.id===item.id)
    if(!current)return
    const updated=await classMediaApi.update(recordId,current.id,{caption})
    if(recordId===currentId.value&&record.value?.id===recordId)media.value=media.value.map(candidate=>candidate.id===updated.id?updated:candidate)
    showToast('媒体说明已保存')
  } catch(error){showToast(errorMessage(error,'媒体说明保存失败'))}
  finally{mediaWriting.value=false}
}
async function removeMedia(item:ClassMedia) {
  if(mediaWriting.value||!canEdit.value||!media.value.some(value=>value.id===item.id))return
  const recordId=currentId.value
  mediaWriting.value=true
  try {
    await showConfirmDialog({title:'删除课时媒体',message:`确定删除“${item.caption||item.original_filename}”吗？删除失败时可稍后重试。`})
    if(!await recheckOwnership())return
    const current=media.value.find(value=>value.id===item.id)
    if(!current)return
    await classMediaApi.remove(recordId,current.id)
    if(recordId===currentId.value)media.value=media.value.filter(candidate=>candidate.id!==current.id)
    showToast('媒体已删除')
  } catch(error){if(axios.isAxiosError(error))showToast(errorMessage(error,'媒体删除失败，可稍后重试'))}
  finally{mediaWriting.value=false}
}

watch(()=>[currentId.value,canRead.value] as const,([id,readable],previous)=>{
  const previousId=previous?.[0]
  if(!readable){coreGeneration++;scheduleGeneration++;mediaGeneration++;feedbackGeneration++;coreLoading.value=false;scheduleLoading.value=false;mediaLoading.value=false;feedbackLoading.value=false;return}
  if(previousId&&previousId!==id){record.value=null;schedule.value=null;media.value=[];feedback.value=null;coreError.value='';scheduleError.value='';mediaError.value='';feedbackError.value='';failedMediaIds.value=new Set()}
  void loadAll(id)
},{immediate:true})
</script>

<template>
  <TrainerPageScaffold :page-id="pageId" available title="课时档案详情" kicker="训练事实" description="查看一名学员本次训练内容和私有课时媒体；媒体地址仅用于当前查看。" :back-to="back">
    <p v-if="!canRead" class="pending-note">当前角色不能查看训练师课时档案。</p>
    <template v-else>
      <p v-if="coreLoading&&record">正在刷新档案…</p>
      <p v-if="coreError" role="alert">{{coreError}} <button type="button" :disabled="coreLoading" @click="loadCore()">重试档案</button></p>
      <p v-if="coreLoading&&!record">正在加载档案…</p>
      <template v-if="record">
        <header class="panel row"><div><strong>{{record.student_name}} · {{record.theme}}</strong><small>{{schedule?.course_name||'正在核对课程'}} · {{record.class_date}} · {{record.store_name}} · {{record.trainer_name}}</small></div><span>{{record.status==='completed'?'已完成':'草稿'}} · {{record.completion_rating??'—'}}/5</span></header>
        <p v-if="scheduleLoading" role="status">正在核对场次事实…</p><p v-if="scheduleError" class="pending-note" role="alert">{{scheduleError}} <button type="button" :disabled="scheduleLoading" @click="loadSchedule()">重试场次</button></p><p v-if="schedule?.status==='cancelled'" class="pending-note">本场已取消，档案内容保留为只读，不能修订或维护媒体。</p>
        <div class="split" style="margin-top:12px"><div class="stack"><section class="panel"><h2>体式序列</h2><details v-for="([key,label]) in [['warmup','热身'],['main','主体'],['cooldown','放松']]" :key="key" open><summary>{{label}}（{{record.pose_sequence[key as keyof typeof record.pose_sequence].length}}）</summary><div v-for="(pose,i) in record.pose_sequence[key as keyof typeof record.pose_sequence]" :key="i" class="pose"><strong>{{pose.name}} · {{pose.duration}} 分钟</strong><small>{{[pose.notes,pose.variations,pose.assists].filter(Boolean).join(' · ')||'无补充'}}</small></div></details></section><section class="panel"><h2>评语与作业</h2><p>{{record.trainer_notes||'无评语'}}</p><p><strong>课后作业：</strong>{{record.homework||'无'}}</p><p><strong>改进标签：</strong>{{record.improvement_tags.join('、')||'无'}}</p><p><strong>下次重点：</strong>{{record.next_focus||'无'}}</p></section></div>
          <aside class="stack"><section class="panel"><h2>私有课时媒体（{{media.length}}/20）</h2><p v-if="mediaLoading">{{media.length?'正在刷新媒体…':'正在加载媒体…'}}</p><p v-if="mediaError" role="alert">{{mediaError}} <button type="button" :disabled="mediaWriting||mediaLoading" @click="refreshMedia">重试媒体</button></p><p v-if="!mediaLoading&&!mediaError&&!media.length">暂无媒体</p><figure v-for="(item,index) in media" :key="item.id" :data-storage-state="item.storage_state"><img v-if="item.media_type==='image'&&mediaSource(item)" :src="mediaSource(item)" :alt="item.caption||item.original_filename" @error="markMediaFailed(item.id)"><video v-else-if="item.media_type==='video'&&mediaSource(item)" :src="mediaSource(item)" controls preload="metadata" @error="markMediaFailed(item.id)"></video><p v-else-if="item.storage_state==='uploading'" class="media-state">媒体处理中，请稍候</p><p v-else-if="item.storage_state==='pending_delete'" class="media-state">媒体等待删除，无需重复操作</p><button v-else type="button" class="media-retry" :data-testid="`retry-media-${item.id}`" :disabled="mediaWriting||mediaLoading" @click="refreshMedia">{{item.storage_state==='upload_failed'?'上传失败，重新获取状态':'媒体地址已失效，重新获取'}}</button><figcaption>{{item.caption||item.original_filename}} · {{mediaState(item).label}}</figcaption><div v-if="canEdit" class="toolbar"><button type="button" :disabled="mediaWriting||index===0" @click="reorderMedia(item,-1)">上移</button><button type="button" :disabled="mediaWriting||index===media.length-1" @click="reorderMedia(item,1)">下移</button><button type="button" :disabled="mediaWriting" @click="editCaption(item)">编辑说明</button><button type="button" :disabled="mediaWriting" @click="removeMedia(item)">删除媒体</button></div></figure><p class="pending-note">图片和视频的查看地址会定期更新；失效后可安全重新获取。</p></section><section class="panel"><h2>学员反馈</h2><p v-if="feedbackLoading">{{feedback?'正在刷新反馈…':'正在加载反馈…'}}</p><p v-if="feedbackError" role="alert">{{feedbackError}} <button type="button" :disabled="feedbackLoading" @click="loadFeedback()">重试反馈</button></p><template v-else-if="feedback"><p>训练感受：{{({easy:'轻松',moderate:'适中',hard:'吃力'} as const)[feedback.feeling]}}</p><p>{{feedback.improvement_note||'未填写改善感受'}}</p><p>{{feedback.comment||'未填写补充说明'}}</p><div v-if="feedback.photos.length" class="toolbar"><PrivateMediaImage v-for="photo in feedback.photos" :key="photo" :reference="photo" alt="学员反馈图片"/></div></template><p v-else-if="!feedbackLoading">该课时暂无学员反馈</p><p class="pending-note">训练师只能查看，不能代学员修改或删除。</p></section><section v-if="canEdit" class="panel stack"><button type="button" @click="router.push(`/trainer/records/${record.id}/edit`)">修订档案</button><button type="button" :disabled="savingTemplate" @click="saveTemplate">保存为个人模板</button><p class="pending-note">已完成档案可修订，但不可退回草稿或删除。</p></section></aside>
        </div>
      </template>
    </template>
  </TrainerPageScaffold>
</template>

<style scoped>header small,.pose small{display:block;color:#758178;margin-top:4px}details{padding:10px 0;border-bottom:1px solid #edf1ee}.pose{padding:8px 12px}figure{margin:10px 0;padding-bottom:10px;border-bottom:1px solid #edf1ee}figure img,figure video{width:100%;max-height:260px;object-fit:cover;border-radius:10px}figcaption{color:#6d7971;margin:4px 0}.media-retry{display:grid;place-items:center;width:100%;min-height:120px;border:1px dashed #c8d3cb;border-radius:10px;color:#647168;background:#f7faf8}</style>
