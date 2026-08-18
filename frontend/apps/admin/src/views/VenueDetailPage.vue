<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { PhArrowLeft, PhMapPin } from '@phosphor-icons/vue'
import { courseApi, venueApi, type Course, type Venue } from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import { openEntityDrawer, refreshToken, setPageIdentity } from '../adminUi'
import { courseStatus, formatDateTime } from '../utils/format'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const error = ref('')
const venue = ref<Venue | null>(null)
const courses = ref<Course[]>([])

async function load() {
  loading.value = true
  error.value = ''
  try {
    const id = String(route.params.venueId)
    const [venueResponse, courseResponse] = await Promise.all([venueApi.get(id), courseApi.all()])
    venue.value = venueResponse.data
    courses.value = courseResponse.filter((course) => course.venue_id === id)
    setPageIdentity(venue.value.name, '查看场馆数据对象与课程使用记录')
  } catch {
    error.value = '场馆资料读取失败。'
  } finally {
    loading.value = false
  }
}

function openCourse(courseId: string) { router.push(`/courses/${courseId}`) }

onMounted(load)
watch([() => route.params.venueId, refreshToken], load)
</script>

<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <div v-if="venue" class="content">
      <button class="back-link" @click="router.push('/venues')"><PhArrowLeft :size="16" />返回场馆列表</button>

      <section class="entity-hero venue-hero">
        <span class="entity-icon"><img v-if="venue.image" :src="venue.image" :alt="venue.name" /><PhMapPin v-else :size="25" weight="fill" /></span>
        <div>
          <span class="status-dot" :class="venue.status">{{ venue.status === 'active' ? '可使用' : '已停用' }}</span>
          <h2>{{ venue.name }}</h2>
          <p>{{ venue.address }}</p>
        </div>
        <button class="secondary-button" @click="openEntityDrawer('venues', 'edit', venue)">编辑场馆</button>
      </section>

      <div class="entity-detail-grid">
        <section class="panel detail-panel">
          <div class="panel-title"><div><p class="eyebrow">VENUE OBJECT</p><h2>场馆数据</h2></div></div>
          <dl class="profile-fields">
            <div><dt>场馆 ID</dt><dd>{{ venue.id }}</dd></div>
            <div><dt>名称</dt><dd>{{ venue.name }}</dd></div>
            <div><dt>详细地址</dt><dd>{{ venue.address }}</dd></div>
            <div><dt>位置说明</dt><dd>{{ venue.location_info || '未填写' }}</dd></div>
            <div><dt>联系电话</dt><dd>{{ venue.contact || '未填写' }}</dd></div>
            <div><dt>状态</dt><dd>{{ venue.status === 'active' ? '正常开放' : '停用' }}</dd></div>
          </dl>
        </section>

        <section class="panel member-course-panel">
          <div class="panel-title"><div><p class="eyebrow">USAGE</p><h2>使用记录</h2></div><span class="record-count">{{ courses.length }} 节</span></div>
          <div v-if="courses.length" class="member-course-list">
            <article v-for="course in courses" :key="course.id" class="linked-course" tabindex="0" @click="openCourse(course.id)" @keydown.enter="openCourse(course.id)">
              <span class="timeline-dot" :class="courseStatus(course.display_status)[1]"></span>
              <div><strong>{{ course.member_names.join('、') }} · {{ course.coach_name }}</strong><span>{{ formatDateTime(course.starts_at) }}</span></div>
              <i class="status-badge" :class="courseStatus(course.display_status)[1]">{{ courseStatus(course.display_status)[0] }}</i>
            </article>
          </div>
          <p v-else class="empty">该场馆暂无课程记录</p>
        </section>
      </div>
    </div>
  </PageState>
</template>
