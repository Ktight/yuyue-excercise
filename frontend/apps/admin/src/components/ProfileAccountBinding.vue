<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { PhCheckCircle, PhLink, PhPlus, PhWarningCircle } from '@phosphor-icons/vue'
import { accountApi, ApiError, peopleApi, type Account } from '@newyoga/api-client'

const props = defineProps<{
  kind: 'coach' | 'member'
  profileId: string
  accountId: string | null
}>()
const emit = defineEmits<{ changed: [] }>()

const accounts = ref<Account[]>([])
const selectedAccountId = ref('')
const mobile = ref('')
const password = ref('')
const loading = ref(false)
const saving = ref(false)
const notice = ref('')

const role = computed(() => props.kind)
const noun = computed(() => props.kind === 'coach' ? '教练' : '会员')
const eligibleAccounts = computed(() => accounts.value.filter((account) => (
  account.status === 'active'
  && account.roles.includes(role.value)
  && (props.kind === 'coach' ? account.coach_profile_id : account.member_profile_id) === null
)))

async function load() {
  loading.value = true
  try {
    accounts.value = await accountApi.all()
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '账号列表读取失败。'
  } finally {
    loading.value = false
  }
}

async function bind(accountId: string) {
  if (!accountId || saving.value) return
  saving.value = true
  notice.value = ''
  try {
    if (props.kind === 'coach') await peopleApi.bindCoachAccount(props.profileId, accountId)
    else await peopleApi.bindMemberAccount(props.profileId, accountId)
    notice.value = `${noun.value}账号已绑定。`
    selectedAccountId.value = ''
    emit('changed')
    await load()
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '账号绑定失败。'
  } finally {
    saving.value = false
  }
}

async function createAndBind() {
  if (!mobile.value.trim() || password.value.length < 8 || saving.value) return
  saving.value = true
  notice.value = ''
  try {
    const created = await accountApi.create({
      mobile: mobile.value.trim(), password: password.value, role_codes: [role.value],
    })
    if (props.kind === 'coach') await peopleApi.bindCoachAccount(props.profileId, created.data.id)
    else await peopleApi.bindMemberAccount(props.profileId, created.data.id)
    mobile.value = ''
    password.value = ''
    notice.value = `登录账号已创建并绑定到${noun.value}。`
    emit('changed')
    await load()
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '账号创建或绑定失败。'
    await load()
  } finally {
    saving.value = false
  }
}

async function unbind() {
  if (!props.accountId || saving.value) return
  saving.value = true
  notice.value = ''
  try {
    if (props.kind === 'coach') await peopleApi.bindCoachAccount(props.profileId, null)
    else await peopleApi.bindMemberAccount(props.profileId, null)
    notice.value = `${noun.value}账号已解绑。`
    emit('changed')
    await load()
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : '账号解绑失败。'
  } finally {
    saving.value = false
  }
}

onMounted(load)
watch(() => props.profileId, load)
</script>

<template>
  <section class="panel relationship-panel">
    <div class="panel-title">
      <div><p class="eyebrow">ACCOUNT BINDING</p><h2>登录账号绑定</h2></div>
      <PhLink :size="20" />
    </div>

    <div v-if="accountId" class="binding-current">
      <PhCheckCircle :size="19" weight="fill" />
      <span><strong>已绑定账号 #{{ accountId }}</strong><small>{{ noun }}可参与正式业务流程</small></span>
      <button type="button" :disabled="saving" @click="unbind">解除绑定</button>
    </div>

    <template v-else>
      <div class="binding-warning">
        <PhWarningCircle :size="18" />
        <span>未绑定账号的{{ noun }}不能参与会员分配或创建课程。</span>
      </div>
      <div class="binding-row">
        <select v-model="selectedAccountId" :disabled="loading || saving">
          <option value="">选择已有未绑定的{{ noun }}账号</option>
          <option v-for="account in eligibleAccounts" :key="account.id" :value="account.id">
            {{ account.mobile }} · 账号 #{{ account.id }}
          </option>
        </select>
        <button type="button" :disabled="!selectedAccountId || saving" @click="bind(selectedAccountId)">绑定</button>
      </div>
      <div class="binding-create">
        <div><PhPlus :size="16" /><strong>没有可用账号？创建并绑定</strong></div>
        <div class="binding-row">
          <input v-model="mobile" maxlength="32" placeholder="登录手机号" autocomplete="off" />
          <input v-model="password" type="password" minlength="8" placeholder="初始密码（至少 8 位）" autocomplete="new-password" />
          <button type="button" :disabled="!mobile.trim() || password.length < 8 || saving" @click="createAndBind">创建</button>
        </div>
      </div>
    </template>
    <p v-if="notice" class="binding-notice" role="status">{{ notice }}</p>
  </section>
</template>

<style scoped>
.relationship-panel{overflow:hidden}.relationship-panel>.panel-title>svg{color:#999}.binding-current,.binding-warning{display:flex;margin:18px 24px;padding:14px;align-items:center;gap:10px;border-radius:12px}.binding-current{color:#08765a;background:#edf9f5}.binding-warning{color:#8a5a10;background:#fff8e8}.binding-current span{display:grid;flex:1;gap:3px}.binding-current small{opacity:.72}.binding-current button,.binding-row button{height:36px;padding:0 14px;border:0;border-radius:9px;color:#fff;background:#111;cursor:pointer}.binding-current button{color:#555;background:#fff}.binding-row{display:grid;margin:14px 24px;grid-template-columns:minmax(0,1fr) auto;gap:8px}.binding-row select,.binding-row input{min-width:0;height:40px;padding:0 12px;border:1px solid #ddd;border-radius:10px;background:#fff}.binding-create{margin:0 24px 20px;padding:14px;border:1px solid #eee;border-radius:12px;background:#fafafa}.binding-create>div:first-child{display:flex;align-items:center;gap:7px}.binding-create .binding-row{margin:12px 0 0;grid-template-columns:1fr 1fr auto}.binding-notice{margin:-6px 24px 18px;color:#555;font-size:11px}.binding-row button:disabled,.binding-current button:disabled{opacity:.45;cursor:not-allowed}@media(max-width:720px){.binding-create .binding-row{grid-template-columns:1fr}.binding-row{grid-template-columns:1fr}.binding-row button{width:100%}}
</style>
