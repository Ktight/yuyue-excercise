<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { isAxiosError } from 'axios'
import { useRouter } from 'vue-router'

import { alertsApi, type AlertDispositionFilter, type AlertListResponse, type OperationalAlert } from '@/api/modules/alerts'
import AsyncPageState from '@/components/common/AsyncPageState.vue'
import { useAlertsStore } from '@/stores/alerts'
import { safeAlertLink } from '@/utils/safeAlertLink'

const router = useRouter()
const alertState = useAlertsStore()
const filter = ref<AlertDispositionFilter>('all')
const items = ref<OperationalAlert[]>([])
const pageState = ref<'loading'|'ready'|'empty'|'error'>('loading')
const refreshing = ref(false)
const loadError = ref('')
const notice = ref('')
const pendingKeys = reactive(new Set<string>())
const itemErrors = reactive<Record<string,string>>({})
const readAllPending = ref(false)
let requestSequence = 0

const filterLabel = computed(() => ({ all:'全部提醒', unread:'未读提醒', read:'已读提醒' })[filter.value])
const severityLabel = (severity: unknown) => severity === 'danger' ? '紧急' : severity === 'warning' ? '注意' : '提示'
const severityClass = (severity: unknown) => ['danger','warning','info'].includes(String(severity)) ? String(severity) : 'info'
const detailLink = (item: OperationalAlert) => safeAlertLink(router, item.link)
const pending = (item: OperationalAlert) => pendingKeys.has(item.key)
const anySinglePending = computed(() => pendingKeys.size > 0)

function safeError(error: unknown, context: 'load'|'action') {
  if (!isAxiosError(error) || !error.response) return '无法连接服务器，请检查网络后重试。'
  const status = error.response.status
  if (status === 403) return '你没有权限查看或处置这些提醒。'
  if (status === 400) return context === 'load' ? '提醒筛选无效，请重新选择。' : '无法完成此操作，请刷新后重试。'
  if (status === 404 || status === 409) return context === 'load' ? '提醒数据已变化，请重试。' : '提醒状态已变化。'
  if (status >= 500) return '提醒服务暂时不可用，请稍后重试。'
  return '提醒加载失败，请稍后重试。'
}

function visibleResults(response: AlertListResponse) {
  return response.results.filter(item => item.disposition !== ('ignored' as never))
}

function applyList(response: AlertListResponse) {
  items.value = visibleResults(response)
  alertState.synchronizeList(response.unread_count, response.results, filter.value !== 'read')
  pageState.value = items.value.length ? 'ready' : 'empty'
}

async function load(initial = false) {
  const sequence = ++requestSequence
  if (initial || !items.value.length) pageState.value = 'loading'
  else refreshing.value = true
  loadError.value = ''
  try {
    const response = await alertsApi.list(filter.value)
    if (sequence !== requestSequence) return false
    applyList(response)
    return true
  } catch (error) {
    if (sequence !== requestSequence) return false
    loadError.value = safeError(error, 'load')
    if (!items.value.length) pageState.value = 'error'
    return false
  } finally {
    if (sequence === requestSequence) refreshing.value = false
  }
}

async function dispose(item: OperationalAlert, action: 'read'|'ignore') {
  if (readAllPending.value || pendingKeys.has(item.key)) return
  pendingKeys.add(item.key)
  delete itemErrors[item.key]
  notice.value = ''
  try {
    if (action === 'read') await alertsApi.read(item.key)
    else await alertsApi.ignore(item.key)
    await load(false)
  } catch (error) {
    const message = safeError(error, 'action')
    if (isAxiosError(error) && [404,409].includes(error.response?.status ?? 0)) {
      const synchronized = await load(false)
      if (synchronized) notice.value = '提醒状态已变化，列表已同步。'
    } else itemErrors[item.key] = message
  } finally {
    pendingKeys.delete(item.key)
  }
}

async function readAll() {
  if (readAllPending.value || pendingKeys.size > 0) return
  readAllPending.value = true
  notice.value = ''
  try {
    const response = await alertsApi.readAll()
    const visible = visibleResults(response)
    alertState.synchronize(response.unread_count, visible)
    items.value = visible.filter(item => filter.value === 'all' || item.disposition === filter.value)
    pageState.value = items.value.length ? 'ready' : 'empty'
    notice.value = response.updated_count ? `已将 ${response.updated_count} 条提醒标为已读。` : '提醒状态已是最新。'
  } catch (error) {
    loadError.value = safeError(error, 'action')
  } finally {
    readAllPending.value = false
  }
}

watch(filter, () => { items.value = []; notice.value = ''; void load(true) })
onMounted(() => void load(true))
</script>

<template>
  <main class="common-page alerts-page" data-page-id="G07">
    <header class="page-heading alert-heading">
      <div><p class="eyebrow">消息中心</p><h1>提醒中心</h1><p>查看需要关注的运营事项，并管理自己的提醒状态。</p></div>
      <span v-if="alertState.unreadCount" class="unread-summary">{{ alertState.unreadCount }} 条未读</span>
    </header>

    <nav class="alert-filters" aria-label="提醒筛选">
      <button v-for="option in (['all','unread','read'] as const)" :key="option" type="button" :class="{ active:filter===option }" :aria-pressed="filter===option" @click="filter=option">
        {{ ({ all:'全部', unread:'未读', read:'已读' })[option] }}
      </button>
      <button class="secondary refresh" type="button" :disabled="refreshing" @click="load(false)">{{ refreshing?'刷新中…':'刷新' }}</button>
      <button v-if="alertState.unreadCount" data-testid="read-all" type="button" :disabled="readAllPending||anySinglePending" @click="readAll">{{ readAllPending?'处理中…':'全部标为已读' }}</button>
    </nav>

    <p v-if="notice" class="alert-notice" role="status">{{ notice }}</p>
    <p v-if="loadError && pageState!=='error'" class="alert-error" role="alert">{{ loadError }} <button class="text-button" type="button" @click="load(false)">重试</button></p>

    <AsyncPageState v-if="pageState==='loading'" state="loading" title="正在加载提醒" />
    <AsyncPageState v-else-if="pageState==='error'" state="error" title="提醒加载失败" :description="loadError" action-text="重新加载" @action="load(true)" />
    <AsyncPageState v-else-if="pageState==='empty'" state="empty" :title="filter==='all'?'暂无提醒':`${filterLabel}为空`" description="当前没有需要展示的提醒。" />
    <section v-else class="alert-list" :aria-label="filterLabel">
      <article v-for="item in items" :key="item.key" class="alert-card" :data-severity="severityClass(item.severity)">
        <div class="alert-copy"><span class="severity">{{ severityLabel(item.severity) }}</span><p>{{ item.message }}</p></div>
        <div class="alert-actions">
          <button v-if="detailLink(item)" data-testid="alert-detail" class="secondary" type="button" @click="router.push(detailLink(item)!)">查看详情</button>
          <button v-if="item.disposition==='unread'" type="button" :disabled="readAllPending||pending(item)" @click="dispose(item,'read')">{{ pending(item)?'处理中…':'标为已读' }}</button>
          <button v-if="item.disposition==='unread'||item.disposition==='read'" class="danger" type="button" :disabled="readAllPending||pending(item)" @click="dispose(item,'ignore')">{{ pending(item)?'处理中…':'忽略' }}</button>
        </div>
        <p v-if="itemErrors[item.key]" class="item-error" role="alert">{{ itemErrors[item.key] }}</p>
      </article>
    </section>
  </main>
</template>

<style scoped>
.alerts-page{width:min(100%,860px)}.alert-heading{display:flex;align-items:flex-start;justify-content:space-between;gap:18px}.unread-summary{padding:7px 12px;border-radius:99px;color:#315fbe;background:var(--color-primary-lighter);font-weight:700;white-space:nowrap}.alert-filters{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px}.alert-filters button{color:var(--color-text-secondary);background:#fff;border:1px solid var(--color-border)}.alert-filters button.active{color:#fff;background:var(--color-primary);border-color:var(--color-primary)}.alert-filters .refresh{margin-left:auto}.alert-list{display:grid;gap:12px}.alert-card{display:grid;gap:14px;padding:18px;border:1px solid var(--color-border-light);border-left:4px solid #7ea7ee;border-radius:var(--radius-md);background:#fff;box-shadow:var(--shadow-xs)}.alert-card[data-severity="danger"]{border-left-color:var(--color-danger)}.alert-card[data-severity="warning"]{border-left-color:#e6a23c}.alert-copy{display:flex;align-items:flex-start;gap:12px}.alert-copy p{margin:0;overflow-wrap:anywhere}.severity{flex:none;padding:3px 8px;border-radius:99px;color:var(--color-text-secondary);background:var(--color-bg);font-size:12px;font-weight:700}.alert-actions{display:flex;flex-wrap:wrap;gap:8px}.alert-actions button{min-height:38px;padding:7px 12px}.item-error,.alert-error,.alert-notice{padding:10px 12px;margin:0;border-radius:10px}.item-error,.alert-error{color:#962f2f;background:#fff0f0}.alert-notice{color:#276847;background:#eaf7ee}.text-button{min-height:auto;padding:0;color:inherit;background:transparent;text-decoration:underline}@media(max-width:560px){.alert-heading{display:grid}.alert-filters .refresh{margin-left:0}.alert-copy{display:grid;gap:8px}}
.alert-card{border-color:var(--color-border);border-left-width:3px;box-shadow:var(--shadow-xs)}
.alert-filters{padding:5px;border-radius:999px;background:var(--color-primary-lighter)}
.alert-filters button{min-height:40px;border-color:transparent;background:transparent}
.alert-filters button.active{border-color:var(--color-primary);background:var(--color-primary)}
.alert-filters [data-testid="read-all"]{margin-left:auto;border-color:var(--color-primary);color:#fff;background:var(--color-primary)}
.alert-filters .refresh{margin-left:auto;border-color:var(--color-border);background:#fff}
</style>
