<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { PhCaretRight, PhMagnifyingGlass, PhX } from '@phosphor-icons/vue'
import { courseApi, type Course } from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import { refreshToken } from '../adminUi'
import { courseStatus, formatDateTime } from '../utils/format'
const router = useRouter(), loading = ref(true), error = ref(''), query = ref(''), courses = ref<Course[]>([])
const filtered = computed(() => { const needle = query.value.trim().toLowerCase(); return needle ? courses.value.filter(item => [item.id,item.title,...item.member_names,item.coach_name,item.venue_name].some(v => String(v).toLowerCase().includes(needle))) : courses.value })
async function load(){ loading.value=true; error.value=''; try{ courses.value=await courseApi.all() }catch{ error.value='课程读取失败，请稍后重试。' }finally{ loading.value=false } }
onMounted(load); watch(refreshToken,load)
</script>
<template><PageState :loading="loading" :error="error" @retry="load"><div class="content"><section class="list-controls"><label class="search-box"><PhMagnifyingGlass :size="18" /><input v-model="query" placeholder="搜索课程名称、ID、会员、教练或场馆" /><button v-if="query" aria-label="清除搜索" @click="query='' "><PhX :size="15" /></button></label></section><section class="panel table-panel"><div class="table-head"><span>课程与时间</span><span>会员</span><span>教练</span><span>场馆</span><span>状态</span><span></span></div><article v-for="item in filtered" :key="item.id" class="table-row"><span class="time-cell"><strong>{{ item.title }}</strong><small>{{ formatDateTime(item.starts_at) }} 至 {{ formatDateTime(item.ends_at) }}</small></span><span>{{ item.member_names.join('、') }}</span><span>{{ item.coach_name || `#${item.coach_id}` }}</span><span>{{ item.venue_name || `#${item.venue_id}` }}</span><span><i class="status-badge" :class="courseStatus(item.display_status)[1]">{{ courseStatus(item.display_status)[0] }}</i></span><button aria-label="查看课程" @click="router.push(`/courses/${item.id}`)"><PhCaretRight :size="16" /></button></article><p v-if="!filtered.length" class="empty">没有找到匹配的课程</p></section></div></PageState></template>
