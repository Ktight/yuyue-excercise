<script setup lang="ts">
import axios from 'axios'
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'

import type { MembershipKind } from '@/api/modules/members'
import { usersApi, type AuthenticatedUser } from '@/api/modules/auth'
import { storesApi, type Store } from '@/api/modules/companies'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import { useAuthStore } from '@/stores/auth'
import AdminErrorNotice from './AdminErrorNotice.vue'
import type { AdminHttpFeedback } from './httpFeedback'
import { registrationApplicationsApi, type RegistrationApplication, type RegistrationApplicationFilters, type RegistrationApplicationStatus } from './registrationApplicationsApi'

const props=defineProps<{mode:'list'|'review'}>()
const route=useRoute(),router=useRouter(),auth=useAuthStore()
const loading=ref(true),refreshing=ref(false),loaded=ref(false),storesLoading=ref(false),decisionLocked=ref(false),syncRequired=ref(false),feedback=ref<AdminHttpFeedback|null>(null),storeFeedback=ref<AdminHttpFeedback|null>(null)
const applications=ref<RegistrationApplication[]>([]),application=ref<RegistrationApplication>(),trainers=ref<AuthenticatedUser[]>([]),storeOptions=ref<Store[]>([])
const filters=reactive({q:'',status:'' as RegistrationApplicationStatus|'',home_store_id:''})
const activeFilters=ref<RegistrationApplicationFilters>({})
const approval=reactive({membership_kind:'count' as MembershipKind,membership_starts_on:'',membership_expires_on:'',membership_balance:0,primary_trainer_id:''})
const rejectionReason=ref('')
const fieldErrors=reactive<Record<string,string>>({}),baseline=ref(''),allowLeave=ref(false)
const applicationId=computed(()=>String(route.params.id??route.params.applicationId??''))
const canReview=computed(()=>['company_admin','store_manager'].includes(auth.user?.role??'')&&application.value?.status==='pending')
const actionsDisabled=computed(()=>decisionLocked.value||syncRequired.value)
const hasActiveFilters=computed(()=>Boolean(activeFilters.value.q||activeFilters.value.status||activeFilters.value.home_store_id))
const statusText:Record<RegistrationApplicationStatus,string>={pending:'待审核',approved:'已通过',rejected:'已拒绝'}
const referenceName=(value:RegistrationApplication['company'])=>value.name||`ID ${value.id??'—'}`
const dateTime=(value:string|null)=>value?new Date(value).toLocaleString('zh-CN'):'—'
const membershipKinds=new Set<MembershipKind>(['count','month','quarter','year','stored_value'])
const approvalFields=new Set(['membership_kind','membership_starts_on','membership_expires_on','membership_balance','primary_trainer_id'])
let loadGeneration=0,detailGeneration=0,storeGeneration=0

function filterParams():RegistrationApplicationFilters{const result:RegistrationApplicationFilters={};const q=filters.q.trim();if(q)result.q=q;if(filters.status)result.status=filters.status;if(filters.home_store_id&&/^\d+$/.test(filters.home_store_id)&&Number(filters.home_store_id)>0)result.home_store_id=Number(filters.home_store_id);return result}
function snapshot(){return JSON.stringify({approval:{...approval},rejectionReason:rejectionReason.value})}
function updateBaseline(){baseline.value=snapshot()}
const dirty=computed(()=>Boolean(props.mode==='review'&&canReview.value&&baseline.value&&snapshot()!==baseline.value))
function clearFieldErrors(){for(const key of Object.keys(fieldErrors))delete fieldErrors[key]}
function validIsoDate(value:string){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;const parsed=new Date(`${value}T00:00:00Z`);return!Number.isNaN(parsed.getTime())&&parsed.toISOString().slice(0,10)===value}
function errorEnvelope(error:unknown){
  if(!error||typeof error!=='object'||!('response' in error))return{}
  const response=(error as {response?:{data?:unknown}}).response
  const data=response?.data as {error?:{code?:unknown;details?:{field?:unknown;fields?:Record<string,unknown>}}}|undefined
  return data?.error??{}
}
function errorCode(error:unknown){const code=errorEnvelope(error).code;return typeof code==='string'?code:''}
function mapFieldErrors(error:unknown,kind:'approve'|'reject'){
  const response=error&&typeof error==='object'&&'response' in error?(error as {response?:{data?:unknown}}).response:undefined
  const data=response?.data as {error?:{details?:{field?:unknown;fields?:Record<string,unknown>}}}|undefined
  const details=data?.error?.details,fields=details?.fields??{}
  if(kind==='approve'){
    for(const key of approvalFields)if(key in fields)fieldErrors[key]='请检查此项填写。'
  }else if('reason' in fields)fieldErrors.reason='请检查拒绝原因。'
  if(typeof details?.field==='string'&&(kind==='approve'?approvalFields.has(details.field):details.field==='reason'))fieldErrors[details.field]='请检查此项填写。'
}
function safeFeedback(error:unknown,operation:'list'|'detail'|'approve'|'reject'):AdminHttpFeedback{
  const pending=operation==='list'?'暂时无法更新申请列表，现有内容已保留。':operation==='detail'?'暂时无法更新申请详情，请稍后重试。':'审核决定未提交，当前填写已保留。'
  if(!axios.isAxiosError(error)||!error.response)return{status:'network',title:'网络连接失败',message:pending,action:'retry'}
  const status=error.response.status,code=errorCode(error)
  if(status===400){if(operation==='approve'||operation==='reject')mapFieldErrors(error,operation);return{status,title:operation==='list'?'筛选条件不可用':'请检查填写内容',message:operation==='list'?'请清空筛选后重试。':'部分内容格式不正确，请修改标出的字段。',action:operation==='list'?'retry':'edit'}}
  if(status===401)return{status,title:'会话已失效',message:'请重新登录后继续。',action:'login'}
  if(status===403)return{status,title:'当前范围无权操作',message:operation==='list'?'无法查看该范围的注册申请。':'无法在当前管理范围内处理该申请。',action:'back'}
  if(status===404)return{status,title:'申请不存在或不可见',message:'申请可能已变化，请返回列表刷新后再试。',action:'back'}
  if(status===409){const known:Record<string,string>={account_already_exists:'该手机号已经注册，不能再次创建学员账号。',company_not_operational:'所属公司当前不可运营，暂时不能批准申请。',home_store_not_operational:'申请主门店当前不可运营，暂时不能批准申请。'};return{status,title:'审核状态发生冲突',message:known[code]??'当前申请状态或关联资料已变化，请刷新后重试。',action:'retry'}}
  return{status,title:'服务暂不可用',message:pending,action:'retry'}
}
async function loadList(options:{background?:boolean;filters?:RegistrationApplicationFilters}={}){
  const generation=++loadGeneration,background=Boolean(options.background&&loaded.value)
  if(background)refreshing.value=true;else loading.value=true
  feedback.value=null
  try{const params=options.filters??activeFilters.value,result=await registrationApplicationsApi.getList(params);if(generation!==loadGeneration)return false;applications.value=result;activeFilters.value={...params};loaded.value=true;return true}
  catch(error){if(generation!==loadGeneration)return false;feedback.value=safeFeedback(error,'list');return false}
  finally{if(generation===loadGeneration){loading.value=false;refreshing.value=false}}
}
async function loadStoreOptions(){
  const generation=++storeGeneration;storesLoading.value=true;storeFeedback.value=null
  try{const result=await storesApi.getList();if(generation!==storeGeneration)return false;storeOptions.value=result;if(filters.home_store_id&&!result.some(item=>item.id===filters.home_store_id))filters.home_store_id='';return true}
  catch(error){
    if(generation!==storeGeneration)return false
    if(!axios.isAxiosError(error)||!error.response)storeFeedback.value={status:'network',title:'门店选项加载失败',message:'申请列表与其他筛选仍可使用，请稍后重新加载门店选项。',action:'retry'}
    else if(error.response.status===401)storeFeedback.value={status:401,title:'会话已失效',message:'请重新登录后继续。',action:'login'}
    else if(error.response.status===403)storeFeedback.value={status:403,title:'当前范围无权查看门店',message:'无法读取当前管理范围的门店选项。',action:'back'}
    else storeFeedback.value={status:error.response.status,title:'门店选项暂不可用',message:'申请列表与其他筛选仍可使用，请稍后重新加载门店选项。',action:'retry'}
    return false
  }finally{if(generation===storeGeneration)storesLoading.value=false}
}
async function loadDetail(options:{background?:boolean;unlockOnSuccess?:boolean}={}){
  const generation=++detailGeneration,background=Boolean(options.background&&application.value)
  if(background)refreshing.value=true;else loading.value=true
  feedback.value=null
  try{
    if(!/^\d+$/.test(applicationId.value))throw new Error('missing-id')
    const next=await registrationApplicationsApi.getDetail(applicationId.value)
    const writablePending=['company_admin','store_manager'].includes(auth.user?.role??'')&&next.status==='pending'
    const nextTrainers=writablePending?(await usersApi.getList({role:'trainer'})).filter(item=>item.status==='active'):[]
    if(generation!==detailGeneration)return false
    application.value=next;trainers.value=nextTrainers
    loaded.value=true
    const terminal=next.status==='approved'||next.status==='rejected'
    if(!baseline.value||terminal){updateBaseline();if(terminal)allowLeave.value=true}
    if(options.unlockOnSuccess){
      if(terminal)syncRequired.value=false
      else{syncRequired.value=true;feedback.value={status:409,title:'审核终态尚未确认',message:'最新详情仍为待审核。请稍后刷新，确认已通过或已拒绝后才能继续。',action:'retry'}}
    }
    return !options.unlockOnSuccess||terminal
  }catch(error){if(generation!==detailGeneration)return false;feedback.value=error instanceof Error&&error.message==='missing-id'?{status:404,title:'缺少申请标识',message:'请从注册申请列表进入。',action:'back'}:safeFeedback(error,'detail');return false}
  finally{if(generation===detailGeneration){loading.value=false;refreshing.value=false}}
}
async function load(){if(props.mode==='review')return loadDetail({unlockOnSuccess:syncRequired.value});const [listed]=await Promise.all([loadList(),loadStoreOptions()]);return listed}
async function applyFilters(){return loadList({background:true,filters:filterParams()})}
async function clearFilters(){filters.q='';filters.status='';filters.home_store_id='';return loadList({background:true,filters:{}})}
async function refresh(){
  if(props.mode==='list')return loadList({background:true,filters:activeFilters.value})
  const wasSyncRequired=syncRequired.value,result=await loadDetail({background:true,unlockOnSuccess:true})
  if(wasSyncRequired&&result)showToast('审核状态已同步')
  return result
}
function validateApproval(){
  clearFieldErrors()
  if(!membershipKinds.has(approval.membership_kind))fieldErrors.membership_kind='请选择有效卡类型。'
  if(!validIsoDate(approval.membership_starts_on))fieldErrors.membership_starts_on='请选择有效的开始日期。'
  if(!validIsoDate(approval.membership_expires_on))fieldErrors.membership_expires_on='请选择有效的到期日期。'
  if(!fieldErrors.membership_starts_on&&!fieldErrors.membership_expires_on&&approval.membership_starts_on>approval.membership_expires_on)fieldErrors.membership_expires_on='到期日期不能早于开始日期。'
  if(!Number.isInteger(approval.membership_balance)||approval.membership_balance<0)fieldErrors.membership_balance='初始余额必须是非负整数。'
  if(['month','quarter','year'].includes(approval.membership_kind)&&approval.membership_balance!==0)fieldErrors.membership_balance='周期卡初始余额必须为 0。'
  if(approval.primary_trainer_id&&!trainers.value.some(item=>item.id===approval.primary_trainer_id))fieldErrors.primary_trainer_id='请选择当前范围内的正常训练师。'
  return Object.keys(fieldErrors).length===0
}
async function reconcileReviewed(){
  syncRequired.value=true
  const synced=await loadDetail({background:true,unlockOnSuccess:true})
  if(synced)showToast('审核状态已同步')
  else if(feedback.value?.title!=='审核终态尚未确认')feedback.value={status:409,title:'需要刷新审核状态',message:'未能确认最新审核结果。请成功刷新详情后再继续，当前填写已保留。',action:'retry'}
}
async function handleDecisionError(error:unknown,kind:'approve'|'reject'){
  if(axios.isAxiosError(error)&&error.response?.status===409&&errorCode(error)==='registration_already_reviewed'){await reconcileReviewed();return}
  feedback.value=safeFeedback(error,kind)
}
async function approve(){
  if(!canReview.value||actionsDisabled.value||!validateApproval())return
  decisionLocked.value=true;let confirmed=false
  try{
    await showConfirmDialog({title:'批准注册申请',message:'批准后将完整创建学员账号、档案和会员权益；已通过不可恢复为待审核。'});confirmed=true
    feedback.value=null
    application.value=await registrationApplicationsApi.approve(applicationId.value,{membership_kind:approval.membership_kind,membership_starts_on:approval.membership_starts_on,membership_expires_on:approval.membership_expires_on,membership_balance:approval.membership_balance,...(approval.primary_trainer_id?{primary_trainer_id:Number(approval.primary_trainer_id)}:{})})
    updateBaseline();allowLeave.value=true;showToast('注册申请已批准')
  }catch(error){if(confirmed)await handleDecisionError(error,'approve')}
  finally{decisionLocked.value=false}
}
async function reject(){
  if(!canReview.value||actionsDisabled.value)return
  clearFieldErrors();const reason=rejectionReason.value.trim();if(!reason){fieldErrors.reason='请输入拒绝原因。';return}
  decisionLocked.value=true;let confirmed=false
  try{
    await showConfirmDialog({title:'拒绝注册申请',message:'拒绝后不创建账号、档案或权益，且不能恢复为待审核。'});confirmed=true
    feedback.value=null;application.value=await registrationApplicationsApi.reject(applicationId.value,reason)
    rejectionReason.value=reason;updateBaseline();allowLeave.value=true;showToast('注册申请已拒绝')
  }catch(error){if(confirmed)await handleDecisionError(error,'reject')}
  finally{decisionLocked.value=false}
}
function beforeUnload(event:BeforeUnloadEvent){if(!dirty.value)return;event.preventDefault();event.returnValue=''}
onBeforeRouteLeave(()=>{if(allowLeave.value||!dirty.value)return true;return window.confirm('当前审核信息尚未提交，确定离开吗？')})
onMounted(()=>{window.addEventListener('beforeunload',beforeUnload);void load()})
onBeforeUnmount(()=>window.removeEventListener('beforeunload',beforeUnload))
defineExpose({load,loadStoreOptions,applyFilters,clearFilters,refresh,approve,reject,dirty,approval,rejectionReason,syncRequired,fieldErrors})
</script>

<template>
  <div class="registration-workspace" :data-registration-mode="mode">
    <AdminErrorNotice :feedback="feedback" @retry="refresh" @back="router.push('/admin/registration-applications')"/>
    <AdminErrorNotice :feedback="storeFeedback" @retry="loadStoreOptions" @back="router.push('/admin/registration-applications')"/>
    <LoadingSpinner :show="loading"/>
    <template v-if="mode==='list'&&!loading">
      <form class="application-filters" @submit.prevent="applyFilters"><label>申请人<input v-model="filters.q" placeholder="姓名或手机号"></label><label>申请状态<select v-model="filters.status"><option value="">全部状态</option><option value="pending">待审核</option><option value="approved">已通过</option><option value="rejected">已拒绝</option></select></label><label>主门店<select v-model="filters.home_store_id" :disabled="storesLoading"><option value="">全部门店</option><option v-if="storesLoading" value="" disabled>门店加载中…</option><option v-for="store in storeOptions" :key="store.id" :value="store.id">{{store.name}}</option></select></label><button :disabled="refreshing">查询</button><button type="button" class="secondary" :disabled="refreshing" @click="clearFilters">清空筛选</button><button type="button" class="secondary" :disabled="refreshing" @click="refresh">{{refreshing?'刷新中…':'刷新'}}</button></form>
      <div class="application-table" role="table"><header role="row"><span>申请人</span><span>公司 / 主门店</span><span>申请时间</span><span>状态</span><span>审核信息</span></header><router-link v-for="item in applications" :key="item.id" :to="`/admin/registration-applications/${item.id}`" role="row"><strong>{{item.name}}<small>{{item.mobile}}</small></strong><span>{{referenceName(item.company)}}<small>{{referenceName(item.home_store)}}</small></span><span>{{dateTime(item.created_at)}}</span><b :class="item.status">{{statusText[item.status]}}</b><span>{{item.reviewed_by?referenceName(item.reviewed_by):'尚未审核'}}<small>{{dateTime(item.reviewed_at)}}</small></span></router-link></div>
      <EmptyState v-if="!applications.length&&!feedback" :title="hasActiveFilters?'没有匹配申请':'暂无注册申请'" :description="hasActiveFilters?'请调整申请状态、门店或关键词。':'当前权限范围内还没有注册申请。'"/>
    </template>
    <template v-if="mode==='review'&&application&&!loading">
      <header class="application-summary"><div><small>申请 #{{application.id}}</small><h2>{{application.name}}</h2><p>{{application.mobile}} · {{referenceName(application.company)}} / {{referenceName(application.home_store)}}</p></div><b :class="application.status">{{statusText[application.status]}}</b></header>
      <div class="application-detail"><section><h3>申请与审核记录</h3><dl><div><dt>申请时间</dt><dd>{{dateTime(application.created_at)}}</dd></div><div><dt>审核人</dt><dd>{{application.reviewed_by?referenceName(application.reviewed_by):'—'}}</dd></div><div><dt>审核时间</dt><dd>{{dateTime(application.reviewed_at)}}</dd></div><div><dt>创建学员编号</dt><dd>{{application.created_student_id||'—'}}</dd></div></dl><p v-if="application.status==='rejected'" class="rejection">拒绝原因：{{application.rejection_reason}}</p><p>待审核申请只能批准或拒绝一次，审核结论不可撤回。</p></section>
        <section v-if="application.status==='pending'&&canReview" class="review-actions"><p v-if="syncRequired" class="sync-lock" role="alert">请先成功刷新最新审核状态，再继续处理。</p><form @submit.prevent="approve"><h3>批准并创建初始权益</h3><label for="registration-membership-kind">卡类型</label><select id="registration-membership-kind" v-model="approval.membership_kind"><option value="count">次卡</option><option value="month">月卡</option><option value="quarter">季卡</option><option value="year">年卡</option><option value="stored_value">储值卡</option></select><small v-if="fieldErrors.membership_kind" class="field-error">{{fieldErrors.membership_kind}}</small><label for="registration-membership-starts-on">权益开始日</label><input id="registration-membership-starts-on" v-model="approval.membership_starts_on" type="date" required><small v-if="fieldErrors.membership_starts_on" class="field-error">{{fieldErrors.membership_starts_on}}</small><label for="registration-membership-expires-on">权益到期日</label><input id="registration-membership-expires-on" v-model="approval.membership_expires_on" type="date" required><small v-if="fieldErrors.membership_expires_on" class="field-error">{{fieldErrors.membership_expires_on}}</small><label for="registration-membership-balance">初始余额</label><input id="registration-membership-balance" v-model.number="approval.membership_balance" type="number" min="0" step="1"><small v-if="fieldErrors.membership_balance" class="field-error">{{fieldErrors.membership_balance}}</small><label for="registration-primary-trainer-id">主要训练师（可选）</label><select id="registration-primary-trainer-id" v-model="approval.primary_trainer_id"><option value="">不指定</option><option v-for="trainer in trainers" :key="trainer.id" :value="trainer.id">{{trainer.name}} · {{trainer.mobile}}</option></select><small v-if="fieldErrors.primary_trainer_id" class="field-error">{{fieldErrors.primary_trainer_id}}</small><button :disabled="actionsDisabled">{{decisionLocked?'提交中…':'批准申请'}}</button></form><form class="reject-form" @submit.prevent="reject"><h3>拒绝申请</h3><label for="registration-rejection-reason">拒绝原因</label><textarea id="registration-rejection-reason" v-model="rejectionReason" required></textarea><small v-if="fieldErrors.reason" class="field-error">{{fieldErrors.reason}}</small><button :disabled="actionsDisabled||!rejectionReason.trim()">拒绝申请</button></form></section>
        <section v-else class="readonly-decision"><h3>{{application.status==='pending'?'当前角色只读':'审核已经结束'}}</h3><p>{{application.status==='pending'?'超级管理员只查看平台申请；公司管理员审核本公司，门店经理审核本门店。':'终态不显示批准、拒绝或恢复操作。'}}</p></section>
      </div>
    </template>
  </div>
</template>

<style scoped>
.registration-workspace{display:grid;gap:18px;min-width:0}.application-filters{display:grid;grid-template-columns:1.3fr 1fr 1fr auto auto auto;gap:12px;align-items:end;padding:18px;border:1px solid #e7ecf3;border-radius:16px;background:#fff}.application-filters label,.review-actions label{display:grid;gap:6px;color:#596171;font-size:13px}.application-filters input,.application-filters select,.review-actions input,.review-actions select,.review-actions textarea{min-height:40px;border:1px solid #dce2ea;border-radius:9px;padding:8px 10px;background:#fff}.application-table{overflow:hidden;border:1px solid #e5eaf1;border-radius:16px;background:#fff}.application-table>header,.application-table>a{display:grid;grid-template-columns:1fr 1.2fr 1fr .7fr 1fr;gap:12px;align-items:center;padding:14px 16px}.application-table>header{background:#f5f7fa;color:#646d7c;font-size:12px;font-weight:700}.application-table>a{border-top:1px solid #eef1f5;color:#252a33}.application-table small,.application-table strong{display:block}.application-table small{margin-top:4px;color:#7a8290}.application-table b,.application-summary>b{width:max-content;padding:5px 9px;border-radius:999px;color:#805b1e;background:#fff3d7}.application-table b.approved,.application-summary>b.approved{color:#26704a;background:#e7f5ed}.application-table b.rejected,.application-summary>b.rejected{color:#a34536;background:#fff0ed}.application-summary{display:flex;justify-content:space-between;gap:18px;padding:20px;border:1px solid #e6ebf2;border-radius:17px;background:#fff}.application-summary h2,.application-summary p{margin:4px 0}.application-detail{display:grid;grid-template-columns:1fr 1.2fr;gap:16px}.application-detail>section{padding:20px;border:1px solid #e6ebf2;border-radius:17px;background:#fff}.application-detail dl{display:grid;grid-template-columns:1fr 1fr;gap:10px}.application-detail dl div{padding:12px;border-radius:10px;background:#f7f9fc}.application-detail dt{font-size:12px;color:#7a8290}.application-detail dd{margin:5px 0 0}.review-actions{display:grid;gap:18px}.review-actions form{display:grid;grid-template-columns:1fr 1fr;gap:12px}.review-actions h3,.review-actions form>button,.reject-form label,.sync-lock{grid-column:1/-1}.reject-form{padding-top:18px;border-top:1px solid #eceff4}.reject-form button{color:#a34536;background:#fff0ed}.rejection,.sync-lock{padding:12px;border-radius:10px;color:#8b3f34;background:#fff1ee}.field-error{color:#9c4938}.readonly-decision{align-self:start;background:#f7f9fc!important}@media(max-width:850px){.application-filters{grid-template-columns:1fr 1fr}.application-detail{grid-template-columns:1fr}.application-table>header,.application-table>a{grid-template-columns:1fr 1fr}.application-table>header span:nth-child(n+3){display:none}}@media(max-width:560px){.application-filters,.review-actions form,.application-detail dl{grid-template-columns:1fr}.application-summary{align-items:flex-start;flex-direction:column}}
</style>
