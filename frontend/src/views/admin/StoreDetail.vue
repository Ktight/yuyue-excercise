<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { storesApi, type Store } from '@/api/modules/companies'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
const route = useRoute(), store = ref<Store>(), loading = ref(true), error = ref('')
const dayLabels = { mon:'周一', tue:'周二', wed:'周三', thu:'周四', fri:'周五', sat:'周六', sun:'周日' }
function weeklyHours(item: Store) { return Object.entries(item.weekly_business_hours).map(([day, intervals]) => `${dayLabels[day as keyof typeof dayLabels]} ${intervals.length ? intervals.map(v => `${v.start}-${v.end}`).join('、') : '休息'}`).join('；') }
onMounted(async () => { try { store.value = await storesApi.getDetail(String(route.params.id)) } catch { error.value = '门店不存在或无权访问' } finally { loading.value = false } })
</script>
<template><section class="page"><router-link to="/admin/companies">← 返回组织管理</router-link><LoadingSpinner :show="loading"/><p v-if="error" class="error">{{ error }}</p><template v-if="store"><header class="page-head"><div><h1>{{ store.name }}</h1><p>{{ store.address }}</p><p>{{ weeklyHours(store) }}</p></div><span class="status" :class="store.status">{{ store.status === 'active' ? '启用' : '停用' }}</span></header><h2>教室</h2><div class="data-grid"><article v-for="room in store.rooms" :key="room.id" class="card"><h3>{{ room.name }}</h3><p>容量 {{ room.capacity }} 人</p><p>{{ room.facilities.join('、') || '无设施' }}</p></article></div></template></section></template>
