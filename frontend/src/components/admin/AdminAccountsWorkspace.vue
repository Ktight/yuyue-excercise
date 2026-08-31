<script setup lang="ts">
import axios from 'axios'
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { showToast } from 'vant'

import { usersApi, type AuthenticatedUser, type UserCreate, type UserRole, type UsersListParams } from '@/api/modules/auth'
import { companiesApi, storesApi, type Company, type Store } from '@/api/modules/companies'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import { useAuthStore } from '@/stores/auth'
import AdminErrorNotice from './AdminErrorNotice.vue'
import type { AdminHttpFeedback } from './httpFeedback'

const props=defineProps<{mode:'list'|'editor'}>(),route=useRoute(),router=useRouter(),auth=useAuthStore()
const loading=ref(true),refreshing=ref(false),loaded=ref(false),submitting=ref(false),feedback=ref<AdminHttpFeedback|null>(null)
const users=ref<AuthenticatedUser[]>([]),companies=ref<Company[]>([]),stores=ref<Store[]>([]),createdAccount=ref<AuthenticatedUser>()
const q=ref(''),role=ref<UserRole|''>(''),activeFilters=ref<UsersListParams>({}),existingId=computed(()=>String(route.params.id??'')),today=new Date().toISOString().slice(0,10)
const form=reactive({mobile:'',password:'',name:'',role:'trainer' as UserRole,company_id:'',primary_store_id:'',membership_kind:'count' as NonNullable<UserCreate['membership_kind']>,membership_starts_on:today,membership_expires_on:'',membership_balance:0})
const fieldErrors=reactive<Record<string,string>>({}),atomicFailure=ref(''),baseline=ref(''),allowLeave=ref(false)
const navigationState=computed(()=>router.options.history.state as Record<string,unknown>)
const lockedCompanyId=computed(()=>navigationState.value.organizationSetup===true&&typeof navigationState.value.companyId==='string'&&/^\d+$/.test(navigationState.value.companyId)?navigationState.value.companyId:'')
const safeReturnPath=computed(()=>lockedCompanyId.value&&navigationState.value.returnTo===`/admin/organizations/${lockedCompanyId.value}`?String(navigationState.value.returnTo):'')
const organizationSetup=computed(()=>Boolean(lockedCompanyId.value&&safeReturnPath.value&&auth.user?.role==='super_admin'))
const roleOptions=computed<UserRole[]>(()=>organizationSetup.value?['company_admin']:auth.user?.role==='store_manager'?['trainer','student']:auth.user?.role==='company_admin'?['store_manager','trainer','student']:['super_admin','company_admin','store_manager','trainer','student'])
const tenantRole=computed(()=>form.role!=='super_admin'),storeRequired=computed(()=>['store_manager','student'].includes(form.role))
const visibleStores=computed(()=>auth.user?.role==='super_admin'?(form.company_id?stores.value.filter(item=>item.company_id===form.company_id):[]):stores.value)
const scopeLabel=computed(()=>auth.user?.role==='super_admin'?'平台全部账号':auth.user?.role==='company_admin'?'本公司账号':`主门店账号${auth.user?.primary_store_id?`（门店 ${auth.user.primary_store_id}）`:''}`)
const hasActiveFilters=computed(()=>Boolean(activeFilters.value.q||activeFilters.value.role))
let loadGeneration=0

const allowedFields=new Set(['mobile','password','name','role','company_id','primary_store_id','membership_kind','membership_starts_on','membership_expires_on','membership_balance'])
const membershipKinds=new Set(['count','month','quarter','year','stored_value'])
const conflictMessages:Record<string,string>={account_mobile_conflict:'该手机号已存在，请核对后使用其他手机号。',company_not_operational:'目标公司当前不可运营，暂时不能创建学员账号。'}

function clearFieldErrors(){for(const key of Object.keys(fieldErrors))delete fieldErrors[key]}
function errorEnvelope(error:unknown){if(!axios.isAxiosError(error))return{};return(error.response?.data as {error?:{code?:string;details?:{fields?:Record<string,unknown>}}}|undefined)?.error??{}}
function safeFeedback(error:unknown,operation:'list'|'create'='create'):AdminHttpFeedback{
  const pendingMessage=operation==='list'?'暂时无法更新账号列表，现有内容已保留。':'创建未完成，当前填写已保留，请稍后重试。'
  if(!axios.isAxiosError(error)||!error.response)return{status:'network',title:'网络连接失败',message:pendingMessage,action:'retry'}
  const status=error.response.status,code=errorEnvelope(error).code??''
  if(status===400){const fields=errorEnvelope(error).details?.fields??{};for(const key of allowedFields)if(key in fields)fieldErrors[key]='请检查此项填写。';return operation==='list'?{status,title:'筛选条件不可用',message:'请清空筛选后重试。',action:'retry'}:{status,title:'请检查填写内容',message:'部分内容格式不正确，请修改标出的字段。',action:'edit'}}
  if(status===401)return{status,title:'会话已失效',message:'请重新登录后继续。',action:'login'}
  if(status===403)return operation==='list'?{status,title:'当前范围无权查看',message:'无法查看该范围的账号。',action:'back'}:{status,title:'当前范围无权操作',message:'无法在当前管理范围内创建该账号。',action:'back'}
  if(status===404)return operation==='list'?{status,title:'账号范围不可见',message:'当前范围可能已变化，请返回后重试。',action:'back'}:{status,title:'目标范围不存在或不可见',message:'公司或门店可能已变化，请返回后刷新再试。',action:'back'}
  if(status===409)return operation==='list'?{status,title:'列表状态已变化',message:'请刷新账号列表后重试。',action:'retry'}:{status,title:'账号创建冲突',message:conflictMessages[code]??'账号未创建，请核对当前范围和填写内容后重试。',action:'edit'}
  return{status,title:'服务暂不可用',message:pendingMessage,action:'retry'}
}
function roleLabel(value:UserRole){return({super_admin:'超级管理员',company_admin:'公司管理员',store_manager:'门店经理',trainer:'训练师',student:'学员'}[value])}
function filterParams():UsersListParams{const params:UsersListParams={};const query=q.value.trim();if(query)params.q=query;if(role.value)params.role=role.value;return params}
function snapshot(){return JSON.stringify(form)}
function updateBaseline(){baseline.value=snapshot()}
const dirty=computed(()=>Boolean(props.mode==='editor'&&!existingId.value&&baseline.value&&snapshot()!==baseline.value))

function resetMembership(){form.membership_kind='count';form.membership_starts_on=today;form.membership_expires_on='';form.membership_balance=0}
function normalizeRoleFields(next:UserRole,previous?:UserRole){
  if(next==='super_admin'){form.company_id='';form.primary_store_id='';resetMembership();return}
  if(next==='company_admin')form.primary_store_id=''
  if(previous==='student'&&next!=='student')resetMembership()
  if(auth.user?.role==='store_manager')form.primary_store_id=auth.user.primary_store_id??''
}
watch(()=>form.role,(next,previous)=>normalizeRoleFields(next,previous))
watch(()=>form.company_id,()=>{if(form.primary_store_id&&!visibleStores.value.some(item=>item.id===form.primary_store_id))form.primary_store_id=''})
watch(()=>form.membership_kind,value=>{if(['month','quarter','year'].includes(value))form.membership_balance=0})

async function load(options:{background?:boolean;filters?:UsersListParams}={}){
  if(props.mode==='editor'&&existingId.value){loading.value=false;loaded.value=true;return true}
  const generation=++loadGeneration,background=Boolean(options.background&&loaded.value)
  if(background)refreshing.value=true;else loading.value=true
  feedback.value=null
  try{
    if(props.mode==='list'){
      const params=options.filters??activeFilters.value,result=await usersApi.getList(params)
      if(generation!==loadGeneration)return false
      users.value=result;activeFilters.value={...params}
    }else{
      const [nextCompanies,nextStores]=await Promise.all([auth.user?.role==='super_admin'?companiesApi.getList():Promise.resolve([]),storesApi.getList()])
      if(generation!==loadGeneration)return false
      companies.value=nextCompanies;stores.value=nextStores
      if(organizationSetup.value){form.role='company_admin';form.company_id=lockedCompanyId.value;form.primary_store_id=''}
      else if(auth.user?.role==='store_manager')form.primary_store_id=auth.user.primary_store_id??''
    }
    loaded.value=true
    if(props.mode==='editor')updateBaseline()
    return true
  }catch(error){if(generation!==loadGeneration)return false;feedback.value=safeFeedback(error,props.mode==='list'?'list':'create');return false}
  finally{if(generation===loadGeneration){loading.value=false;refreshing.value=false}}
}
async function applyFilters(){return load({background:true,filters:filterParams()})}
async function clearFilters(){q.value='';role.value='';return load({background:true,filters:{}})}
async function refresh(){return load({background:true,filters:activeFilters.value})}
async function retry(){return props.mode==='list'?load({background:loaded.value,filters:activeFilters.value}):load()}

function validPositiveId(value:string){return /^\d+$/.test(value)&&Number(value)>0}
function validIsoDate(value:string){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;const parsed=new Date(`${value}T00:00:00Z`);return!Number.isNaN(parsed.getTime())&&parsed.toISOString().slice(0,10)===value}
function validate(){
  clearFieldErrors();atomicFailure.value=''
  form.mobile=form.mobile.trim();form.name=form.name.trim()
  if(!form.mobile)fieldErrors.mobile='请输入手机号。'
  if(!form.name)fieldErrors.name='请输入姓名。'
  if(form.password.length<8)fieldErrors.password='密码至少需要 8 个字符。'
  if(!roleOptions.value.includes(form.role))fieldErrors.role='当前账号无权创建该角色。'
  if(organizationSetup.value&&(form.role!=='company_admin'||form.company_id!==lockedCompanyId.value))fieldErrors.role='受约束创建信息已变化，请返回公司详情重试。'
  if(form.role==='super_admin'){
    if(auth.user?.role!=='super_admin')fieldErrors.role='当前账号无权创建超级管理员。'
  }else if(auth.user?.role==='super_admin'){
    if(!validPositiveId(form.company_id)||!companies.value.some(item=>item.id===form.company_id))fieldErrors.company_id='请选择当前可见的目标公司。'
  }
  if(auth.user?.role!=='super_admin')form.company_id=''
  if(form.role==='company_admin')form.primary_store_id=''
  else if(storeRequired.value||form.primary_store_id){
    const selected=visibleStores.value.find(item=>item.id===form.primary_store_id)
    if(!selected)fieldErrors.primary_store_id=storeRequired.value?'请选择当前可见的主门店。':'所选主门店已不可用，请重新选择。'
    if(auth.user?.role==='store_manager'&&form.primary_store_id!==auth.user.primary_store_id)fieldErrors.primary_store_id='只能选择当前账号的主门店。'
  }
  if(form.role==='student'){
    if(!membershipKinds.has(form.membership_kind))fieldErrors.membership_kind='请选择有效卡类型。'
    if(!validIsoDate(form.membership_starts_on))fieldErrors.membership_starts_on='请选择有效的开始日期。'
    if(!validIsoDate(form.membership_expires_on))fieldErrors.membership_expires_on='请选择有效的到期日期。'
    if(!fieldErrors.membership_starts_on&&!fieldErrors.membership_expires_on&&form.membership_starts_on>form.membership_expires_on)fieldErrors.membership_expires_on='到期日期不能早于开始日期。'
    if(!Number.isInteger(form.membership_balance)||form.membership_balance<0)fieldErrors.membership_balance='初始余额必须是非负整数。'
    if(['month','quarter','year'].includes(form.membership_kind)&&form.membership_balance!==0)fieldErrors.membership_balance='周期卡初始余额必须为 0。'
  }
  return Object.keys(fieldErrors).length===0
}
function payload():UserCreate{
  const result:UserCreate={mobile:form.mobile,password:form.password,name:form.name,role:form.role,status:'active'}
  if(form.role==='super_admin')return result
  if(auth.user?.role==='super_admin')result.company_id=Number(form.company_id)
  if(form.role!=='company_admin')result.primary_store_id=form.primary_store_id?Number(form.primary_store_id):null
  if(form.role==='student')Object.assign(result,{membership_kind:form.membership_kind,membership_starts_on:form.membership_starts_on,membership_expires_on:form.membership_expires_on,membership_balance:form.membership_balance})
  return result
}
async function create(){
  if(submitting.value||existingId.value)return
  if(!validate())return
  submitting.value=true;feedback.value=null
  try{
    const created=await usersApi.create(payload())
    createdAccount.value=created
    form.password='';updateBaseline();allowLeave.value=true
    showToast(`账号“${created.name}”已创建`)
    await router.push(organizationSetup.value?safeReturnPath.value:'/admin/users')
  }catch(error){feedback.value=safeFeedback(error);if(form.role==='student')atomicFailure.value='创建未完成，账号、学员档案和初始权益均未创建。'}
  finally{submitting.value=false}
}
function beforeUnload(event:BeforeUnloadEvent){if(!dirty.value)return;event.preventDefault();event.returnValue=''}
onBeforeRouteLeave(()=>{if(allowLeave.value||!dirty.value)return true;return window.confirm('当前账号信息尚未提交，确定离开吗？')})
onMounted(()=>{window.addEventListener('beforeunload',beforeUnload);void load()})
onBeforeUnmount(()=>window.removeEventListener('beforeunload',beforeUnload))
defineExpose({load,applyFilters,clearFilters,refresh,create,dirty,form})
</script>

<template><div class="accounts-workspace" :data-mode="mode"><AdminErrorNotice :feedback="feedback" @retry="retry" @back="router.push('/admin/users')"/><p v-if="atomicFailure" class="atomic-failure" role="alert">{{atomicFailure}}</p><LoadingSpinner :show="loading"/>
  <template v-if="mode==='list'&&!loading"><section class="scope-banner"><strong>当前数据范围</strong><span>{{scopeLabel}}</span></section><form class="account-toolbar" @submit.prevent="applyFilters"><label>姓名或手机号<input v-model="q"></label><label>角色<select v-model="role"><option value="">全部角色</option><option v-for="item in ['super_admin','company_admin','store_manager','trainer','student']" :key="item" :value="item">{{roleLabel(item as UserRole)}}</option></select></label><button :disabled="refreshing">查询</button><button type="button" class="secondary" :disabled="refreshing" @click="clearFilters">清空筛选</button><button type="button" class="secondary" :disabled="refreshing" @click="refresh">{{refreshing?'刷新中…':'刷新'}}</button><router-link to="/admin/users/edit" class="primary-link">新建账号</router-link></form><EmptyState v-if="!users.length" :title="hasActiveFilters?'没有匹配账号':'暂无账号'" :description="hasActiveFilters?'请调整姓名、手机号或角色条件。':'当前数据范围内还没有账号。'"/><div v-else class="account-table"><div class="account-row account-head"><span>账号</span><span>角色</span><span>公司 / 主门店</span><span>状态</span></div><div v-for="item in users" :key="item.id" class="account-row"><strong>{{item.name}}<small>{{item.mobile}}</small></strong><span>{{roleLabel(item.role)}}</span><span>{{item.company_id?`公司 ${item.company_id}`:'平台'}}<small>{{item.primary_store_id?`主门店 ${item.primary_store_id}`:'无主门店'}}</small></span><b class="account-status" :class="item.status">{{item.status==='active'?'正常':'停用'}}</b></div></div></template>
  <template v-if="mode==='editor'&&!loading"><div v-if="existingId" class="partial-notice"><strong>账号编辑暂未开放</strong><p>当前仅支持创建账号，详情、编辑、停用和恢复功能仍在完善。</p><router-link to="/admin/users">返回账号列表</router-link></div><form v-else class="account-form" @submit.prevent="create"><p v-if="organizationSetup" class="scope-note"><strong>正在为新公司创建首位公司管理员</strong><br>角色和目标公司已锁定；创建成功后返回公司详情继续启用。</p><label>姓名<input v-model="form.name" required><small v-if="fieldErrors.name" class="field-error">{{fieldErrors.name}}</small></label><label>手机号<input v-model="form.mobile" required><small v-if="fieldErrors.mobile" class="field-error">{{fieldErrors.mobile}}</small></label><label>初始密码<input v-model="form.password" type="password" minlength="8" required><small v-if="fieldErrors.password" class="field-error">{{fieldErrors.password}}</small></label><label>唯一角色<select v-model="form.role" :disabled="organizationSetup"><option v-for="item in roleOptions" :key="item" :value="item">{{roleLabel(item)}}</option></select><small v-if="fieldErrors.role" class="field-error">{{fieldErrors.role}}</small></label><label v-if="auth.user?.role==='super_admin'&&tenantRole">目标公司<select v-model="form.company_id" :disabled="organizationSetup" required><option value="">请选择</option><option v-for="item in companies" :key="item.id" :value="item.id">{{item.name}}</option></select><small v-if="fieldErrors.company_id" class="field-error">{{fieldErrors.company_id}}</small></label><label v-if="tenantRole&&form.role!=='company_admin'">主门店<select v-model="form.primary_store_id" :disabled="auth.user?.role==='store_manager'" :required="storeRequired"><option value="">{{storeRequired?'请选择':'无主门店（可选）'}}</option><option v-for="item in visibleStores" :key="item.id" :value="item.id">{{item.name}}</option></select><small v-if="fieldErrors.primary_store_id" class="field-error">{{fieldErrors.primary_store_id}}</small></label><template v-if="form.role==='student'"><label>初始卡类型<select v-model="form.membership_kind"><option value="count">次卡</option><option value="month">月卡</option><option value="quarter">季卡</option><option value="year">年卡</option><option value="stored_value">储值卡</option></select><small v-if="fieldErrors.membership_kind" class="field-error">{{fieldErrors.membership_kind}}</small></label><label>开始日<input v-model="form.membership_starts_on" type="date" required><small v-if="fieldErrors.membership_starts_on" class="field-error">{{fieldErrors.membership_starts_on}}</small></label><label>到期日<input v-model="form.membership_expires_on" type="date" required><small v-if="fieldErrors.membership_expires_on" class="field-error">{{fieldErrors.membership_expires_on}}</small></label><label>初始余额<input v-model.number="form.membership_balance" type="number" min="0" step="1" :disabled="['month','quarter','year'].includes(form.membership_kind)" required><small v-if="fieldErrors.membership_balance" class="field-error">{{fieldErrors.membership_balance}}</small></label></template><p class="scope-note">公司管理员和门店经理的公司范围由登录身份确定，不能通过表单覆盖。角色与公司创建后不可变。</p><button :disabled="submitting">{{submitting?'创建中…':'创建账号'}}</button></form></template>
</div></template>

<style scoped>
.accounts-workspace{display:grid;gap:18px}.scope-banner{display:flex;justify-content:space-between;gap:12px;padding:13px 16px;border:1px solid #dce8ff;border-radius:12px;background:#f7faff}.account-toolbar,.account-form{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;padding:20px;border:1px solid #e8edf5;border-radius:18px;background:#fff}.account-toolbar label,.account-form label{display:grid;gap:6px;color:#596171;font-size:13px}.primary-link{align-self:end;padding:10px 15px;border-radius:10px;text-align:center;color:#fff;background:#5b8def}.account-table{display:grid;overflow:hidden;border:1px solid #e8edf5;border-radius:18px;background:#fff}.account-row{display:grid;grid-template-columns:1.1fr .8fr 1fr .5fr;gap:14px;align-items:center;padding:15px 18px;border-bottom:1px solid #eef1f5}.account-row small,.account-row strong{display:block}.account-row small{margin-top:4px;color:#7a8291}.account-head{color:#677080;background:#f7f9fc;font-size:12px;font-weight:700}.account-status{width:max-content;padding:4px 9px;border-radius:999px;color:#33704d;background:#e6f4eb;font-size:12px}.account-status.disabled{color:#9c4938;background:#fff0ec}.scope-note{grid-column:1/-1;padding:13px;border-radius:10px;color:#5e6f89;background:#f3f7fd}.partial-notice{padding:20px;border:1px solid #ffe0d7;border-radius:16px;background:#fff7f4}.field-error,.atomic-failure{color:#9c4938}.atomic-failure{padding:11px;border-radius:10px;background:#fff0ec}@media(max-width:760px){.account-toolbar,.account-form{grid-template-columns:repeat(2,minmax(0,1fr))}.account-row{grid-template-columns:1fr 1fr}.account-head{display:none}}@media(max-width:520px){.account-toolbar,.account-form,.account-row{grid-template-columns:1fr}}
</style>
