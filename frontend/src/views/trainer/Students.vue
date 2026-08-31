<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, reactive, ref } from 'vue'
import { showConfirmDialog, showToast } from 'vant'

import { storesApi, type Store } from '@/api/modules/companies'
import { studentsApi, type MembershipKind, type StudentProfile } from '@/api/modules/members'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import { useUnsavedChangesGuard } from '@/composables/useUnsavedChangesGuard'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const students = ref<StudentProfile[]>([]), stores = ref<Store[]>([])
const isTrainer=computed(()=>auth.user?.role==='trainer')
const loading = ref(false), refreshing=ref(false), saving = ref(false), q = ref(''), validity = ref(''), storeFilter = ref(''), showForm = ref(false), listError=ref(''), referenceError=ref(''), creationError=ref('')
const referencesLoading=ref(false),referencesRefreshing=ref(false),referencesLoaded=ref(false)
const creationFieldErrors=reactive<Record<string,string>>({})
const today = new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())
const form = reactive({
  mobile: '', password: '', name: '', home_store_id: '',
  gender: 'unspecified' as StudentProfile['gender'], birth_date:'', training_goal: '', health_notes: '',
  membership_kind: 'count' as MembershipKind, membership_starts_on: today,
  membership_expires_on: '', membership_balance: 0,
})
const creationStores = computed(() => auth.user?.primary_store_id
  ? stores.value.filter((store) => store.status==='active'&&String(store.id) === String(auth.user?.primary_store_id))
  : stores.value.filter(store=>store.status==='active'&&String(store.company_id)===String(auth.user?.company_id)))
const createBaseline=ref(''),createDirty=computed(()=>showForm.value&&createBaseline.value!==''&&JSON.stringify(form)!==createBaseline.value),bypassDirty=ref(false)
useUnsavedChangesGuard(createDirty,bypassDirty)
const kindLabel:Record<MembershipKind,string>={count:'次卡',month:'月卡',quarter:'季卡',year:'年卡',stored_value:'储值卡'}
const validityLabel:Record<string,string>={active:'有效',expiring:'即将到期',expired:'已到期',not_started:'未生效'}
let listGeneration=0,referenceGeneration=0

function params(){return Object.fromEntries(Object.entries({q:q.value.trim(),membership_status:validity.value,home_store_id:storeFilter.value}).filter(([,value])=>value))}
async function loadList(background=false) {
  if(!isTrainer.value)return false
  const generation=++listGeneration;if(background)refreshing.value=true;else loading.value=true;listError.value=''
  try {
    const result=await studentsApi.getList(params());if(generation===listGeneration)students.value=result.filter(item=>String(item.primary_trainer?.id)===String(auth.user?.id))
    return generation===listGeneration
  }catch{if(generation===listGeneration)listError.value='学员列表读取失败，请稍后重试。';return false}finally{if(generation===listGeneration){loading.value=false;refreshing.value=false}}
}
async function loadReferences(background=false){
  if(!isTrainer.value)return false
  const generation=++referenceGeneration
  if(background)referencesRefreshing.value=true;else referencesLoading.value=true
  referenceError.value=''
  try{const result=await storesApi.getList();if(generation!==referenceGeneration)return false;stores.value=result;referencesLoaded.value=true;if(auth.user?.primary_store_id)form.home_store_id=String(auth.user.primary_store_id);return true}
  catch{if(generation===referenceGeneration)referenceError.value='门店选项读取失败，请重试。';return false}
  finally{if(generation===referenceGeneration){referencesLoading.value=false;referencesRefreshing.value=false}}
}
async function load() {
  if(!isTrainer.value)return
  await Promise.allSettled([loadList(),loadReferences()])
}

function validDate(value:string){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;const date=new Date(`${value}T00:00:00Z`);return !Number.isNaN(date.getTime())&&date.toISOString().slice(0,10)===value}
function clearCreationErrors(){for(const key of Object.keys(creationFieldErrors))delete creationFieldErrors[key]}
function assignCreationFailure(error:unknown){
  clearCreationErrors()
  if(!axios.isAxiosError(error)||!error.response){creationError.value=!axios.isAxiosError(error)||error.response?'创建未完成，账号、学员档案、权益和审计均未创建，请稍后重试。':'无法连接服务器，账号、学员档案、权益和审计均未创建。';return}
  const fields=(error.response.data as {error?:{details?:{fields?:Record<string,unknown>}}}|undefined)?.error?.details?.fields??{}
  const labels:Record<string,string>={mobile:'请检查手机号。',password:'请检查初始密码。',name:'请检查学员姓名。',home_store_id:'请选择当前范围内的正常门店。',gender:'请选择有效性别。',birth_date:'请检查出生日期。',membership_kind:'请选择有效卡类型。',membership_starts_on:'请检查权益开始日期。',membership_expires_on:'请检查权益到期日期。',membership_balance:'请检查权益余额。'}
  for(const [key,message] of Object.entries(labels))if(key in fields)creationFieldErrors[key]=message
  const fieldMessage=Object.values(creationFieldErrors)[0]
  creationError.value=error.response.status===400&&fieldMessage?`${fieldMessage}账号、学员档案、权益和审计均未创建。`:error.response.status===409?'该手机号已存在账号或申请，账号、学员档案、权益和审计均未创建。':error.response.status===403?'当前账号无权创建该学员，所有资料均未创建。':error.response.status>=500?'服务暂时不可用，所有资料均未创建。':'请检查标记字段；账号、学员档案、权益和审计均未创建。'
}

async function create() {
  if (!isTrainer.value||saving.value) return
  creationError.value='';clearCreationErrors()
  const mobile=form.mobile.trim(),name=form.name.trim(),password=form.password,balance=Number(form.membership_balance),storeId=Number(form.home_store_id)
  if(!name){creationError.value='请输入学员姓名。';return}
  if(!/^1\d{10}$/.test(mobile)){creationError.value='请输入 1 开头的 11 位手机号。';return}
  if(password.length<8){creationError.value='初始密码至少 8 位。';return}
  if(!creationStores.value.some(item=>Number(item.id)===storeId)){creationError.value='请选择当前范围内的正常门店。';return}
  if(!(['unspecified','female','male','other'] as string[]).includes(form.gender)){creationError.value='请选择有效性别。';return}
  if(form.birth_date&&(!validDate(form.birth_date)||form.birth_date>today)){creationError.value='出生日期必须是真实且不能晚于今天。';return}
  if(!(['count','month','quarter','year','stored_value'] as string[]).includes(form.membership_kind)){creationError.value='请选择有效卡类型。';return}
  if(!validDate(form.membership_starts_on)||!validDate(form.membership_expires_on)||form.membership_starts_on>form.membership_expires_on){creationError.value='请输入真实日期，且开始日期不能晚于到期日期。';return}
  if(!Number.isInteger(balance)||balance<0||(['month','quarter','year'] as MembershipKind[]).includes(form.membership_kind)&&balance!==0){creationError.value='余额必须是非负整数，期限卡余额必须为 0。';return}
  saving.value = true
  try {
    await studentsApi.create({mobile,password,name,home_store_id:storeId,gender:form.gender,...(form.birth_date?{birth_date:form.birth_date}:{}),training_goal:form.training_goal,health_notes:form.health_notes,membership_kind:form.membership_kind,membership_starts_on:form.membership_starts_on,membership_expires_on:form.membership_expires_on,membership_balance:balance})
    form.password='';showForm.value=false;createBaseline.value=JSON.stringify(form);showToast('学员、档案、权益与审计已创建');await loadList(true)
  } catch(error) { assignCreationFailure(error) }
  finally { saving.value = false }
}
function clearFilters(){q.value='';validity.value='';storeFilter.value='';void loadList()}
function openCreate(){if(!isTrainer.value)return;creationError.value='';clearCreationErrors();createBaseline.value=JSON.stringify(form);showForm.value=true}
async function closeCreate(){
  if(saving.value)return
  if(createDirty.value){try{await showConfirmDialog({title:'放弃新建学员？',message:'未保存的输入将被清除。'})}catch{return}}
  if(createBaseline.value)Object.assign(form,JSON.parse(createBaseline.value));creationError.value='';clearCreationErrors();showForm.value=false;createBaseline.value=''
}
function handleDialogVisibility(value:boolean){if(!value)void closeCreate()}
onMounted(load)
</script>

<template>
  <section class="mobile-page">
    <p v-if="!isTrainer" class="notice error">当前账号不能使用训练师学员工作区。</p>
    <template v-else>
    <header class="page-head"><div><h1>我的学员</h1><p>只显示已分配给当前教练的学员</p></div></header>
    <p v-if="referencesLoading" class="notice">正在读取门店选项…</p><p v-else-if="referencesRefreshing" class="notice">正在刷新门店选项…</p>
    <p v-if="referenceError" class="notice error">{{referenceError}} <button type="button" @click="loadReferences(true)">重试门店</button></p>
    <p v-if="listError" class="notice error">{{listError}} <button type="button" @click="loadList(true)">重试列表</button></p>
    <form class="toolbar" @submit.prevent="loadList()">
      <input v-model="q" placeholder="姓名或手机号">
      <select v-model="storeFilter"><option value="">全部门店</option><option v-for="store in stores" :key="store.id" :value="store.id">{{ store.name }}</option></select>
      <select disabled aria-label="主要训练师"><option>{{ auth.user?.name || '当前训练师' }}</option></select>
      <select v-model="validity"><option value="">全部会籍</option><option value="active">有效</option><option value="expiring">即将到期</option><option value="expired">已到期</option><option value="not_started">未生效</option></select>
      <button>搜索</button><button type="button" :disabled="refreshing" @click="loadList(true)">{{refreshing?'刷新中…':'刷新'}}</button><button type="button" @click="clearFilters">清空筛选</button>
    </form>
    <van-dialog :show="showForm" title="新建学员" :show-confirm-button="false" close-on-click-overlay @update:show="handleDialogVisibility">
      <form class="edit-form student-dialog-form" data-testid="trainer-create-form" @submit.prevent="create">
        <input v-model="form.name" data-testid="trainer-create-name" required placeholder="姓名"><small v-if="creationFieldErrors.name" class="field-error">{{creationFieldErrors.name}}</small><input v-model="form.mobile" data-testid="trainer-create-mobile" required placeholder="手机号"><small v-if="creationFieldErrors.mobile" class="field-error">{{creationFieldErrors.mobile}}</small><input v-model="form.password" data-testid="trainer-create-password" required minlength="8" type="password" placeholder="初始密码"><small v-if="creationFieldErrors.password" class="field-error">{{creationFieldErrors.password}}</small>
        <select v-model="form.home_store_id" data-testid="trainer-create-store" :disabled="Boolean(auth.user?.primary_store_id)" required><option value="">主门店</option><option v-for="store in creationStores" :key="store.id" :value="store.id">{{ store.name }}</option></select>
        <p class="hint">{{ auth.user?.primary_store_id ? '按训练师主门店创建；系统自动将你设为主要训练师。' : '你没有主门店，必须显式选择一个本公司正常门店；系统自动将你设为主要训练师。' }}</p>
        <select v-model="form.gender" data-testid="trainer-create-gender"><option value="unspecified">未说明</option><option value="female">女</option><option value="male">男</option><option value="other">其他</option></select><input v-model="form.birth_date" data-testid="trainer-create-birth-date" type="date" :max="today" placeholder="出生日期">
        <input v-model="form.training_goal" placeholder="训练目标"><input v-model="form.health_notes" placeholder="健康备注（专业字段）">
        <select v-model="form.membership_kind"><option value="count">次卡</option><option value="month">月卡</option><option value="quarter">季卡</option><option value="year">年卡</option><option value="stored_value">储值</option></select>
        <input v-model="form.membership_starts_on" type="date" required><input v-model="form.membership_expires_on" data-testid="trainer-create-expires" type="date" required><input v-model.number="form.membership_balance" min="0" type="number" placeholder="余额">
        <p v-if="creationError" class="error" role="alert">{{creationError}}</p>
        <button :disabled="saving">{{ saving ? '创建中…' : '创建学员' }}</button><button type="button" class="secondary" @click="closeCreate">取消</button>
      </form>
    </van-dialog>
    <LoadingSpinner :show="loading"/><EmptyState v-if="!loading && !students.length" title="暂无学员" :description="q||validity||storeFilter?'没有符合当前筛选的负责学员':'当前还没有负责学员'"/>
    <div class="student-list">
      <router-link v-for="student in students" :key="student.id" :to="`/trainer/students/${student.id}`" class="student-card-link">
        <van-card :title="student.account.name" :desc="`${student.account.mobile} · ${student.home_store.name}`">
          <template #thumb><PrivateMediaImage v-if="student.account.avatar" class="avatar" :reference="student.account.avatar" :alt="`${student.account.name}头像`"/><div v-else class="avatar" aria-hidden="true">{{ student.account.name.slice(0, 1) }}</div></template>
          <template #tags><van-tag :type="['expired', 'expiring'].includes(student.membership.validity_status) ? 'danger' : 'success'">{{ validityLabel[student.membership.validity_status]||'未知状态' }}</van-tag> <van-tag plain>{{ kindLabel[student.membership.kind]||'未知类型' }}</van-tag></template>
          <template #price><span :class="{ 'membership-danger': ['expired', 'expiring'].includes(student.membership.validity_status) }">到期 {{ student.membership.expires_on }} · 余额 {{ student.membership.balance }}</span></template>
          <template #footer><p>{{ student.training_goal || '尚未设置训练目标' }}</p><small>最近上课日期：{{ student.latest_class_date || '暂无已完成出勤课程' }}</small></template>
        </van-card>
      </router-link>
    </div>
    <van-button class="student-fab" data-testid="trainer-create-open" round type="primary" icon="plus" aria-label="新建学员" @click="openCreate">新建学员</van-button>
    </template>
  </section>
</template>

<style scoped>
.student-dialog-form { max-height: 75vh; overflow-y: auto; margin: 0; border: 0; box-shadow: none; }
.student-card-link { display: block; margin-bottom: 12px; color: inherit; text-decoration: none; }
.student-card-link :deep(.van-card){border:1px solid #e5e7eb;border-radius:12px;background:#fff;box-shadow:none}
.avatar { width: 72px; height: 72px; overflow: hidden; border-radius: 50%; }
.membership-danger { color: #c43d32; font-weight: 700; }
.student-fab { position: fixed; right: 20px; bottom: 84px; z-index: 20; border-color:#111;background:#111;box-shadow:0 4px 12px rgba(0,0,0,.12); }
@media(max-width:680px){.student-card-link :deep(.van-card){padding:14px}.student-fab{min-height:44px}}
</style>
