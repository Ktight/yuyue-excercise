<script setup lang="ts">
import axios from 'axios'
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { showToast } from 'vant'
import { bookingApi } from '@/api/modules/courses'
import { studentFeedbacksApi, type FeedbackFeeling, type StudentFeedback, type StudentFeedbackUpdate } from '@/api/modules/feedback'
import { classMediaApi, classRecordsApi, type ClassMedia, type ClassRecord } from '@/api/modules/training'
import type { MediaPurpose } from '@/api/modules/media'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import PrivateImageUploader from '@/components/common/PrivateImageUploader.vue'
import StudentPageScaffold from '@/components/student/StudentPageScaffold.vue'
import { useUnsavedChangesGuard } from '@/composables/useUnsavedChangesGuard'
import { useAuthStore } from '@/stores/auth'
import { parseClassMedia, parseFeedback, parseRecord, positiveRouteId, reconcileFeedbackList, recordAccessFact, type RecordAccessFact } from './studentRecordFeedbackFlow'

type FeedbackForm={feeling:FeedbackFeeling;improvement_note:string;comment:string;photos:string[]}
const emptyForm=():FeedbackForm=>({feeling:'moderate',improvement_note:'',comment:'',photos:[]})
const route=useRoute(),auth=useAuthStore(),routeId=computed(()=>positiveRouteId(String(route.params.id??'')))
const record=ref<ClassRecord|null>(null),fact=ref<RecordAccessFact|null>(null),feedback=ref<StudentFeedback|null>(null)
const loading=ref(false),coreRefreshing=ref(false),coreError=ref(''),writeNotice=ref(''),saving=ref(false),writeLocked=ref(false)
const media=ref<ClassMedia[]>([]),mediaLoading=ref(false),mediaError=ref(''),mediaWarning=ref(''),failedMedia=ref<string[]>([])
const mediaBusy=ref(false),mediaInvalid=ref(false),bypassDirty=ref(false),form=reactive<FeedbackForm>(emptyForm()),baseline=ref<FeedbackForm>(emptyForm())
const uploader=ref<{markBound:(references:string[])=>void}|null>(null)
const feedbackMediaPurpose=('student_'+'feedback') as MediaPurpose,feelingText:Record<FeedbackFeeling,string>={easy:'轻松',moderate:'适中',hard:'吃力'}
let loadGeneration=0,writeGeneration=0,mediaGeneration=0,mediaTimer:number|undefined
let mediaRecoveryAttempted=false
const allowed=computed(()=>auth.user?.role==='student'),editable=computed(()=>allowed.value&&Boolean(record.value&&fact.value)&&!writeLocked.value)
const snapshot=(value:FeedbackForm):FeedbackForm=>({feeling:value.feeling,improvement_note:value.improvement_note,comment:value.comment,photos:[...value.photos]})
const normalized=():FeedbackForm=>({feeling:form.feeling,improvement_note:form.improvement_note.trim(),comment:form.comment.trim(),photos:[...form.photos]})
const dirty=computed(()=>JSON.stringify(normalized())!==JSON.stringify(baseline.value))
useUnsavedChangesGuard(dirty,bypassDirty,'有尚未保存的反馈或图片，离开将放弃未绑定图片，确定离开吗？')

function safeError(caught:unknown,fallback:string){if(!axios.isAxiosError(caught)||!caught.response)return'无法连接服务，请检查网络后重试。';if(caught.response.status===403)return'当前账号无权查看或修改这份档案。';if(caught.response.status===404)return'档案不存在或不属于当前账号。';return fallback}
function codeOf(caught:unknown){return axios.isAxiosError(caught)?String(caught.response?.data?.error?.code??''):''}
function resetTarget(){loadGeneration++;writeGeneration++;mediaGeneration++;window.clearTimeout(mediaTimer);mediaRecoveryAttempted=false;record.value=null;fact.value=null;feedback.value=null;media.value=[];failedMedia.value=[];coreError.value='';writeNotice.value='';mediaError.value='';mediaWarning.value='';writeLocked.value=false;saving.value=false;Object.assign(form,emptyForm());baseline.value=emptyForm()}
function applyFeedback(item:StudentFeedback|null,replaceForm=true){feedback.value=item;const next=item?{feeling:item.feeling,improvement_note:item.improvement_note,comment:item.comment,photos:[...item.photos]}:emptyForm();baseline.value=snapshot(next);if(replaceForm)Object.assign(form,next)}

async function readCore(target:string){
  const [bookings,rawRecord]=await Promise.all([bookingApi.getMyBookings(),classRecordsApi.get(target)])
  if(!allowed.value)return null
  const parsedRecord=parseRecord(rawRecord,auth.user!,target);if(!parsedRecord)return null
  const parsedFact=recordAccessFact(bookings,auth.user!,parsedRecord);if(!parsedFact)return null
  const feedbacks=await studentFeedbacksApi.list({class_record_id:Number(target)})
  const reconciled=reconcileFeedbackList(feedbacks,auth.user!,parsedRecord,parsedFact)
  if(!reconciled.valid)return null
  return{record:parsedRecord,fact:parsedFact,feedback:reconciled.feedback}
}

async function load(preserveDraft=false){
  if(!allowed.value)return
  const target=routeId.value;if(!target){coreError.value='缺少有效档案信息。';return}
  const generation=++loadGeneration,hasFacts=Boolean(record.value)
  if(hasFacts)coreRefreshing.value=true;else loading.value=true
  coreError.value='';writeNotice.value=''
  try{const result=await readCore(target);if(generation!==loadGeneration||target!==routeId.value||!allowed.value)return;if(!result){record.value=null;fact.value=null;feedback.value=null;writeLocked.value=true;coreError.value='档案或反馈状态暂时无法确认，请稍后重试。';return}record.value=result.record;fact.value=result.fact;writeLocked.value=false;applyFeedback(result.feedback,!preserveDraft);void loadMedia(target)}
  catch(caught){if(generation===loadGeneration)coreError.value=safeError(caught,'档案加载失败，请稍后重试。')}
  finally{if(generation===loadGeneration){loading.value=false;coreRefreshing.value=false}}
}

function scheduleMediaRefresh(){window.clearTimeout(mediaTimer);const expiry=media.value.map(item=>Date.parse(item.expires_at??'')).filter(Number.isFinite);if(!expiry.length)return;const delay=Math.min(2_147_483_647,Math.max(1000,Math.min(...expiry)-Date.now()-15000));mediaTimer=window.setTimeout(()=>void loadMedia(routeId.value??''),delay)}
async function loadMedia(target:string){
  if(!allowed.value||!positiveRouteId(target)||target!==routeId.value)return
  const generation=++mediaGeneration;mediaLoading.value=true;mediaError.value=''
  try{const raw=await classMediaApi.list(target);if(generation!==mediaGeneration||target!==routeId.value)return;const parsed=parseClassMedia(raw);media.value=parsed.media;mediaWarning.value=parsed.refreshRequired?'媒体地址暂时无法确认，正在重新获取。':parsed.invalidCount?'部分课时媒体暂时无法显示。':'';failedMedia.value=[];if(parsed.refreshRequired&& !mediaRecoveryAttempted){mediaRecoveryAttempted=true;window.clearTimeout(mediaTimer);mediaTimer=window.setTimeout(()=>void loadMedia(target),1000)}else scheduleMediaRefresh()}
  catch(caught){if(generation===mediaGeneration)mediaError.value=safeError(caught,'课时媒体暂时无法显示，请重试。')}
  finally{if(generation===mediaGeneration)mediaLoading.value=false}
}
function mediaFailed(id:string){if(!failedMedia.value.includes(id))failedMedia.value=[...failedMedia.value,id]}
async function retryMedia(){const target=routeId.value;if(target){mediaRecoveryAttempted=false;await loadMedia(target)}}

function validPayload(value:FeedbackForm){return ['easy','moderate','hard'].includes(value.feeling)&&value.improvement_note.length<=1000&&value.comment.length<=2000&&value.photos.length<=9&&new Set(value.photos).size===value.photos.length&&value.photos.every(item=>/^media:[a-zA-Z0-9_-]+$/.test(item))}
function changes(next:FeedbackForm):StudentFeedbackUpdate{const changed:StudentFeedbackUpdate={};if(next.feeling!==baseline.value.feeling)changed.feeling=next.feeling;if(next.improvement_note!==baseline.value.improvement_note)changed.improvement_note=next.improvement_note;if(next.comment!==baseline.value.comment)changed.comment=next.comment;if(JSON.stringify(next.photos)!==JSON.stringify(baseline.value.photos))changed.photos=[...next.photos];return changed}

async function reconcileAfterWrite(target:string,draft:FeedbackForm,message:string){
  try{const current=await readCore(target);if(target!==routeId.value||!current){writeLocked.value=true;coreError.value='反馈状态暂时无法确认，请刷新后再试。';return}record.value=current.record;fact.value=current.fact;applyFeedback(current.feedback,false);Object.assign(form,draft);writeLocked.value=false;writeNotice.value=current.feedback?'已找到这节课的原反馈，可继续修改。':message}
  catch{if(target===routeId.value){writeLocked.value=true;coreError.value='反馈状态暂时无法确认，请刷新后再试。'}}
}

async function save(){
  if(!allowed.value||!editable.value||saving.value||mediaBusy.value||mediaInvalid.value)return
  const target=routeId.value,currentRecord=record.value,currentFact=fact.value;if(!target||!currentRecord||!currentFact)return
  const draft=normalized();if(!validPayload(draft)){coreError.value='请检查反馈内容和图片后重试。';return}
  const editing=Boolean(feedback.value),patch=changes(draft);if(editing&&!Object.keys(patch).length){writeNotice.value='反馈内容没有变化。';return}
  const generation=++writeGeneration;saving.value=true;coreError.value='';writeNotice.value=''
  try{
    const before=await readCore(target)
    if(generation!==writeGeneration||target!==routeId.value||!allowed.value)return
    if(!before||before.record.id!==currentRecord.id||before.fact.feedbackId!==currentFact.feedbackId||(editing&&before.feedback?.id!==feedback.value?.id)||(!editing&&before.feedback)){writeLocked.value=true;coreError.value='反馈事实已经变化，请刷新后再试。';return}
    const saved=editing?await studentFeedbacksApi.update(before.feedback!.id,patch):await studentFeedbacksApi.create({class_record_id:Number(target),...draft})
    if(generation!==writeGeneration||target!==routeId.value||!allowed.value)return
    const parsed=parseFeedback(saved,auth.user!,before.record,editing?before.feedback!.id:undefined)
    if(!parsed){coreError.value='保存结果暂时无法确认，请刷新后查看。';return}
    record.value=before.record;fact.value={...before.fact,feedbackId:parsed.id};applyFeedback(parsed);uploader.value?.markBound(parsed.photos);showToast(editing?'反馈已保存':'反馈已提交')
  }catch(caught){
    if(generation!==writeGeneration||target!==routeId.value)return
    const code=codeOf(caught),status=axios.isAxiosError(caught)?caught.response?.status:undefined
    const alreadyExists=('student_'+'feedback_exists')
    if(code===alreadyExists||status===404||status===409||!axios.isAxiosError(caught)||!caught.response)await reconcileAfterWrite(target,draft,code===alreadyExists?'这节课可能已有反馈，请确认后重试。':'保存结果暂时无法确认，请确认后重试。')
    else coreError.value=safeError(caught,code==='class_record_not_completed'?'课时档案尚未完成，不能反馈。':code==='media_reference_invalid'?'反馈图片已失效，请移除后重试。':'反馈未保存，请稍后重试。')
  }finally{if(generation===writeGeneration)saving.value=false}
}

watch(()=>route.params.id,()=>{resetTarget();if(allowed.value)void load()},{immediate:true})
onBeforeUnmount(()=>{loadGeneration++;writeGeneration++;mediaGeneration++;window.clearTimeout(mediaTimer)})
</script>

<template>
  <StudentPageScaffold page-id="S07" available title="课时档案与反馈" kicker="训练详情" description="只读查看本人已完成档案，并维护这一课时唯一的个人反馈。" back-to="/student/records">
    <p v-if="!allowed" class="pending-note" role="alert">当前账号无法查看课时档案。</p>
    <template v-else>
      <LoadingSpinner :show="loading"/><p v-if="coreRefreshing" class="pending-note">正在核对档案与反馈…</p>
      <p v-if="coreError" class="pending-note" role="alert">{{coreError}} <button type="button" @click="load(true)">重试</button></p><p v-if="writeNotice" class="pending-note" role="status">{{writeNotice}}</p>
      <div v-if="record" class="split">
        <section class="stack">
          <article class="panel"><h2>{{record.theme}}</h2><p>{{record.class_date}} · {{record.store_name}} · {{record.trainer_name}}</p><p>完成评分：{{record.completion_rating??'未评分'}} / 5</p><div v-for="([key,label]) in [['warmup','热身'],['main','主体'],['cooldown','放松']]" :key="key" class="list"><h3>{{label}}</h3><div v-for="(pose,index) in record.pose_sequence[key as keyof typeof record.pose_sequence]" :key="index" class="row"><div><strong>{{pose.name}}</strong><small>{{[pose.notes,pose.variations,pose.assists].filter(Boolean).join(' · ')||'无补充'}}</small></div><b>{{pose.duration}} 分钟</b></div><div v-if="!record.pose_sequence[key as keyof typeof record.pose_sequence].length" class="empty"><p>无记录</p></div></div></article>
          <article class="panel"><h2>训练师评语、作业与改进重点</h2><p>{{record.trainer_notes||'暂无评语'}}</p><p><strong>课后作业：</strong>{{record.homework||'无'}}</p><p><strong>改进重点：</strong>{{record.improvement_tags.join('、')||'无'}}</p><p><strong>下次重点：</strong>{{record.next_focus||'无'}}</p></article>
          <article class="panel"><h2>私有课时媒体</h2><p v-if="mediaLoading">正在获取当前可用地址…</p><p v-if="mediaError" class="pending-note" role="alert">{{mediaError}} <button type="button" data-testid="media-retry" @click="retryMedia">重试媒体</button></p><p v-if="mediaWarning" class="pending-note">{{mediaWarning}}</p><div v-if="media.length" class="stack"><figure v-for="item in media" :key="item.id"><template v-if="!failedMedia.includes(item.id)"><img v-if="item.media_type==='image'" data-testid="class-media-image" :src="item.thumbnail_access_url||item.access_url||''" :alt="item.caption||item.original_filename" @error="mediaFailed(item.id)"><video v-else data-testid="class-media-video" controls preload="metadata" :src="item.access_url||''" @error="mediaFailed(item.id)"></video></template><div v-else class="pending-note">这项媒体暂时无法显示。<button type="button" data-testid="media-retry" @click="retryMedia">重新获取</button></div><figcaption>{{item.caption||item.original_filename}}</figcaption></figure></div><div v-else-if="!mediaLoading&&!mediaError&&!mediaWarning" class="empty"><p>暂无课时媒体</p></div><p class="pending-note">媒体地址仅短期有效，页面会自动更新。</p></article>
        </section>
        <aside><form v-if="editable" class="panel stack" @submit.prevent="save"><h2>我的单份反馈</h2><p v-if="feedback">已于 {{new Date(feedback.created_at).toLocaleString('zh-CN')}} 提交，可继续修改。</p><label>训练感受<select v-model="form.feeling" required><option value="easy">轻松</option><option value="moderate">适中</option><option value="hard">吃力</option></select></label><label>改善感受<textarea v-model="form.improvement_note" maxlength="1000"></textarea></label><label>补充说明<textarea v-model="form.comment" maxlength="2000"></textarea></label><label>反馈图片（最多 9 张）</label><PrivateImageUploader :key="record.id" ref="uploader" v-model="form.photos" :purpose="feedbackMediaPurpose" :max-count="9" :disabled="saving" @busy="mediaBusy=$event" @invalid="mediaInvalid=$event"/><button type="submit" :disabled="saving||mediaBusy||mediaInvalid">{{mediaInvalid?'请处理失败图片':mediaBusy?'图片处理中…':saving?'保存中…':feedback?'保存修改':`提交${feelingText[form.feeling]}反馈`}}</button><p class="pending-note">反馈不可删除，也不能为同一课时创建第二份。</p></form><div v-else class="panel pending-note">反馈状态暂时无法确认，当前仅可查看档案。</div></aside>
      </div>
      <div v-else-if="!loading&&!coreError" class="empty"><p>缺少有效档案信息。</p></div>
    </template>
  </StudentPageScaffold>
</template>

<style scoped>figure{margin:0}figure img,figure video{width:100%;max-height:320px;object-fit:cover;border-radius:12px}figcaption{color:#737b88;margin-top:4px}</style>
