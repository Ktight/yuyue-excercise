<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { showToast } from 'vant'

import { companiesApi, emptyWeeklyBusinessHours, roomsApi, storesApi, type Company, type Room, type Store } from '@/api/modules/companies'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import WeeklyBusinessHoursEditor from '@/components/domain/WeeklyBusinessHoursEditor.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute(), auth = useAuthStore(), companyId = String(route.params.companyId ?? route.params.id)
const company = ref<Company>(), allStores = ref<Store[]>([]), allRooms = ref<Room[]>([]), loading = ref(true), error = ref('')
const showStoreForm = ref(false), showRoomForm = ref(false), selectedStoreId = ref('')
const storeForm = reactive({ name:'',address:'',contact_mobile:'',weekly_business_hours:emptyWeeklyBusinessHours(),status:'active' as const })
const roomForm = reactive({ name:'',capacity:1,facilities:'',status:'active' as const })
const stores = computed(() => allStores.value.filter(item => item.company_id === companyId))
const roomsByStore = (storeId: string) => allRooms.value.filter(item => item.store_id === storeId)

async function load() {
  loading.value = true; error.value = ''
  try { [company.value, allStores.value, allRooms.value] = await Promise.all([companiesApi.getDetail(companyId), storesApi.getList(), roomsApi.getList()]) }
  catch { error.value = '公司不存在、无权访问或组织数据加载失败' }
  finally { loading.value = false }
}
async function createStore() {
  try { await storesApi.create({ ...storeForm, company_id:Number(companyId) } as unknown as Parameters<typeof storesApi.create>[0]); showToast('门店已创建'); showStoreForm.value=false; Object.assign(storeForm,{name:'',address:'',contact_mobile:'',weekly_business_hours:emptyWeeklyBusinessHours(),status:'active'}); await load() }
  catch { showToast('门店创建失败，请检查营业时间和公司状态') }
}
function openRoom(storeId: string) { selectedStoreId.value=storeId; showRoomForm.value=true }
async function createRoom() {
  try { await roomsApi.create({ store_id:Number(selectedStoreId.value),name:roomForm.name,capacity:roomForm.capacity,facilities:roomForm.facilities.split(',').map(item=>item.trim()).filter(Boolean),status:roomForm.status }); showToast('教室已创建'); showRoomForm.value=false; Object.assign(roomForm,{name:'',capacity:1,facilities:'',status:'active'}); await load() }
  catch { showToast('教室创建失败，请检查容量、设施和门店状态') }
}
onMounted(load)
</script>

<template><section class="page"><router-link to="/admin/companies">← 返回公司列表</router-link><LoadingSpinner :show="loading"/><p v-if="error" class="error">{{ error }}</p><template v-if="company"><header class="page-head"><div><h1>{{ company.name }}</h1><p>{{ company.contact_name }} {{ company.contact_mobile }} · 合同 {{ company.contract_starts_on }} 至 {{ company.contract_ends_on }}</p></div><van-button v-if="company.status==='active' && auth.user?.role!=='store_manager'" type="primary" @click="showStoreForm=true">新建门店</van-button></header><p v-if="company.status==='disabled'" class="hint">公司已停用，不能创建新的门店或教室。</p><EmptyState v-if="!stores.length" title="暂无门店"/><div class="data-grid"><article v-for="store in stores" :key="store.id" class="card"><h2>{{ store.name }}</h2><p>{{ store.address }}</p><p>状态：{{ store.status==='active'?'启用':'停用' }}</p><van-button v-if="store.status==='active' && company.status==='active'" size="small" @click="openRoom(store.id)">新建教室</van-button><h3>教室</h3><ul><li v-for="room in roomsByStore(store.id)" :key="room.id">{{ room.name }} · 容量 {{ room.capacity }} · {{ room.status==='active'?'启用':'停用' }}</li></ul><p v-if="!roomsByStore(store.id).length">暂无教室</p></article></div></template>
  <van-dialog v-model:show="showStoreForm" title="新建门店" :show-confirm-button="false"><form class="edit-form" @submit.prevent="createStore"><input v-model="storeForm.name" required placeholder="门店名"><input v-model="storeForm.address" required placeholder="地址"><input v-model="storeForm.contact_mobile" placeholder="联系电话"><WeeklyBusinessHoursEditor v-model="storeForm.weekly_business_hours"/><button>创建门店</button><button type="button" class="secondary" @click="showStoreForm=false">取消</button></form></van-dialog>
  <van-dialog v-model:show="showRoomForm" title="新建教室" :show-confirm-button="false"><form class="edit-form" @submit.prevent="createRoom"><input v-model="roomForm.name" required placeholder="教室名"><input v-model.number="roomForm.capacity" type="number" min="1" required placeholder="容量"><input v-model="roomForm.facilities" placeholder="设施，逗号分隔"><button>创建教室</button><button type="button" class="secondary" @click="showRoomForm=false">取消</button></form></van-dialog>
</section></template>
