<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { PhArrowLeft } from '@phosphor-icons/vue'
import { accountApi, courseApi, peopleApi, recordApi, type Account, type Coach, type Course, type TrainingRecord } from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import TrainingRecordCards from '../components/TrainingRecordCards.vue'
import { openEntityDrawer, refreshToken, setPageIdentity } from '../adminUi'
import { courseStatus, formatDateTime } from '../utils/format'
import { useLiveRefresh } from '../utils/liveRefresh'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const error = ref('')
const coach = ref<Coach | null>(null)
const account = ref<Account | null>(null)
const courses = ref<Course[]>([])
const records = ref<TrainingRecord[]>([])

async function load(silent = false) {
  if (!silent) { loading.value = true; error.value = '' }
  try {
    const id = String(route.params.coachId)
    const [coachResponse, courseResponse, recordResponse, accounts] = await Promise.all([
      peopleApi.coach(id), courseApi.all(), recordApi.all(), accountApi.all(),
    ])
    coach.value = coachResponse.data
    account.value = accounts.find((item) => item.id === coach.value?.account_id) ?? null
    courses.value = courseResponse.filter((course) => course.coach_id === id)
    records.value = recordResponse.filter((record) => record.coach_id === id)
    setPageIdentity(coach.value.name, '查看教练数据对象、课程与训练记录')
  } catch {
    if (!silent) error.value = '教练资料读取失败。'
  } finally {
    if (!silent) loading.value = false
  }
}

function openCourse(courseId: string) { router.push(`/courses/${courseId}`) }

onMounted(load)
watch([() => route.params.coachId, refreshToken], () => { void load() })
useLiveRefresh(() => load(true))
</script>

<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <div v-if="coach" class="content">
      <button class="back-link" @click="router.push('/coaches')"><PhArrowLeft :size="16" />返回教练列表</button>

      <section class="member-profile-hero">
        <div class="profile-avatar coach-avatar">
          <img v-if="coach.avatar" :src="coach.avatar" alt="" />
          <template v-else>{{ coach.name.slice(0, 1) }}</template>
        </div>
        <div class="profile-heading">
          <div><span class="status-dot" :class="coach.status">{{ coach.status === 'active' ? '正常执教' : '已停用' }}</span><span class="profile-id">教练 #{{ coach.id }}</span></div>
          <h2>{{ coach.name }}</h2>
          <p>{{ account?.mobile || '未绑定登录账号' }}</p>
        </div>
        <button class="secondary-button" @click="openEntityDrawer('coaches', 'edit', coach)">编辑资料</button>
      </section>

      <div class="member-detail-grid">
        <section class="panel detail-panel">
          <div class="panel-title"><div><p class="eyebrow">COACH OBJECT</p><h2>教练数据</h2></div></div>
          <dl class="profile-fields">
            <div><dt>教练 ID</dt><dd>{{ coach.id }}</dd></div>
            <div><dt>姓名</dt><dd>{{ coach.name }}</dd></div>
            <div><dt>登录手机号</dt><dd>{{ account?.mobile || '未绑定' }}</dd></div>
            <div><dt>联系方式</dt><dd>{{ coach.contact || account?.mobile || '未填写' }}</dd></div>
            <div><dt>个人简介</dt><dd>{{ coach.bio || '未填写' }}</dd></div>
            <div><dt>状态</dt><dd>{{ coach.status === 'active' ? '正常' : '停用' }}</dd></div>
          </dl>
        </section>

        <section class="panel member-course-panel">
          <div class="panel-title"><div><p class="eyebrow">SCHEDULE</p><h2>课程安排</h2></div><span class="record-count">{{ courses.length }} 节</span></div>
          <div v-if="courses.length" class="member-course-list">
            <article v-for="course in courses" :key="course.id" class="linked-course" tabindex="0" @click="openCourse(course.id)" @keydown.enter="openCourse(course.id)">
              <span class="timeline-dot" :class="courseStatus(course.display_status)[1]"></span>
              <div><strong>{{ course.member_names.join('、') }}</strong><span>{{ formatDateTime(course.starts_at) }} · {{ course.venue_name }}</span></div>
              <i class="status-badge" :class="courseStatus(course.display_status)[1]">{{ courseStatus(course.display_status)[0] }}</i>
            </article>
          </div>
          <p v-else class="empty">该教练暂无课程安排</p>
        </section>
      </div>

      <TrainingRecordCards :records="records" eyebrow="COURSE RECORDS" title="课程训练记录" description="按该教练实际授课课程汇总，点击卡片进入独立训练记录详情。" empty-text="该教练尚无训练记录" />
    </div>
  </PageState>
</template>
