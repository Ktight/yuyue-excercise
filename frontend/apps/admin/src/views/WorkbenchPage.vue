<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { PhCalendarBlank, PhCaretRight, PhChartLineUp, PhMapPin, PhSparkle, PhUserCircle, PhUsersThree } from '@phosphor-icons/vue'
import { courseApi, peopleApi, venueApi, type Coach, type Course, type Member, type Venue } from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import { refreshToken } from '../adminUi'
import { courseStatus, formatDateTime, formatWeekday } from '../utils/format'

const router = useRouter()
const loading = ref(true), error = ref('')
const courses = ref<Course[]>([]), members = ref<Member[]>([]), coaches = ref<Coach[]>([]), venues = ref<Venue[]>([])
const activeMembers = computed(() => members.value.filter(item => item.status === 'active').length)
const upcoming = computed(() => courses.value.filter(item => item.display_status === 'scheduled').length)

async function load() {
  loading.value = true; error.value = ''
  try {
    const [courseResult, memberResult, coachResult, venueResult] = await Promise.all([courseApi.all(), peopleApi.allMembers(), peopleApi.allCoaches(), venueApi.all()])
    courses.value = courseResult; members.value = memberResult; coaches.value = coachResult; venues.value = venueResult
  } catch { error.value = '数据读取失败，请稍后重试。' } finally { loading.value = false }
}
onMounted(load); watch(refreshToken, load)
</script>

<template><PageState :loading="loading" :error="error" @retry="load"><div class="content">
  <section class="welcome-card"><div><span class="soft-badge"><PhSparkle :size="14" weight="fill" /> 今日概览</span><h2>早上好，欢迎回到工作台。</h2><p>这里汇总了工作室当前的人员、空间与课程状态。</p></div><div class="mini-calendar" aria-hidden="true"><div class="calendar-head"><span>{{ new Date().getMonth() + 1 }}月</span><strong>{{ new Date().getDate() }}</strong></div><div class="calendar-lines"><i></i><i></i><i></i></div></div></section>
  <section class="metric-grid" aria-label="运营数据概览">
    <article><span class="metric-icon violet"><PhUsersThree :size="20" /></span><div><p>活跃会员</p><strong>{{ activeMembers }}</strong><small>共 {{ members.length }} 位会员</small></div></article>
    <article><span class="metric-icon orange"><PhUserCircle :size="20" /></span><div><p>教练团队</p><strong>{{ coaches.length }}</strong><small>在册教练总数</small></div></article>
    <article><span class="metric-icon green"><PhMapPin :size="20" /></span><div><p>可用场馆</p><strong>{{ venues.filter(v => v.status === 'active').length }}</strong><small>共 {{ venues.length }} 个场馆</small></div></article>
    <article><span class="metric-icon blue"><PhCalendarBlank :size="20" /></span><div><p>待上课程</p><strong>{{ upcoming }}</strong><small>近期共 {{ courses.length }} 节</small></div></article>
  </section>
  <div class="dashboard-grid"><section class="panel schedule-panel"><div class="panel-title"><div><p class="eyebrow">SCHEDULE</p><h2>近期课程</h2></div><button @click="router.push('/courses')">查看全部<PhCaretRight :size="14" /></button></div><div v-if="courses.length" class="schedule-list"><article v-for="item in courses.slice(0, 6)" :key="item.id" @click="router.push(`/courses/${item.id}`)"><div class="date-box"><strong>{{ new Date(item.starts_at).getDate() }}</strong><span>{{ new Intl.DateTimeFormat('zh-CN', { month: 'short' }).format(new Date(item.starts_at)) }}</span></div><div class="course-main"><strong>{{ item.title }}</strong><span>{{ formatWeekday(item.starts_at) }} · {{ formatDateTime(item.starts_at).split('日')[1] }}</span></div><div class="course-people"><span>{{ item.member_names.join('、') }}</span><small>{{ item.coach_name }}</small></div><span class="status-badge" :class="courseStatus(item.display_status)[1]">{{ courseStatus(item.display_status)[0] }}</span></article></div><p v-else class="empty">暂无课程安排</p></section>
    <aside class="insight-panel"><span class="insight-icon"><PhChartLineUp :size="22" /></span><p class="eyebrow">运营提示</p><h2>保持资料完整，能让排课更高效。</h2><p>当前有 {{ members.filter(m => !m.training_goal).length }} 位会员尚未填写训练目标。</p><button @click="router.push('/members')">查看会员资料<PhCaretRight :size="14" /></button></aside>
  </div>
</div></PageState></template>
