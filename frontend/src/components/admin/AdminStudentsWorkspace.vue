<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import { showConfirmDialog, showToast } from 'vant'

import { usersApi, type AuthenticatedUser } from '@/api/modules/auth'
import { companiesApi, storesApi, type Company, type Store } from '@/api/modules/companies'
import { assessmentsApi, membershipChangesApi, studentsApi, type Assessment, type AssessmentWrite, type MembershipChange, type MembershipChangeType, type MembershipKind, type MembershipValidity, type StudentProfile, type StudentUpdate, type StudentsListParams } from '@/api/modules/members'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import PrivateImageUploader from '@/components/common/PrivateImageUploader.vue'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import { useUnsavedChangesGuard } from '@/composables/useUnsavedChangesGuard'
import MembershipChangeTimeline from '@/components/domain/MembershipChangeTimeline.vue'
import { useAuthStore } from '@/stores/auth'
import AdminErrorNotice from './AdminErrorNotice.vue'
import AssessmentComparisonCard from './domain/AssessmentComparisonCard.vue'
import AssessmentTimeline from './domain/AssessmentTimeline.vue'
import MembershipEditorWithReason from './domain/MembershipEditorWithReason.vue'
import MembershipStatusBadge from './domain/MembershipStatusBadge.vue'
import type { AdminHttpFeedback } from './httpFeedback'

const props = defineProps<{ mode: 'list'|'detail'|'assessments'|'assessment-editor'|'membership' }>()
const route = useRoute(), router = useRouter(), auth = useAuthStore()
const routeStudentId = computed(() => String(route.params.studentId ?? route.params.id ?? ''))
const routeAssessmentId = computed(() => String(route.params.assessmentId ?? ''))
const loading = ref(true), refreshing = ref(false), submitting = ref(false), mediaBusy = ref(false), assessmentLoading=ref(false),changesLoading=ref(false),actionBusy=ref(false)
const feedback = ref<AdminHttpFeedback|null>(null), referenceFeedback = ref(''), students = ref<StudentProfile[]>([]), stores = ref<Store[]>([]), companies = ref<Company[]>([]), trainers = ref<AuthenticatedUser[]>([])
const assessmentFeedback=ref(''),changesFeedback=ref(''),actionFeedback=ref(''),membershipFeedback=ref('')
const student = ref<StudentProfile>(), assessments = ref<Assessment[]>([]), changes = ref<MembershipChange[]>([]), assessment = ref<Assessment>()
const q = ref(''), membershipStatus = ref(''), homeStoreId = ref(''), trainerId = ref('')
const showCreate = ref(false), showProfile = ref(false),showTrainerAssignment=ref(false),selectedTrainerId=ref('')
const today = new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())
const createForm = reactive({ mobile:'',password:'',name:'',company_id:'',home_store_id:'',primary_trainer_id:'',membership_kind:'count' as MembershipKind,membership_starts_on:today,membership_expires_on:'',membership_balance:0 })
const profileForm = reactive<StudentUpdate>({})
const membershipForm = reactive({ type:'renew' as MembershipChangeType,reason:'',kind:'count' as MembershipKind,starts_on:'',expires_on:'',balance:0 })
const assessmentForm = reactive<AssessmentWrite>({ assess_date:today,height:null,weight:null,posture_spine:'',posture_pelvis:'',posture_shoulder:'',flexibility_score:null,core_strength_score:null,photos:[],notes:'' })
const assessmentUploader=ref<{markBound:(references:string[])=>void}|null>(null),assessmentBaseline=ref(''),createBaseline=ref(''),profileBaseline=ref(''),membershipBaseline=ref(''),assignmentBaseline=ref(''),bypassDirty=ref(false)
const assessmentDirty=computed(()=>props.mode==='assessment-editor'&&assessmentBaseline.value!==''&&JSON.stringify(assessmentForm)!==assessmentBaseline.value)
const pageDirty=computed(()=>assessmentDirty.value
  ||showCreate.value&&createBaseline.value!==''&&JSON.stringify(createForm)!==createBaseline.value
  ||showProfile.value&&profileBaseline.value!==''&&JSON.stringify(profileForm)!==profileBaseline.value
  ||showTrainerAssignment.value&&selectedTrainerId.value!==assignmentBaseline.value
  ||props.mode==='membership'&&membershipBaseline.value!==''&&JSON.stringify(membershipForm)!==membershipBaseline.value)
useUnsavedChangesGuard(pageDirty,bypassDirty,props.mode==='assessment-editor'?'有尚未保存的评估或图片，离开将放弃未绑定图片，确定离开吗？':'有尚未保存的修改，确定离开吗？')
const postureOptions = ['未见明显异常','轻度异常','中度异常','重度异常','建议进一步评估']
const canCreateAssessment = computed(() => auth.user?.role === 'company_admin')
const canManageMembership = computed(() => ['super_admin','company_admin','store_manager'].includes(auth.user?.role ?? ''))
const canMoveStore=computed(()=>['super_admin','company_admin'].includes(auth.user?.role??''))
const membershipKindLabel = (kind:MembershipKind) => ({count:'次卡',month:'月卡',quarter:'季卡',year:'年卡',stored_value:'储值卡'}[kind])
const targetCompanyId = computed(() => auth.user?.role === 'super_admin' ? createForm.company_id : auth.user?.company_id ?? '')
const createStores = computed(() => stores.value.filter(item => item.status === 'active'
  && String(item.company_id) === String(targetCompanyId.value)
  && (auth.user?.role!=='store_manager'||String(item.id)===String(auth.user.primary_store_id))))
const createTrainers = computed(() => trainers.value.filter(item => item.status === 'active' && String(item.company_id) === String(targetCompanyId.value)))
const assignmentTrainers=computed(()=>trainers.value.filter(item=>item.status==='active'&&String(item.company_id)===String(student.value?.company_id)))
const filterTrainers = computed(() => trainers.value.filter(item => item.status === 'active'))
let listGeneration = 0, referenceGeneration = 0,coreGeneration=0,assessmentGeneration=0,changesGeneration=0

function queryParams():StudentsListParams {
  const params:StudentsListParams={}
  if(q.value.trim())params.q=q.value.trim()
  if(homeStoreId.value)params.home_store_id=homeStoreId.value
  if(trainerId.value)params.primary_trainer_id=trainerId.value
  if(membershipStatus.value)params.membership_status=membershipStatus.value as MembershipValidity
  return params
}
function safeReadFeedback(error:unknown):AdminHttpFeedback{
  if(!axios.isAxiosError(error)||!error.response)return{status:'network',title:'网络连接失败',message:'数据读取失败，请检查网络后重试。',action:'retry'}
  const status=error.response.status
  const known:Record<number,Omit<AdminHttpFeedback,'status'>>={
    400:{title:'读取条件不可用',message:'当前读取条件无法处理，请调整后重试。',action:'retry'},
    401:{title:'会话已失效',message:'请重新登录后继续。',action:'login'},
    403:{title:'当前范围无权查看',message:'当前账号不能查看这部分数据。',action:'back'},
    404:{title:'对象不存在或不可见',message:'对象可能已变化，请返回列表刷新。',action:'back'},
    409:{title:'数据状态已变化',message:'请刷新后查看最新状态。',action:'retry'},
  }
  return{status,...(known[status]??{title:'服务暂不可用',message:'数据读取失败，请稍后重试。',action:'retry' as const})}
}
function capture(error: unknown) { feedback.value = safeReadFeedback(error) }
function clearFeedback() { feedback.value = null }

async function loadStudentList(background=false){
  const generation=++listGeneration
  if(background)refreshing.value=true
  else loading.value=true
  clearFeedback()
  try{const result=await studentsApi.getList(queryParams());if(generation===listGeneration)students.value=result}
  catch(error){if(generation===listGeneration)capture(error)}
  finally{if(generation===listGeneration){loading.value=false;refreshing.value=false}}
}
async function loadReferences(){
  const generation=++referenceGeneration;referenceFeedback.value=''
  try{
    const [visibleStores,visibleTrainers,visibleCompanies]=await Promise.all([
      storesApi.getList(),usersApi.getList({role:'trainer'}),auth.user?.role==='super_admin'?companiesApi.getList():Promise.resolve([]),
    ])
    if(generation!==referenceGeneration)return
    stores.value=visibleStores;trainers.value=visibleTrainers;companies.value=visibleCompanies
  }catch{if(generation===referenceGeneration)referenceFeedback.value='门店和训练师选项读取失败，请重试。'}
}
function safeCode(error:unknown){if(!axios.isAxiosError(error))return'';const data=error.response?.data as {error?:{code?:string}}|undefined;return data?.error?.code??''}
function safeMutationMessage(error:unknown,fallback='操作未完成，请稍后重试。'){
  if(!axios.isAxiosError(error)||!error.response)return '无法连接服务器，请检查网络后重试。'
  const code=safeCode(error)
  const known:Record<string,string>={student_has_active_training_plan:'必须先完成或暂停进行中的训练规划。',student_has_unfulfilled_booking:'学员仍有未履约预约，请先处理后再停用。',student_has_unclosed_class_record:'学员仍有未完成的已履约课时档案，请先完成档案。',account_mobile_conflict:'该手机号已存在账号。',company_not_operational:'公司当前不可运营。',home_store_disabled:'所选主门店当前不可用。'}
  if(known[code])return known[code]
  if(error.response.status===403)return'当前账号无权执行此操作。'
  if(error.response.status===404)return'学员不存在或已不在当前范围。'
  if(error.response.status===409)return'学员状态已变化，请刷新后重试。'
  if(error.response.status>=500)return'服务暂时不可用，请稍后重试。'
  return fallback
}
async function loadCore(){const generation=++coreGeneration;loading.value=true;try{const result=await studentsApi.getDetail(routeStudentId.value);if(generation===coreGeneration)student.value=result}catch(error){if(generation===coreGeneration)feedback.value={status:axios.isAxiosError(error)&&error.response?.status===404?404:'network',title:'学员资料读取失败',message:safeMutationMessage(error,'学员资料读取失败，请重试。'),action:'retry'}}finally{if(generation===coreGeneration)loading.value=false}}
async function loadAssessmentSection(){const generation=++assessmentGeneration;assessmentLoading.value=true;assessmentFeedback.value='';try{const result=await assessmentsApi.getList(routeStudentId.value);if(generation===assessmentGeneration)assessments.value=result}catch{if(generation===assessmentGeneration)assessmentFeedback.value='体测记录读取失败，请稍后重试。'}finally{if(generation===assessmentGeneration)assessmentLoading.value=false}}
async function loadChangeSection(){const generation=++changesGeneration;changesLoading.value=true;changesFeedback.value='';try{const result=await membershipChangesApi.getList(routeStudentId.value);if(generation===changesGeneration){changes.value=result;return true}}catch{if(generation===changesGeneration)changesFeedback.value='权益审计读取失败，请稍后重试。'}finally{if(generation===changesGeneration)changesLoading.value=false}return false}
async function load() {
  if(props.mode==='list'){await Promise.allSettled([loadStudentList(),loadReferences()]);return}
  clearFeedback()
  try {
    if (!routeStudentId.value) throw new Error('student-id-required')
    const requests:Promise<unknown>[]=[loadCore()]
    if(['detail','assessments','assessment-editor'].includes(props.mode))requests.push(loadAssessmentSection())
    if(['detail','membership'].includes(props.mode))requests.push(loadChangeSection())
    if(props.mode==='detail')requests.push(loadReferences())
    await Promise.allSettled(requests)
    if (props.mode === 'assessment-editor' && routeAssessmentId.value) {
      assessment.value = await assessmentsApi.getDetail(routeStudentId.value,routeAssessmentId.value)
      const {id,company_id,student_id,recorder,created_at,updated_at,...write} = assessment.value
      Object.assign(assessmentForm,write)
    }
    if (props.mode === 'membership' && student.value) {Object.assign(membershipForm,{kind:student.value.membership.kind,starts_on:student.value.membership.starts_on,expires_on:student.value.membership.expires_on,balance:student.value.membership.balance});membershipBaseline.value=JSON.stringify(membershipForm)}
    if(props.mode==='assessment-editor')assessmentBaseline.value=JSON.stringify(assessmentForm)
  } catch (error) {
    if (error instanceof Error && error.message === 'student-id-required') feedback.value={status:404,title:'缺少学员标识',message:'请从学员列表进入该页面。',action:'back'}
    else capture(error)
  } finally { refreshing.value = false }
}

async function createStudent() {
  if (submitting.value) return
  clearFeedback()
  const mobile=createForm.mobile.trim(),name=createForm.name.trim(),password=createForm.password
  const companyId=Number(targetCompanyId.value),storeId=Number(createForm.home_store_id),trainerIdValue=createForm.primary_trainer_id?Number(createForm.primary_trainer_id):null
  const balance=Number(createForm.membership_balance)
  if(!name){feedback.value={status:400,title:'请填写姓名',message:'姓名不能为空。',action:'edit'};return}
  if(!/^1\d{10}$/.test(mobile)){feedback.value={status:400,title:'请检查手机号',message:'请输入 1 开头的 11 位手机号。',action:'edit'};return}
  if(password.length<8){feedback.value={status:400,title:'请检查初始密码',message:'初始密码至少 8 位。',action:'edit'};return}
  if(!Number.isInteger(companyId)||companyId<1||!createStores.value.some(item=>Number(item.id)===storeId)){feedback.value={status:400,title:'请选择有效范围',message:'请选择当前范围内的正常公司和主门店。',action:'edit'};return}
  if(trainerIdValue!==null&&!createTrainers.value.some(item=>Number(item.id)===trainerIdValue)){feedback.value={status:400,title:'请选择有效训练师',message:'请选择当前范围内的正常训练师。',action:'edit'};return}
  if(!/^\d{4}-\d{2}-\d{2}$/.test(createForm.membership_starts_on)||!/^\d{4}-\d{2}-\d{2}$/.test(createForm.membership_expires_on)||createForm.membership_starts_on>createForm.membership_expires_on){feedback.value={status:400,title:'请检查权益日期',message:'开始日期不能晚于到期日期。',action:'edit'};return}
  if(!Number.isInteger(balance)||balance<0||(['month','quarter','year'] as MembershipKind[]).includes(createForm.membership_kind)&&balance!==0){feedback.value={status:400,title:'请检查权益余额',message:'余额必须是非负整数，期限卡余额必须为 0。',action:'edit'};return}
  submitting.value=true;clearFeedback()
  try {
    await studentsApi.create({mobile,password,name,company_id:auth.user?.role==='super_admin'?companyId:undefined,home_store_id:storeId,primary_trainer_id:trainerIdValue,membership_kind:createForm.membership_kind,membership_starts_on:createForm.membership_starts_on,membership_expires_on:createForm.membership_expires_on,membership_balance:balance})
    createForm.password='';showCreate.value=false;createBaseline.value=JSON.stringify(createForm);showToast('学员、档案、权益与审计已创建');await loadStudentList(true)
  } catch(error){feedback.value={status:axios.isAxiosError(error)?error.response?.status??'network':'network',title:'学员未创建',message:safeMutationMessage(error,'学员、档案、权益和审计均未创建，请检查填写内容。'),action:'edit'}} finally{submitting.value=false}
}
function clearFilters(){q.value='';homeStoreId.value='';trainerId.value='';membershipStatus.value='';void loadStudentList()}
function openCreate(){createBaseline.value=JSON.stringify(createForm);showCreate.value=true}
watch(()=>createForm.company_id,()=>{if(auth.user?.role==='super_admin'){createForm.home_store_id='';createForm.primary_trainer_id=''}})
function editProfile(){if(!student.value)return;Object.assign(profileForm,{gender:student.value.gender,birth_date:student.value.birth_date,emergency_contact:student.value.emergency_contact,health_notes:student.value.health_notes,injury_history:student.value.injury_history,contraindications:student.value.contraindications,training_goal:student.value.training_goal,preferred_style:student.value.preferred_style,...(canMoveStore.value?{home_store_id:Number(student.value.home_store.id)}:{})});profileBaseline.value=JSON.stringify(profileForm);showProfile.value=true}
async function saveProfile(){if(!student.value||submitting.value)return;if(profileForm.birth_date&&profileForm.birth_date>today){actionFeedback.value='出生日期不能晚于今天。';return}submitting.value=true;actionFeedback.value='';const payload:StudentUpdate={gender:profileForm.gender,birth_date:profileForm.birth_date,emergency_contact:profileForm.emergency_contact,health_notes:profileForm.health_notes,injury_history:profileForm.injury_history,contraindications:profileForm.contraindications,training_goal:profileForm.training_goal,preferred_style:profileForm.preferred_style};if(canMoveStore.value&&profileForm.home_store_id)payload.home_store_id=profileForm.home_store_id;try{student.value=await studentsApi.update(student.value.id,payload);profileBaseline.value=JSON.stringify(profileForm);showProfile.value=false;showToast('学员档案已更新')}catch(error){actionFeedback.value=safeMutationMessage(error,'档案保存失败，请重试。')}finally{submitting.value=false}}
function beginTrainerAssignment(){if(!student.value||actionBusy.value)return;selectedTrainerId.value=student.value.primary_trainer?.id??'';assignmentBaseline.value=selectedTrainerId.value;showTrainerAssignment.value=true;actionFeedback.value=''}
async function saveTrainerAssignment(){if(!student.value||actionBusy.value)return;const id=selectedTrainerId.value;if(id&&!assignmentTrainers.value.some(item=>item.id===id)){actionFeedback.value='请选择当前范围内的正常训练师。';return}actionBusy.value=true;actionFeedback.value='';try{await showConfirmDialog({title:'确认变更主要训练师',message:'存在进行中的训练规划时不能更换或解除；请先完成或暂停规划。'});student.value=await studentsApi.update(student.value.id,{primary_trainer_id:id?Number(id):null});showTrainerAssignment.value=false;showToast('主要训练师已更新')}catch(error){if(safeCode(error)==='student_has_active_training_plan'){actionFeedback.value='必须先完成或暂停进行中的训练规划。';await loadCore()}else if(axios.isAxiosError(error))actionFeedback.value=safeMutationMessage(error)}finally{actionBusy.value=false}}
async function changeStatus(){if(!student.value||actionBusy.value)return;const next=student.value.status==='active'?'disabled':'active';actionBusy.value=true;actionFeedback.value='';try{await showConfirmDialog({title:next==='disabled'?'确认停用学员档案':'确认恢复学员档案',message:next==='disabled'?'停用前必须处理未履约预约、进行中规划和未完成课时档案。':'恢复只开放未来操作，不会恢复已取消的场次或预约。'});student.value=await studentsApi.update(student.value.id,{status:next});showToast(next==='disabled'?'学员档案已停用':'学员档案已恢复')}catch(error){if(axios.isAxiosError(error)){actionFeedback.value=safeMutationMessage(error);if([404,409].includes(error.response?.status??0))await loadCore()}}finally{actionBusy.value=false}}
async function saveMembership(){if(!student.value||submitting.value)return;membershipFeedback.value='';const reason=membershipForm.reason.trim(),balance=Number(membershipForm.balance);if(!reason){membershipFeedback.value='请填写变更原因。';return}if(membershipForm.type!=='balance_correction'&&(!/^\d{4}-\d{2}-\d{2}$/.test(membershipForm.starts_on)||!/^\d{4}-\d{2}-\d{2}$/.test(membershipForm.expires_on)||membershipForm.starts_on>membershipForm.expires_on)){membershipFeedback.value='开始日期不能晚于到期日期。';return}if(membershipForm.type!=='renew'&&(!Number.isInteger(balance)||balance<0)){membershipFeedback.value='余额必须是非负整数。';return}if(membershipForm.type==='replace'&&(['month','quarter','year'] as MembershipKind[]).includes(membershipForm.kind)&&balance!==0){membershipFeedback.value='期限卡余额必须为 0。';return}submitting.value=true;const payload:StudentUpdate={membership_change_type:membershipForm.type,membership_change_reason:reason};if(membershipForm.type==='renew'){payload.membership_starts_on=membershipForm.starts_on;payload.membership_expires_on=membershipForm.expires_on}else if(membershipForm.type==='replace'){payload.membership_kind=membershipForm.kind;payload.membership_starts_on=membershipForm.starts_on;payload.membership_expires_on=membershipForm.expires_on;payload.membership_balance=balance}else payload.membership_balance=balance;try{student.value=await studentsApi.update(student.value.id,payload);membershipForm.reason='';membershipBaseline.value=JSON.stringify(membershipForm);membershipFeedback.value='权益已保存。';const refreshed=await loadChangeSection();if(!refreshed)membershipFeedback.value='权益已保存但记录刷新失败，请单独重试审计记录。'}catch(error){membershipFeedback.value=safeMutationMessage(error,'权益未保存，请重试。')}finally{submitting.value=false}}
function validDate(value:string){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;const parsed=new Date(`${value}T00:00:00+08:00`);return !Number.isNaN(parsed.getTime())&&new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(parsed)===value}
function assessmentValidation(){if(!validDate(assessmentForm.assess_date)||assessmentForm.assess_date>today)return'评估日期不能晚于今天。';for(const [value,label] of [[assessmentForm.height,'身高'],[assessmentForm.weight,'体重']] as const)if(value!==null&&(!Number.isFinite(value)||value<=0))return`${label}必须大于 0。`;for(const [value,label] of [[assessmentForm.flexibility_score,'柔韧评分'],[assessmentForm.core_strength_score,'核心力量评分']] as const)if(value!==null&&(!Number.isInteger(value)||value<1||value>10))return`${label}必须是 1 至 10 的整数。`;return''}
async function saveAssessment(){if(!student.value||submitting.value||mediaBusy.value||!canCreateAssessment.value)return;actionFeedback.value='';const invalid=assessmentValidation();if(invalid){actionFeedback.value=invalid;return}submitting.value=true;try{const response=routeAssessmentId.value?await assessmentsApi.update(student.value.id,routeAssessmentId.value,{...assessmentForm}):await assessmentsApi.create(student.value.id,{...assessmentForm});Object.assign(assessmentForm,{assess_date:response.assess_date,height:response.height,weight:response.weight,posture_spine:response.posture_spine,posture_pelvis:response.posture_pelvis,posture_shoulder:response.posture_shoulder,flexibility_score:response.flexibility_score,core_strength_score:response.core_strength_score,photos:response.photos,notes:response.notes});assessmentUploader.value?.markBound(response.photos);assessmentBaseline.value=JSON.stringify(assessmentForm);bypassDirty.value=true;showToast('身体评估已保存');await router.push(`/admin/students/${student.value.id}/assessments`)}catch(error){const code=safeCode(error);actionFeedback.value=code==='assessment_date_conflict'?'同一天已有身体评估，请修改日期。':safeMutationMessage(error,'身体评估未保存，请重试。')}finally{submitting.value=false}}
onMounted(load)
</script>

<template>
  <div class="admin-students-workspace" :data-mode="mode">
    <AdminErrorNotice :feedback="feedback" @retry="props.mode==='list'?loadStudentList(true):load()" @back="router.push('/admin/students')"/>
    <div v-if="referenceFeedback" class="readonly-note" role="alert">{{referenceFeedback}} <button type="button" class="secondary" @click="loadReferences">重试选项</button></div>
    <LoadingSpinner :show="loading"/>

    <template v-if="mode==='list'">
      <form class="student-toolbar" @submit.prevent="loadStudentList()"><label>姓名或手机号<input v-model="q" data-testid="student-filter-q"></label><label>主门店<select v-model="homeStoreId" data-testid="student-filter-store"><option value="">全部</option><option v-for="store in stores" :key="store.id" :value="store.id">{{ store.name }}</option></select></label><label>主要训练师<select v-model="trainerId" data-testid="student-filter-trainer"><option value="">全部</option><option v-for="trainer in filterTrainers" :key="trainer.id" :value="trainer.id">{{trainer.name}}</option></select></label><label>会员状态<select v-model="membershipStatus" data-testid="student-filter-membership"><option value="">全部</option><option value="not_started">未生效</option><option value="active">有效</option><option value="expiring">7 日内到期</option><option value="expired">已到期</option></select></label><button data-testid="student-filter-submit">查询</button><button type="button" class="secondary" :disabled="refreshing" @click="loadStudentList(true)">{{refreshing?'刷新中…':'刷新'}}</button><button type="button" class="secondary" data-testid="student-filter-clear" @click="clearFilters">清空筛选</button><button type="button" data-testid="student-create-open" @click="openCreate">新建学员</button></form>
      <EmptyState v-if="!loading&&!students.length" title="暂无学员" :description="Object.keys(queryParams()).length?'没有符合当前筛选的学员':'当前范围尚无学员'"/>
      <div v-else class="responsive-table" role="table"><div class="table-row table-head" role="row"><span>学员</span><span>主门店 / 训练师</span><span>会员权益</span><span>最近上课</span></div><router-link v-for="item in students" :key="item.id" :to="`/admin/students/${item.id}`" class="table-row" role="row"><strong>{{ item.account.name }}<small>{{ item.account.mobile }}</small></strong><span>{{ item.home_store.name }}<small>{{ item.primary_trainer?.name||'未指定主要训练师' }}</small></span><span><MembershipStatusBadge :status="item.membership.validity_status"/><small>{{ membershipKindLabel(item.membership.kind) }} · 余额 {{ item.membership.balance }}</small></span><span>{{ item.latest_class_date||'暂无已完成出勤课程' }}</span></router-link></div>
      <van-dialog v-model:show="showCreate" title="新建学员与初始权益" :show-confirm-button="false"><form class="workspace-form" data-testid="create-form" @submit.prevent="createStudent"><label>姓名<input v-model="createForm.name" data-testid="create-name" required></label><label>手机号<input v-model="createForm.mobile" data-testid="create-mobile" required></label><label>初始密码<input v-model="createForm.password" data-testid="create-password" type="password" minlength="8" required></label><label v-if="auth.user?.role==='super_admin'">目标公司<select v-model="createForm.company_id" data-testid="create-company" required><option value="">请选择</option><option v-for="company in companies.filter(item=>item.status==='active')" :key="company.id" :value="company.id">{{company.name}}</option></select></label><label>主门店<select v-model="createForm.home_store_id" data-testid="create-store" required><option value="">请选择</option><option v-for="store in createStores" :key="store.id" :value="store.id">{{ store.name }}</option></select></label><label>主要训练师<select v-model="createForm.primary_trainer_id" data-testid="create-trainer"><option value="">暂不指定</option><option v-for="trainer in createTrainers" :key="trainer.id" :value="trainer.id">{{trainer.name}}</option></select></label><label>卡类型<select v-model="createForm.membership_kind"><option value="count">次卡</option><option value="month">月卡</option><option value="quarter">季卡</option><option value="year">年卡</option><option value="stored_value">储值卡</option></select></label><label>开始日<input v-model="createForm.membership_starts_on" type="date" required></label><label>到期日<input v-model="createForm.membership_expires_on" data-testid="create-expires" type="date" required></label><label>余额<input v-model.number="createForm.membership_balance" data-testid="create-balance" type="number" min="0" required></label><button :disabled="submitting">{{ submitting?'创建中…':'创建' }}</button></form></van-dialog>
    </template>

    <template v-if="student && mode==='detail'">
      <header class="student-summary"><PrivateMediaImage v-if="student.account.avatar" class="student-avatar" :reference="student.account.avatar" :alt="`${student.account.name}头像`"/><div v-else class="student-avatar fallback">{{ student.account.name.slice(0,1) }}</div><div><h2>{{ student.account.name }}</h2><p>{{ student.account.mobile }} · {{ student.home_store.name }}</p></div><b class="status-pill" :class="student.status">{{ student.status==='active'?'正常':'停用' }}</b></header>
      <p v-if="actionFeedback" class="readonly-note" role="alert">{{actionFeedback}}</p>
      <div class="detail-tabs"><section><h3>基本档案</h3><p>性别：{{ ({unspecified:'未说明',female:'女',male:'男',other:'其他'} as const)[student.gender] }} · 出生日期：{{ student.birth_date||'未填写' }}</p><p>紧急联系人：{{ student.emergency_contact||'未填写' }}</p><p>目标：{{ student.training_goal||'未填写' }} · 偏好：{{ student.preferred_style||'未填写' }}</p><button data-testid="student-profile-edit" @click="editProfile">编辑档案</button></section><section><h3>归属与状态</h3><p>主要训练师：{{student.primary_trainer?.name||'未指定'}}</p><button data-testid="trainer-assignment-open" :disabled="actionBusy" @click="beginTrainerAssignment">更换或解除主要训练师</button><button data-testid="student-status-action" :disabled="actionBusy" @click="changeStatus">{{student.status==='active'?'停用学员档案':'恢复学员档案'}}</button><p>停用受未履约预约、进行中规划和未完成课时档案约束；恢复不会恢复已取消的场次或预约。</p></section><section><h3>专业健康字段</h3><p>健康说明：{{ student.health_notes||'无' }}</p><p>伤病史：{{ student.injury_history||'无' }}</p><p>禁忌：{{ student.contraindications||'无' }}</p></section><section><h3>会员权益</h3><MembershipStatusBadge :status="student.membership.validity_status"/><p>{{ membershipKindLabel(student.membership.kind) }} · {{ student.membership.starts_on }} 至 {{ student.membership.expires_on }} · 余额 {{ student.membership.balance }}</p><router-link :to="`/admin/students/${student.id}/membership`">调整权益与查看审计</router-link><p v-if="changesLoading">正在读取权益审计…</p><p v-if="changesFeedback" role="alert">{{changesFeedback}} <button type="button" @click="loadChangeSection">重试审计</button></p></section><section><h3>身体评估</h3><p>{{ assessments.length }} 条历史记录；记录不可删除。</p><router-link :to="`/admin/students/${student.id}/assessments`">查看体测时间线</router-link><p v-if="assessmentLoading">正在读取体测记录…</p><p v-if="assessmentFeedback" role="alert">{{assessmentFeedback}} <button data-testid="assessment-retry" type="button" @click="loadAssessmentSection">重试体测</button></p></section></div><AssessmentComparisonCard :items="assessments"/>
      <van-dialog v-model:show="showProfile" title="编辑学员档案" :show-confirm-button="false"><form class="workspace-form" @submit.prevent="saveProfile"><label v-if="canMoveStore">主门店<select v-model="profileForm.home_store_id"><option v-for="store in stores.filter(item=>item.status==='active'&&item.company_id===student?.company_id)" :key="store.id" :value="Number(store.id)">{{store.name}}</option></select></label><label>性别<select v-model="profileForm.gender"><option value="unspecified">未说明</option><option value="female">女</option><option value="male">男</option><option value="other">其他</option></select></label><label>出生日期<input v-model="profileForm.birth_date" type="date" :max="today"></label><label>紧急联系人<input v-model="profileForm.emergency_contact"></label><label>训练目标<input v-model="profileForm.training_goal"></label><label>偏好风格<input v-model="profileForm.preferred_style"></label><label>健康说明<textarea v-model="profileForm.health_notes"/></label><label>伤病史<textarea v-model="profileForm.injury_history"/></label><label>禁忌事项<textarea v-model="profileForm.contraindications"/></label><button :disabled="submitting">{{ submitting?'保存中…':'保存档案' }}</button></form></van-dialog>
      <van-dialog v-model:show="showTrainerAssignment" title="更换或解除主要训练师" :show-confirm-button="false"><form class="workspace-form" @submit.prevent="saveTrainerAssignment"><p class="full">存在进行中的训练规划时，必须先完成或暂停规划。</p><label>主要训练师<select v-model="selectedTrainerId" data-testid="trainer-assignment-select"><option value="">解除主要训练师</option><option v-for="trainer in assignmentTrainers" :key="trainer.id" :value="trainer.id">{{trainer.name}}</option></select></label><button data-testid="trainer-assignment-submit" :disabled="actionBusy">确认变更</button></form></van-dialog>
    </template>

    <template v-if="student && mode==='assessments'"><div class="section-heading"><div><h2>{{ student.account.name }}的身体评估</h2><p>按评估日期查看；只比较真实存在的数值。</p></div><router-link v-if="canCreateAssessment" :to="`/admin/students/${student.id}/assessments/new`">新建评估</router-link></div><AssessmentComparisonCard :items="assessments"/><AssessmentTimeline :items="assessments" :student-id="student.id" :can-edit="canCreateAssessment"/></template>

    <template v-if="student && mode==='assessment-editor'"><div class="section-heading"><div><h2>{{ routeAssessmentId?'身体评估详情与修正':'新建身体评估' }}</h2><p>{{ student.account.name }} · {{ assessment?.recorder.name ? `录入人 ${assessment.recorder.name}` : '保存后记录录入人' }}</p></div></div><p v-if="!canCreateAssessment" class="readonly-note">当前角色只读，写操作已隐藏。</p><p v-if="actionFeedback" class="readonly-note" role="alert">{{actionFeedback}}</p><form class="workspace-form wide" data-testid="assessment-form" @submit.prevent="saveAssessment"><fieldset :disabled="!canCreateAssessment||submitting"><label>评估日期<input v-model="assessmentForm.assess_date" type="date" :max="today" required></label><label>身高 cm<input v-model.number="assessmentForm.height" data-testid="assessment-height" type="number" min="0.01" step="0.1"></label><label>体重 kg<input v-model.number="assessmentForm.weight" type="number" min="0.01" step="0.1"></label><label v-for="field in [{key:'posture_spine',label:'脊柱体态'},{key:'posture_pelvis',label:'骨盆体态'},{key:'posture_shoulder',label:'肩部体态'}]" :key="field.key">{{ field.label }}<select v-model="assessmentForm[field.key as 'posture_spine']"><option value="">请选择</option><option v-for="option in postureOptions" :key="option">{{ option }}</option></select></label><label>柔韧评分 {{ assessmentForm.flexibility_score??'未评分' }}<input v-model.number="assessmentForm.flexibility_score" data-testid="assessment-flexibility" type="range" min="1" max="10"></label><label>核心力量 {{ assessmentForm.core_strength_score??'未评分' }}<input v-model.number="assessmentForm.core_strength_score" type="range" min="1" max="10"></label><label class="full">备注<textarea v-model="assessmentForm.notes"/></label><div class="full"><strong>体测照片（最多 9 张）</strong><PrivateImageUploader v-if="canCreateAssessment" ref="assessmentUploader" v-model="assessmentForm.photos" purpose="body_assessment" :max-count="9" :company-id="auth.user?.role==='super_admin'?Number(student.company_id):undefined" :disabled="submitting" @busy="mediaBusy=$event"/><div v-else class="photo-strip"><PrivateMediaImage v-for="photo in assessmentForm.photos" :key="photo" :reference="photo" alt="体测照片"/></div><small>逐文件上传，允许部分成功；业务保存只提交成功引用。</small></div><button v-if="canCreateAssessment" :disabled="submitting||mediaBusy">{{ mediaBusy?'图片上传中…':submitting?'保存中…':'保存评估' }}</button></fieldset></form><p class="readonly-note">体测记录不可删除。</p></template>

    <template v-if="student && mode==='membership'"><div class="section-heading"><div><h2>{{ student.account.name }}的会员权益</h2><MembershipStatusBadge :status="student.membership.validity_status"/><p>{{ membershipKindLabel(student.membership.kind) }} · {{ student.membership.starts_on }} 至 {{ student.membership.expires_on }} · 余额 {{ student.membership.balance }}</p></div></div><MembershipEditorWithReason v-if="canManageMembership" :model-value="membershipForm" :submitting="submitting" @update:model-value="Object.assign(membershipForm,$event)" @submit="saveMembership"/><p v-if="membershipFeedback" class="readonly-note" role="status">{{membershipFeedback}}</p><section class="audit-panel"><h3>只读权益审计</h3><p v-if="changesLoading">正在刷新审计记录…</p><p v-if="changesFeedback" role="alert">{{changesFeedback}} <button data-testid="membership-audit-retry" type="button" @click="loadChangeSection">重试审计记录</button></p><MembershipChangeTimeline :items="changes"/></section></template>
  </div>
</template>

<style scoped>
.admin-students-workspace{display:grid;gap:18px;min-width:0}.student-toolbar,.workspace-form{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;padding:20px;border:1px solid #edf0f5;border-radius:18px;background:#fff}.student-toolbar label,.workspace-form label{display:grid;gap:6px;color:#596171;font-size:13px}.responsive-table{display:grid;overflow:hidden;border:1px solid #e9edf3;border-radius:18px;background:#fff}.table-row{display:grid;grid-template-columns:1.1fr 1fr 1fr .8fr;gap:14px;align-items:center;min-width:0;padding:15px 18px;border-bottom:1px solid #eef1f5;color:#1a1d23}.table-row:last-child{border-bottom:0}.table-row small,.table-row strong{display:block}.table-row small{margin-top:4px;color:#7b8290}.table-head{background:#f7f9fc;color:#667085;font-size:12px;font-weight:700}.status-pill{display:inline-flex;width:max-content;padding:4px 9px;border-radius:999px;color:#32704d;background:#e7f4ec;font-size:12px}.status-pill.expiring,.status-pill.expired,.status-pill.disabled{color:#a34836;background:#fff0ec}.student-summary{display:flex;align-items:center;gap:16px;padding:20px;border:1px solid #edf0f5;border-radius:18px;background:#fff}.student-summary h2,.student-summary p{margin:0}.student-summary .status-pill{margin-left:auto}.student-avatar{width:64px;height:64px;overflow:hidden;border-radius:50%}.fallback{display:grid;place-items:center;color:#376fc7;background:#edf4ff;font-size:24px;font-weight:700}.detail-tabs,.assessment-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.detail-tabs section,.assessment-grid article,.audit-panel{padding:20px;border:1px solid #edf0f5;border-radius:18px;background:#fff}.detail-tabs h3,.assessment-grid p{margin-top:0}.section-heading{display:flex;align-items:center;justify-content:space-between;gap:20px}.section-heading h2,.section-heading p{margin:0}.assessment-grid article header{display:flex;justify-content:space-between;gap:12px}.photo-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px}.photo-strip :deep(.private-image){aspect-ratio:1;overflow:hidden;border-radius:9px}.readonly-note{padding:14px 16px;border-radius:12px;color:#65584f;background:#f7f4f0}.workspace-form.wide fieldset{display:contents}.workspace-form .full{grid-column:1/-1}.workspace-form textarea{min-height:90px}@media(max-width:860px){.student-toolbar,.workspace-form{grid-template-columns:repeat(2,minmax(0,1fr))}.table-row{grid-template-columns:1fr 1fr}.table-head{display:none}.detail-tabs,.assessment-grid{grid-template-columns:1fr}}@media(max-width:560px){.student-toolbar,.workspace-form{grid-template-columns:1fr}.table-row{grid-template-columns:1fr;padding:16px}.student-summary{align-items:flex-start;flex-wrap:wrap}.student-summary .status-pill{margin-left:0}.section-heading{align-items:flex-start;flex-direction:column}.photo-strip{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}
</style>
