<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { PhArrowLeft } from '@phosphor-icons/vue'
import {
  accountApi, courseApi, peopleApi, recordApi,
  type Account, type Course, type Member, type TrainingPlan, type TrainingRecord,
} from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import TrainingRecordCards from '../components/TrainingRecordCards.vue'
import MemberCoachAssignment from '../components/MemberCoachAssignment.vue'
import { openEntityDrawer, refreshToken, setPageIdentity } from '../adminUi'
import { courseStatus, formatDateTime } from '../utils/format'
import { useLiveRefresh } from '../utils/liveRefresh'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const error = ref('')
const member = ref<Member | null>(null)
const account = ref<Account | null>(null)
const courses = ref<Course[]>([])
const records = ref<TrainingRecord[]>([])
const plan = ref<TrainingPlan | null>(null)

async function load(silent = false) {
  if (!silent) { loading.value = true; error.value = '' }
  try {
    const id = String(route.params.memberId)
    const [memberResponse, courseResponse, recordResponse, planResponse, accounts] = await Promise.all([
      peopleApi.member(id), courseApi.all(), recordApi.all(), peopleApi.plan(id).catch(() => null), accountApi.all(),
    ])
    member.value = memberResponse.data
    account.value = accounts.find((item) => item.id === member.value?.account_id) ?? null
    courses.value = courseResponse.filter((course) => course.member_ids.includes(id))
    const courseIds = new Set(courses.value.map((course) => course.id))
    records.value = recordResponse.filter((record) => courseIds.has(record.course_id))
    plan.value = planResponse?.data ?? null
    setPageIdentity(member.value.name, '查看会员数据对象、课程与训练记录')
  } catch {
    if (!silent) error.value = '会员资料读取失败。'
  } finally {
    if (!silent) loading.value = false
  }
}

function openCourse(courseId: string) { router.push(`/courses/${courseId}`) }
function refreshRelationships() { refreshToken.value += 1 }

onMounted(load)
watch([() => route.params.memberId, refreshToken], () => { void load() })
useLiveRefresh(() => load(true))
</script>

<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <div v-if="member" class="content">
      <button class="back-link" @click="router.push('/members')"><PhArrowLeft :size="16" />返回会员列表</button>

      <section class="member-profile-hero">
        <div class="profile-avatar">
          <img v-if="member.avatar" :src="member.avatar" alt="" />
          <template v-else>{{ member.name.slice(0, 1) }}</template>
        </div>
        <div class="profile-heading">
          <div><span class="status-dot" :class="member.status">{{ member.status === 'active' ? '正常' : '已停用' }}</span><span class="profile-id">会员 #{{ member.id }}</span></div>
          <h2>{{ member.name }}</h2>
          <p>{{ account?.mobile || '未绑定登录账号' }}</p>
        </div>
        <button class="secondary-button" @click="openEntityDrawer('members', 'edit', member)">编辑资料</button>
      </section>

      <div class="member-detail-grid">
        <section class="panel detail-panel">
          <div class="panel-title"><div><p class="eyebrow">MEMBER OBJECT</p><h2>会员数据</h2></div></div>
          <dl class="profile-fields">
            <div><dt>会员 ID</dt><dd>{{ member.id }}</dd></div>
            <div><dt>绑定账户 ID</dt><dd>{{ member.account_id || '未绑定' }}</dd></div>
            <div><dt>当前教练 ID</dt><dd>{{ member.current_coach_id || '尚未分配' }}</dd></div>
            <div><dt>姓名</dt><dd>{{ member.name }}</dd></div>
            <div><dt>登录手机号</dt><dd>{{ account?.mobile || '未绑定' }}</dd></div>
            <div><dt>联系方式</dt><dd>{{ member.contact || account?.mobile || '未填写' }}</dd></div>
            <div><dt>状态</dt><dd>{{ member.status === 'active' ? '正常' : '停用' }}</dd></div>
            <div><dt>训练目标</dt><dd>{{ member.training_goal || '未填写' }}</dd></div>
            <div><dt>身体状况</dt><dd>{{ member.current_condition || '未填写' }}</dd></div>
            <div><dt>注意事项</dt><dd>{{ member.precautions || '未填写' }}</dd></div>
            <div><dt>训练计划</dt><dd>{{ plan?.content || '尚未建立' }}</dd></div>
            <template v-if="plan">
              <div><dt>计划 ID</dt><dd>{{ plan.id }}</dd></div>
              <div><dt>计划更新时间</dt><dd>{{ formatDateTime(plan.updated_at) }}</dd></div>
            </template>
          </dl>
        </section>

        <section class="panel member-course-panel">
          <div class="panel-title"><div><p class="eyebrow">COURSE HISTORY</p><h2>课程记录</h2></div><span class="record-count">{{ courses.length }} 节</span></div>
          <div v-if="courses.length" class="member-course-list">
            <article v-for="course in courses" :key="course.id" class="linked-course" tabindex="0" @click="openCourse(course.id)" @keydown.enter="openCourse(course.id)">
              <span class="timeline-dot" :class="courseStatus(course.display_status)[1]"></span>
              <div><strong>{{ course.coach_name }}</strong><span>{{ formatDateTime(course.starts_at) }} · {{ course.venue_name }}</span></div>
              <i class="status-badge" :class="courseStatus(course.display_status)[1]">{{ courseStatus(course.display_status)[0] }}</i>
            </article>
          </div>
          <p v-else class="empty">该会员暂无课程记录</p>
        </section>
      </div>

      <div class="relationship-grid">
        <MemberCoachAssignment
          :member-id="member.id"
          :member-account-id="member.account_id"
          :current-coach-id="member.current_coach_id"
          @changed="refreshRelationships"
        />
      </div>

      <TrainingRecordCards :records="records" description="训练记录跟随会员汇总展示，点击卡片进入独立记录详情。" empty-text="该会员尚无训练记录" />
    </div>
  </PageState>
</template>

<style scoped>
.relationship-grid{display:grid;margin-top:18px;grid-template-columns:1fr;gap:18px}.profile-actions{display:flex;align-items:center;gap:9px}
</style>
