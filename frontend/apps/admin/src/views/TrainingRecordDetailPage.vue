<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { PhArrowLeft, PhNotePencil } from '@phosphor-icons/vue'
import { courseApi, recordApi, type Course, type TrainingRecord } from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import TrainingRecordPanel from '../components/TrainingRecordPanel.vue'
import { refreshToken, setPageIdentity } from '../adminUi'
import { courseStatus, formatDateTime } from '../utils/format'
import { useLiveRefresh } from '../utils/liveRefresh'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const error = ref('')
const record = ref<TrainingRecord | null>(null)
const course = ref<Course | null>(null)

async function load(silent = false) {
  if (!silent) { loading.value = true; error.value = '' }
  try {
    const recordResponse = await recordApi.get(String(route.params.recordId))
    record.value = recordResponse.data
    course.value = (await courseApi.get(record.value.course_id)).data
    setPageIdentity(`训练记录 #${record.value.id}`, `${record.value.member_name} · ${formatDateTime(record.value.starts_at)}`)
  } catch {
    if (!silent) error.value = '训练记录读取失败。'
  } finally {
    if (!silent) loading.value = false
  }
}

function returnToCourse() {
  if (record.value) router.push(`/courses/${record.value.course_id}`)
}

onMounted(load)
watch([() => route.params.recordId, refreshToken], () => { void load() })
useLiveRefresh(() => load(true))
</script>

<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <div v-if="record && course" class="content">
      <button class="back-link" @click="returnToCourse">
        <PhArrowLeft :size="16" />返回课程详情
      </button>

      <section class="entity-hero training-record-hero">
        <span class="entity-icon"><PhNotePencil :size="25" /></span>
        <div>
          <span class="profile-id">训练记录 #{{ record.id }}</span>
          <h2>{{ record.member_name }}</h2>
          <p>{{ record.coach_name }} · {{ record.venue_name }} · {{ formatDateTime(record.starts_at) }}</p>
        </div>
        <button class="secondary-button" @click="returnToCourse">查看所属课程</button>
      </section>

      <section class="panel detail-panel training-record-object-panel">
        <div class="panel-title"><div><p class="eyebrow">TRAINING RECORD OBJECT</p><h2>记录数据</h2></div></div>
        <dl class="profile-fields record-object-fields">
          <div><dt>记录 ID</dt><dd>{{ record.id }}</dd></div>
          <div><dt>所属课程 ID</dt><dd>{{ record.course_id }}</dd></div>
          <div><dt>会员</dt><dd>{{ record.member_name }} · #{{ record.member_id }}</dd></div>
          <div><dt>教练</dt><dd>{{ record.coach_name }} · #{{ record.coach_id }}</dd></div>
          <div><dt>场馆</dt><dd>{{ record.venue_name }} · #{{ record.venue_id }}</dd></div>
          <div><dt>开始时间</dt><dd>{{ formatDateTime(record.starts_at) }}</dd></div>
          <div><dt>结束时间</dt><dd>{{ formatDateTime(record.ends_at) }}</dd></div>
          <div><dt>排课状态</dt><dd>{{ record.schedule_status === 'scheduled' ? '已排课' : '已取消' }}</dd></div>
          <div><dt>显示状态</dt><dd>{{ courseStatus(record.display_status)[0] }}</dd></div>
          <div><dt>创建时间</dt><dd>{{ formatDateTime(record.created_at) }}</dd></div>
          <div><dt>更新时间</dt><dd>{{ formatDateTime(record.updated_at) }}</dd></div>
          <div><dt>媒体数量</dt><dd>{{ record.media.length }}</dd></div>
        </dl>
      </section>

      <TrainingRecordPanel :course="course" :record="record" />
    </div>
  </PageState>
</template>
