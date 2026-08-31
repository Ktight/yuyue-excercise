<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { showConfirmDialog, showToast } from 'vant'
import { companiesApi, emptyWeeklyBusinessHours, roomsApi, storesApi, type Company, type LifecycleStatus, type Room, type Store } from '@/api/modules/companies'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import WeeklyBusinessHoursEditor from '@/components/domain/WeeklyBusinessHoursEditor.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const loading = ref(true), error = ref(''), tab = ref(0)
const companies = ref<Company[]>([]), stores = ref<Store[]>([]), rooms = ref<Room[]>([])
const editingCompany = ref<string>(), editingStore = ref<string>(), editingRoom = ref<string>()
const company = reactive({ name: '', contact_name: '', contact_mobile: '', contract_starts_on: '', contract_ends_on: '', status: 'disabled' as LifecycleStatus })
const store = reactive({ company_id: '', name: '', address: '', contact_mobile: '', weekly_business_hours: emptyWeeklyBusinessHours(), status: 'active' as LifecycleStatus })
const room = reactive({ store_id: '', name: '', capacity: 1, facilities: '', status: 'active' as LifecycleStatus })

async function load() {
  loading.value = true; error.value = ''
  try { [companies.value, stores.value, rooms.value] = await Promise.all([companiesApi.getList(), storesApi.getList(), roomsApi.getList()]) }
  catch { error.value = '组织数据加载失败' }
  finally { loading.value = false }
}
async function saveCompany() { const { status, ...createPayload } = company; editingCompany.value ? await companiesApi.update(editingCompany.value, company) : await companiesApi.create(createPayload); showToast(editingCompany.value ? '公司已保存' : '公司已创建为停用状态'); editingCompany.value=undefined; Object.assign(company, { name: '', contact_name: '', contact_mobile: '', contract_starts_on: '', contract_ends_on: '', status: 'disabled' }); await load() }
async function saveStore() { const payload={ ...store, company_id: store.company_id ? Number(store.company_id) : undefined }; if(editingStore.value){const {company_id,...changes}=payload;await storesApi.update(editingStore.value,changes)}else await storesApi.create(payload as unknown as Parameters<typeof storesApi.create>[0]); showToast('门店已保存'); editingStore.value=undefined; Object.assign(store, { company_id: '', name: '', address: '', contact_mobile: '', weekly_business_hours: emptyWeeklyBusinessHours(), status: 'active' }); await load() }
async function saveRoom() { const payload={ ...room, store_id: Number(room.store_id), facilities: room.facilities.split(',').map(v => v.trim()).filter(Boolean) }; if(editingRoom.value){const {store_id,...changes}=payload;await roomsApi.update(editingRoom.value,changes)}else await roomsApi.create(payload); showToast('教室已保存'); editingRoom.value=undefined; Object.assign(room, { store_id: '', name: '', capacity: 1, facilities: '', status: 'active' }); await load() }
function editCompany(item:Company){editingCompany.value=item.id;Object.assign(company,{name:item.name,contact_name:item.contact_name,contact_mobile:item.contact_mobile,contract_starts_on:item.contract_starts_on,contract_ends_on:item.contract_ends_on,status:item.status})}
function editStore(item:Store){editingStore.value=item.id;Object.assign(store,{company_id:item.company_id,name:item.name,address:item.address,contact_mobile:item.contact_mobile,weekly_business_hours:structuredClone(item.weekly_business_hours),status:item.status})}
function editRoom(item:Room){editingRoom.value=item.id;Object.assign(room,{store_id:item.store_id,name:item.name,capacity:item.capacity,facilities:item.facilities.join(','),status:item.status})}
async function remove(kind: 'company'|'store'|'room', id: string) { await showConfirmDialog({ title: '确认删除', message: '若已有业务历史将无法删除，请改为停用。' }); try { await ({ company: companiesApi, store: storesApi, room: roomsApi }[kind].delete(id)); await load() } catch { showToast('无法删除：存在历史数据或未完成场次') } }
onMounted(load)
</script>

<template>
  <section class="page"><header class="page-head"><div><h1>组织与场馆</h1><p>公司、门店、教室按租户与门店范围隔离</p></div><van-button @click="load">刷新</van-button></header>
    <van-tabs v-model:active="tab">
      <van-tab title="公司">
        <form v-if="auth.user?.role === 'super_admin'" class="inline-form" @submit.prevent="saveCompany"><input v-model="company.name" required placeholder="公司名"><input v-model="company.contact_name" required placeholder="联系人"><input v-model="company.contact_mobile" required placeholder="联系电话"><input v-model="company.contract_starts_on" type="date" required><input v-model="company.contract_ends_on" type="date" required><select v-if="editingCompany" v-model="company.status"><option value="active">启用</option><option value="disabled">停用</option></select><small v-else>新公司固定以停用状态创建，创建后满足合同与管理员条件才能启用。</small><button>{{ editingCompany?'保存公司':'新增公司' }}</button></form>
        <LoadingSpinner :show="loading"/><p v-if="error" class="error">{{ error }}</p><EmptyState v-else-if="!loading && !companies.length" title="暂无公司"/>
        <div class="data-grid"><article v-for="item in companies" :key="item.id" class="card"><span class="status" :class="item.status">{{ item.status === 'active' ? '启用' : '停用' }}</span><h3>{{ item.name }}</h3><p>{{ item.contact_name }} {{ item.contact_mobile }}</p><p>{{ item.contract_starts_on }} 至 {{ item.contract_ends_on }}</p><p>注册标识：<code>{{ item.registration_slug }}</code></p><p v-if="item.first_activated_at">首次启用：{{ item.first_activated_at }}</p><router-link :to="`/admin/companies/${item.id}/stores`">查看门店与教室</router-link> <button v-if="auth.user?.role==='super_admin'" @click="editCompany(item)">编辑</button><button v-if="auth.user?.role==='super_admin' && item.status==='disabled' && !item.first_activated_at" class="danger" @click="remove('company', item.id)">删除</button></article></div>
      </van-tab>
      <van-tab title="门店">
        <form v-if="auth.user?.role!=='store_manager'" class="inline-form" @submit.prevent="saveStore"><select v-if="auth.user?.role === 'super_admin'" v-model="store.company_id" required><option value="">选择公司</option><option v-for="c in companies" :key="c.id" :value="c.id">{{ c.name }}</option></select><input v-model="store.name" required placeholder="门店名"><input v-model="store.address" required placeholder="地址"><input v-model="store.contact_mobile" placeholder="联系电话"><WeeklyBusinessHoursEditor v-model="store.weekly_business_hours"/><select v-model="store.status"><option value="active">启用</option><option value="disabled">停用</option></select><button>{{ editingStore?'保存门店':'新增门店' }}</button></form>
        <div class="data-grid"><article v-for="item in stores" :key="item.id" class="card"><span class="status" :class="item.status">{{ item.status === 'active' ? '启用' : '停用' }}</span><h3>{{ item.name }}</h3><p>{{ item.address }}</p><router-link :to="`/admin/stores/${item.id}`">查看教室</router-link> <button v-if="auth.user?.role!=='store_manager'" @click="editStore(item)">编辑</button><button v-if="auth.user?.role!=='store_manager' && item.status==='disabled'" class="danger" @click="remove('store', item.id)">删除</button></article></div>
      </van-tab>
      <van-tab title="教室">
        <form class="inline-form" @submit.prevent="saveRoom"><select v-model="room.store_id" required :disabled="!!editingRoom"><option value="">选择门店</option><option v-for="s in stores" :key="s.id" :value="s.id">{{ s.name }}</option></select><input v-model="room.name" required placeholder="教室名"><input v-model.number="room.capacity" type="number" min="1" required><input v-model="room.facilities" placeholder="设施，逗号分隔"><select v-model="room.status"><option value="active">启用</option><option value="disabled">停用</option></select><button>{{ editingRoom?'保存教室':'新增教室' }}</button></form>
        <div class="data-grid"><article v-for="item in rooms" :key="item.id" class="card"><span class="status" :class="item.status">{{ item.status === 'active' ? '启用' : '停用' }}</span><h3>{{ item.name }}</h3><p>容量 {{ item.capacity }} 人 · {{ item.facilities.join('、') || '无设施' }}</p><button @click="editRoom(item)">编辑</button><button v-if="item.status==='disabled'" class="danger" @click="remove('room', item.id)">删除</button></article></div>
      </van-tab>
    </van-tabs>
  </section>
</template>
