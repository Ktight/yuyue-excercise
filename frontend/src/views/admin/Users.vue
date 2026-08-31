<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { showToast } from 'vant'

import { usersApi, type AuthenticatedUser, type UserCreate, type UserRole } from '@/api/modules/auth'
import { companiesApi, storesApi, type Company, type Store } from '@/api/modules/companies'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const users = ref<AuthenticatedUser[]>([]), companies = ref<Company[]>([]), stores = ref<Store[]>([])
const loading = ref(true), refreshing = ref(false), submitting = ref(false), showForm = ref(false), error = ref(''), q = ref(''), role = ref('')
const today = new Date().toISOString().slice(0, 10)
const form = reactive({ mobile:'', password:'', name:'', role:'trainer' as UserRole, company_id:'', primary_store_id:'', status:'active' as const, membership_kind:'count' as NonNullable<UserCreate['membership_kind']>, membership_starts_on:today, membership_expires_on:'', membership_balance:0 })
const roleOptions = computed<UserRole[]>(() => {
  if (auth.user?.role === 'store_manager') return ['trainer','student']
  if (auth.user?.role === 'company_admin') return ['store_manager','trainer','student']
  return ['company_admin','store_manager','trainer','student']
})
const filteredStores = computed(() => form.company_id ? stores.value.filter(item => item.company_id === form.company_id) : stores.value)
const storeRequired = computed(() => ['store_manager','student'].includes(form.role))

watch(() => form.role, (value) => {
  if (value === 'company_admin') form.primary_store_id = ''
})
watch(() => form.company_id, () => {
  if (form.primary_store_id && !filteredStores.value.some(item => item.id === form.primary_store_id)) form.primary_store_id = ''
})

async function load() {
  loading.value = true; error.value = ''
  try {
    [users.value, companies.value, stores.value] = await Promise.all([
      usersApi.getList(Object.fromEntries(Object.entries({ q:q.value, role:role.value }).filter(([,value]) => value))),
      companiesApi.getList(), storesApi.getList(),
    ])
  } catch { error.value = '账号或组织数据加载失败' }
  finally { loading.value = false }
}
async function refresh() { try { await load() } finally { refreshing.value = false } }
async function create() {
  const payload: UserCreate = { mobile:form.mobile, password:form.password, name:form.name, role:form.role, status:form.status }
  if (auth.user?.role === 'super_admin') payload.company_id = Number(form.company_id)
  if (form.role !== 'company_admin') payload.primary_store_id = form.primary_store_id ? Number(form.primary_store_id) : null
  if (form.role === 'student') Object.assign(payload, { membership_kind:form.membership_kind, membership_starts_on:form.membership_starts_on, membership_expires_on:form.membership_expires_on, membership_balance:form.membership_balance })
  submitting.value = true
  try {
    await usersApi.create(payload); showToast('账号已创建'); showForm.value = false
    Object.assign(form, { mobile:'',password:'',name:'',role:'trainer',company_id:'',primary_store_id:'',status:'active',membership_kind:'count',membership_starts_on:today,membership_expires_on:'',membership_balance:0 })
    await load()
  } catch { showToast('创建失败，请检查角色、公司、门店、会员权益或手机号冲突') }
  finally { submitting.value = false }
}
onMounted(load)
</script>

<template>
  <section class="page"><header class="page-head"><div><h1>用户管理</h1><p>五类业务角色互斥，字段随角色和当前管理范围变化</p></div><van-button type="primary" @click="showForm=true">新增用户</van-button></header>
    <form class="toolbar" @submit.prevent="load"><input v-model="q" placeholder="姓名或手机号"><select v-model="role"><option value="">全部角色</option><option v-for="item in ['super_admin','company_admin','store_manager','trainer','student']" :key="item" :value="item">{{ item }}</option></select><button>查询</button></form>
    <van-dialog v-model:show="showForm" title="新增账号" :show-confirm-button="false"><form class="edit-form" @submit.prevent="create"><input v-model="form.mobile" required placeholder="手机号"><input v-model="form.password" required minlength="8" type="password" placeholder="初始密码"><input v-model="form.name" required placeholder="姓名"><select v-model="form.role"><option v-for="item in roleOptions" :key="item" :value="item">{{ item }}</option></select>
      <select v-if="auth.user?.role==='super_admin'" v-model="form.company_id" required><option value="">选择公司</option><option v-for="item in companies" :key="item.id" :value="item.id">{{ item.name }}</option></select>
      <select v-if="form.role!=='company_admin'" v-model="form.primary_store_id" :required="storeRequired"><option value="">{{ storeRequired ? '选择主门店' : '无主门店（可选）' }}</option><option v-for="item in filteredStores" :key="item.id" :value="item.id">{{ item.name }}</option></select>
      <template v-if="form.role==='student'"><select v-model="form.membership_kind"><option value="count">次卡</option><option value="month">月卡</option><option value="quarter">季卡</option><option value="year">年卡</option><option value="stored_value">储值</option></select><input v-model="form.membership_starts_on" type="date" required><input v-model="form.membership_expires_on" type="date" required><input v-model.number="form.membership_balance" type="number" min="0" required placeholder="初始余额"></template>
      <select v-model="form.status"><option value="active">正常</option><option value="disabled">停用</option></select><button :disabled="submitting">{{ submitting ? '创建中…' : '创建账号' }}</button><button type="button" class="secondary" @click="showForm=false">取消</button>
    </form></van-dialog>
    <van-pull-refresh v-model="refreshing" @refresh="refresh"><LoadingSpinner :show="loading"/><p v-if="error" class="error">{{ error }}</p><EmptyState v-else-if="!loading&&!users.length" title="暂无账号"/><van-list><div class="table"><van-cell v-for="user in users" :key="user.id"><div class="row"><strong>{{ user.name }}</strong><span>{{ user.mobile }}</span><span>{{ user.role }}</span><span class="status" :class="user.status">{{ user.status === 'active' ? '正常' : '停用' }}</span></div></van-cell></div></van-list></van-pull-refresh>
  </section>
</template>
