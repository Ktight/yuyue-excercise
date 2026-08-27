<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { PhArrowLeft, PhCalendarBlank } from '@phosphor-icons/vue'
import { courseApi, recordApi, type Course, type CourseMedia, type TrainingRecord } from '@newyoga/api-client'
import MediaGallery from '../components/MediaGallery.vue'
import PageState from '../components/PageState.vue'
import TrainingRecordCards from '../components/TrainingRecordCards.vue'
import { refreshToken, setPageIdentity } from '../adminUi'
import { courseStatus, formatDateTime, formatWeekday } from '../utils/format'
import { useLiveRefresh } from '../utils/liveRefresh'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const error = ref('')
const course = ref<Course | null>(null)
const records = ref<TrainingRecord[]>([])
const media = ref<CourseMedia[]>([])
const mediaError = ref('')
const participantLabel = computed(() => course.value
  ? course.value.member_names.map((name, index) => `${name} · #${course.value?.member_ids[index]}`).join('、')
  : '—')

async function load(silent = false) {
  if (!silent) { loading.value = true; error.value = '' }
  try {
    const courseId = String(route.params.courseId)
    mediaError.value = ''
    const [courseResponse, recordResponse, mediaResponse] = await Promise.all([
      courseApi.get(courseId),
      recordApi.all(),
      courseApi.media(courseId).catch(() => null),
    ])
    course.value = courseResponse.data
    records.value = recordResponse.filter((record) => record.course_id === courseId)
    media.value = mediaResponse?.data ?? []
    if (!mediaResponse) mediaError.value = '课程图片与视频读取失败，请稍后重试。'
    setPageIdentity(`${course.value.title} #${course.value.id}`, '查看课程信息与各会员的训练记录索引')
  } catch {
    if (!silent) error.value = '课程资料读取失败。'
  } finally {
    if (!silent) loading.value = false
  }
}

onMounted(load)
watch([() => route.params.courseId, refreshToken], () => { void load() })
useLiveRefresh(() => load(true))
</script>

<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <div v-if="course" class="content">
      <button class="back-link" @click="router.push('/courses')">
        <PhArrowLeft :size="16" />返回课程列表
      </button>

      <section class="entity-hero course-hero">
        <span class="entity-icon"><PhCalendarBlank :size="25" /></span>
        <div>
          <span class="status-badge" :class="courseStatus(course.display_status)[1]">
            {{ courseStatus(course.display_status)[0] }}
          </span>
          <h2>{{ course.title }} #{{ course.id }}</h2>
          <p>{{ formatWeekday(course.starts_at) }} · {{ formatDateTime(course.starts_at) }} — {{ formatDateTime(course.ends_at) }}</p>
        </div>
        <button
          class="secondary-button"
          @click="router.push(`/courses/${course.id}/edit`)"
        >
          编辑课程
        </button>
      </section>

      <section class="panel course-media-panel">
        <div class="panel-title">
          <div>
            <p class="eyebrow">COURSE MEDIA</p>
            <h2>课程图片与视频</h2>
            <p>展示本课程已上传的封面、图片和视频。</p>
          </div>
          <span class="record-count">{{ media.length }} 个文件</span>
        </div>
        <div class="course-media-content">
          <p v-if="mediaError" class="form-error">{{ mediaError }}</p>
          <MediaGallery :items="media" empty-text="本课程尚未上传图片或视频" />
        </div>
      </section>

      <div class="entity-detail-grid">
        <section class="panel detail-panel">
          <div class="panel-title">
            <div><p class="eyebrow">COURSE OBJECT</p><h2>课程数据</h2></div>
          </div>
          <dl class="profile-fields">
            <div><dt>课程 ID</dt><dd>{{ course.id }}</dd></div>
            <div><dt>课程名称</dt><dd>{{ course.title }}</dd></div>
            <div><dt>课程介绍</dt><dd>{{ course.description || '—' }}</dd></div>
            <div><dt>练习提醒</dt><dd>{{ course.practice_reminder || '—' }}</dd></div>
            <div><dt>课程会员</dt><dd>{{ participantLabel }}</dd></div>
            <div><dt>授课教练</dt><dd>{{ course.coach_name }} · #{{ course.coach_id }}</dd></div>
            <div><dt>上课场馆</dt><dd>{{ course.venue_name }} · #{{ course.venue_id }}</dd></div>
            <div><dt>开始时间</dt><dd>{{ formatDateTime(course.starts_at) }}</dd></div>
            <div><dt>结束时间</dt><dd>{{ formatDateTime(course.ends_at) }}</dd></div>
            <div><dt>排课状态</dt><dd>{{ course.schedule_status === 'scheduled' ? '已排课' : '已取消' }}</dd></div>
            <div><dt>显示状态</dt><dd>{{ courseStatus(course.display_status)[0] }}</dd></div>
            <div><dt>取消时间</dt><dd>{{ course.cancelled_at ? formatDateTime(course.cancelled_at) : '—' }}</dd></div>
            <div><dt>取消操作人 ID</dt><dd>{{ course.cancelled_by_id || '—' }}</dd></div>
            <div><dt>取消原因</dt><dd>{{ course.cancellation_reason || '—' }}</dd></div>
            <div><dt>创建时间</dt><dd>{{ formatDateTime(course.created_at) }}</dd></div>
            <div><dt>更新时间</dt><dd>{{ formatDateTime(course.updated_at) }}</dd></div>
          </dl>
        </section>

        <section class="panel detail-summary">
          <p class="eyebrow">COURSE FLOW</p>
          <h2>课程流程</h2>
          <div class="flow-line"><i class="done"></i><span><strong>课程已创建</strong><small>人员与场馆已完成安排</small></span></div>
          <div class="flow-line"><i :class="{ done: course.display_status !== 'scheduled' }"></i><span><strong>课程开始</strong><small>{{ formatDateTime(course.starts_at) }}</small></span></div>
          <div class="flow-line"><i :class="{ done: course.display_status === 'finished' }"></i><span><strong>课程结束</strong><small>{{ formatDateTime(course.ends_at) }}</small></span></div>
          <p v-if="course.cancellation_reason" class="cancellation-note">取消原因：{{ course.cancellation_reason }}</p>
        </section>
      </div>

      <TrainingRecordCards
        :records="records"
        eyebrow="MEMBER TRAINING RECORDS"
        title="会员训练记录"
        description="这里仅展示本课程关联会员的训练记录索引，点击后进入独立详情页面。"
        empty-text="本课程暂时没有训练记录"
      />
    </div>
  </PageState>
</template>

<style scoped>
.course-media-panel {
  margin-top: 18px;
}

.course-media-content {
  padding: 0 22px 22px;
}
</style>
