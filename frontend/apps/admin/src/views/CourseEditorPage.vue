<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  PhArrowLeft, PhCalendarBlank, PhCheck, PhClock, PhImage,
  PhMapPin, PhSpinnerGap, PhTrash, PhUploadSimple, PhUser, PhUsersThree,
} from '@phosphor-icons/vue'
import {
  courseApi, peopleApi, venueApi,
  type Coach, type Course, type CourseMedia, type Member, type Venue,
} from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import { refreshToken, setPageIdentity } from '../adminUi'
import { formatDateTime, formatWeekday } from '../utils/format'

type PendingMedia = { file: File; url: string; kind: 'image' | 'video' }

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const saving = ref(false)
const error = ref('')
const notice = ref('')
const course = ref<Course | null>(null)
const coaches = ref<Coach[]>([])
const members = ref<Member[]>([])
const venues = ref<Venue[]>([])
const media = ref<CourseMedia[]>([])
const pending = ref<PendingMedia[]>([])
const activePreview = ref(0)
const form = reactive({ title: '', description: '', practice_reminder: '', coach_id: '', member_ids: [] as string[], venue_id: '', starts_at: '', ends_at: '' })
const initialForm = reactive({ title: '', description: '', practice_reminder: '', coach_id: '', member_ids: [] as string[], venue_id: '', starts_at: '', ends_at: '' })

function toLocalInput(value: string) {
  const date = new Date(value)
  const offset = date.getTimezoneOffset() * 60_000
  return new Date(date.getTime() - offset).toISOString().slice(0, 16)
}

function toIso(value: string) {
  return new Date(value).toISOString()
}

const eligibleMembers = computed(() => members.value.filter((item) =>
  item.status === 'active' && item.current_coach_id === form.coach_id,
))
const previewItems = computed(() => [
  ...media.value.map((item) => ({
    id: item.id, url: item.access_url, kind: item.media_type, name: item.original_filename, pending: false,
  })),
  ...pending.value.map((item, index) => ({
    id: `pending-${index}`, url: item.url, kind: item.kind, name: item.file.name, pending: true,
  })),
])
const selectedCoach = computed(() => coaches.value.find((item) => item.id === form.coach_id))
const selectedMembers = computed(() => members.value.filter((item) => form.member_ids.includes(item.id)))
const selectedVenue = computed(() => venues.value.find((item) => item.id === form.venue_id))
const duration = computed(() => {
  const start = new Date(form.starts_at).getTime()
  const end = new Date(form.ends_at).getTime()
  return Number.isFinite(start) && Number.isFinite(end) ? Math.max(0, Math.round((end - start) / 60_000)) : 0
})
const formValid = computed(() => Boolean(
  form.title.trim() && form.coach_id && form.member_ids.length && form.venue_id && form.starts_at && form.ends_at &&
  new Date(form.ends_at) > new Date(form.starts_at),
))
const scheduleChanged = computed(() => (
  form.coach_id !== initialForm.coach_id || form.member_ids.join(',') !== initialForm.member_ids.join(',') ||
  form.venue_id !== initialForm.venue_id || form.starts_at !== initialForm.starts_at ||
  form.ends_at !== initialForm.ends_at
))
const contentChanged = computed(() => (
  form.title !== initialForm.title || form.description !== initialForm.description ||
  form.practice_reminder !== initialForm.practice_reminder
))

function clearPending() {
  pending.value.forEach((item) => URL.revokeObjectURL(item.url))
  pending.value = []
}

async function load() {
  loading.value = true
  error.value = ''
  const id = String(route.params.courseId)
  try {
    const [courseResult, coachesResult, membersResult, venuesResult, mediaResult] = await Promise.allSettled([
      courseApi.get(id), peopleApi.allCoaches(), peopleApi.allMembers(), venueApi.all(), courseApi.media(id),
    ])
    if (courseResult.status !== 'fulfilled') throw new Error('course')
    course.value = courseResult.value.data
    coaches.value = coachesResult.status === 'fulfilled' ? coachesResult.value : []
    members.value = membersResult.status === 'fulfilled' ? membersResult.value : []
    venues.value = venuesResult.status === 'fulfilled' ? venuesResult.value : []
    media.value = mediaResult.status === 'fulfilled' ? mediaResult.value.data : []
    const loadedForm = {
      title: course.value.title,
      description: course.value.description,
      practice_reminder: course.value.practice_reminder,
      coach_id: course.value.coach_id,
      member_ids: [...(course.value.member_ids?.length ? course.value.member_ids : [course.value.member_id])],
      venue_id: course.value.venue_id,
      starts_at: toLocalInput(course.value.starts_at),
      ends_at: toLocalInput(course.value.ends_at),
    }
    Object.assign(form, loadedForm)
    Object.assign(initialForm, loadedForm)
    setPageIdentity(`编辑${course.value.title} #${course.value.id}`, '左侧修改课程数据与课程媒体，右侧实时预览移动端课程详情')
  } catch {
    error.value = '课程编辑数据读取失败。'
  } finally {
    loading.value = false
  }
}

function selectFiles(event: Event) {
  const input = event.target as HTMLInputElement
  const files = [...(input.files ?? [])]
  notice.value = ''
  for (const file of files) {
    if (!["image/jpeg", "image/png", "image/webp", "video/mp4", "video/quicktime"].includes(file.type)) {
      notice.value = `${file.name} 不是支持的图片或视频格式。`
      continue
    }
    pending.value.push({
      file,
      url: URL.createObjectURL(file),
      kind: file.type.startsWith('image/') ? 'image' : 'video',
    })
  }
  activePreview.value = Math.max(0, previewItems.value.length - files.length)
  input.value = ''
}

function removePending(index: number) {
  URL.revokeObjectURL(pending.value[index].url)
  pending.value.splice(index, 1)
  activePreview.value = 0
}

async function removeStored(item: CourseMedia) {
  if (!course.value || saving.value) return
  saving.value = true
  notice.value = ''
  try {
    await courseApi.deleteMedia(course.value.id, item.id)
    media.value = media.value.filter((value) => value.id !== item.id)
    activePreview.value = 0
    notice.value = '课程媒体已删除。'
  } catch {
    notice.value = '课程媒体删除失败，请检查媒体存储服务。'
  } finally {
    saving.value = false
  }
}

async function save() {
  if (!course.value || !formValid.value || saving.value) return
  saving.value = true
  notice.value = ''
  try {
    if (scheduleChanged.value || contentChanged.value) {
      const content = {
        title: form.title.trim(),
        description: form.description.trim(),
        practice_reminder: form.practice_reminder.trim(),
      }
      await courseApi.update(course.value.id, scheduleChanged.value ? {
        ...content,
        coach_id: form.coach_id,
        member_id: form.member_ids[0],
        member_ids: [...form.member_ids],
        venue_id: form.venue_id,
        starts_at: toIso(form.starts_at),
        ends_at: toIso(form.ends_at),
      } : content)
    }
    for (const item of pending.value) await courseApi.uploadMedia(course.value.id, item.file)
    clearPending()
    refreshToken.value += 1
    await load()
    notice.value = '课程资料与课程媒体已保存，右侧预览已更新。'
  } catch {
    notice.value = scheduleChanged.value
      ? '保存失败。已开始或已结束课程不能修改排课字段；媒体可在不改排课数据时单独上传。'
      : '课程媒体上传失败，请检查媒体存储服务。'
  } finally {
    saving.value = false
  }
}

watch(() => form.coach_id, (next, previous) => {
  if (previous && next !== previous) {
    const eligibleIds = new Set(eligibleMembers.value.map((item) => item.id))
    form.member_ids = form.member_ids.filter((id) => eligibleIds.has(id))
  }
})
onMounted(load)
onBeforeUnmount(clearPending)
</script>

<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <div v-if="course" class="course-editor-page">
      <div class="course-editor-toolbar">
        <button class="back-link" type="button" @click="router.push(`/courses/${course.id}`)">
          <PhArrowLeft :size="16" />返回课程详情
        </button>
        <div class="editor-actions">
          <span v-if="notice" class="editor-notice">{{ notice }}</span>
          <button class="secondary-button" type="button" @click="load">重置</button>
          <button class="primary-button" type="button" :disabled="!formValid || saving" @click="save">
            <PhSpinnerGap v-if="saving" :size="15" class="spin" />
            <PhCheck v-else :size="15" />{{ saving ? '正在保存' : '保存并更新预览' }}
          </button>
        </div>
      </div>

      <div class="course-editor-grid">
        <section class="course-editor-form panel">
          <div class="editor-section-head">
            <p class="eyebrow">COURSE DATA</p><h2>课程安排</h2>
            <span>严格对应 Course 数据对象</span>
          </div>
          <div class="course-media-inline">
            <div><p class="eyebrow">COURSE COVER & VIDEO</p><strong>课程封面与视频</strong><span>上传后立即在右侧手机中预览</span></div>
            <label class="course-media-drop">
              <PhUploadSimple :size="20" /><strong>{{ previewItems.length ? '继续添加图片或视频' : '上传图片或视频' }}</strong>
              <span>JPEG / PNG / WebP / MP4 / QuickTime</span>
              <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime" @change="selectFiles" />
            </label>
          </div>
          <div v-if="previewItems.length" class="course-media-list">
            <article v-for="(item, index) in previewItems" :key="item.id" :class="{ active: activePreview === index }" @click="activePreview = index">
              <img v-if="item.kind === 'image'" :src="item.url" alt="课程媒体缩略图" />
              <video v-else :src="item.url" muted />
              <span><strong>{{ item.name }}</strong><small>{{ item.pending ? '待上传 · 右侧已预览' : '已保存' }}</small></span>
              <button type="button" aria-label="移除媒体" @click.stop="item.pending ? removePending(index - media.length) : removeStored(media[index])"><PhTrash :size="15" /></button>
            </article>
          </div>
          <div class="editor-fields">
            <label>课程名称<input v-model="form.title" maxlength="120" required placeholder="输入移动端展示的课程名称" /></label>
            <div class="editor-copy-grid"><label>课程介绍<textarea v-model="form.description" maxlength="4000" placeholder="介绍课程内容与练习方向"></textarea></label><label>练习提醒<textarea v-model="form.practice_reminder" maxlength="4000" placeholder="填写课前准备与注意事项"></textarea></label></div>
            <label>授课教练<select v-model="form.coach_id" required><option value="">选择教练</option><option v-for="item in coaches.filter(v => v.status === 'active')" :key="item.id" :value="item.id">{{ item.name }} · #{{ item.id }}</option></select></label>
            <div class="member-picker-field"><div class="member-picker-label"><span>课程会员</span><small>{{ form.member_ids.length ? `已选择 ${form.member_ids.length} 人` : '至少选择 1 人' }}</small></div><div class="member-picker" :class="{ disabled: !form.coach_id }"><label v-for="item in eligibleMembers" :key="item.id" :class="{ selected: form.member_ids.includes(item.id) }"><input v-model="form.member_ids" type="checkbox" :value="item.id" :disabled="!form.coach_id" /><span><strong>{{ item.name }}</strong><small>会员 #{{ item.id }}</small></span><PhCheck v-if="form.member_ids.includes(item.id)" :size="15" /></label><p v-if="!form.coach_id">请先选择授课教练</p><p v-else-if="!eligibleMembers.length">该教练暂无可排课会员</p></div><small>支持多选，只显示当前归属于所选教练的正常会员。</small></div>
            <label>上课场馆<select v-model="form.venue_id" required><option value="">选择场馆</option><option v-for="item in venues.filter(v => v.status === 'active')" :key="item.id" :value="item.id">{{ item.name }} · {{ item.address }}</option></select></label>
            <div class="editor-time-grid"><label>开始时间<input v-model="form.starts_at" type="datetime-local" required /></label><label>结束时间<input v-model="form.ends_at" type="datetime-local" required /></label></div>
          </div>

        </section>

        <aside class="course-mobile-preview">
          <div class="preview-label"><span>移动端实时预览</span><small>390 × 780</small></div>
          <div class="mobile-frame">
            <header><button type="button"><PhArrowLeft :size="19" /></button><strong>课程详情</strong><span>•••</span></header>
            <div class="mobile-preview-scroll">
              <section class="preview-hero"><span>正式排课 · 级别未标注</span><h1>{{ form.title || '未命名课程' }}</h1><p>课程信息来自门店正式排课。</p></section>
              <section v-if="previewItems.length" class="preview-media">
                <img v-if="previewItems[activePreview]?.kind === 'image'" :src="previewItems[activePreview]?.url" alt="课程预览" />
                <video v-else :src="previewItems[activePreview]?.url" controls muted />
                <div v-if="previewItems.length > 1" class="preview-dots"><i v-for="(_, index) in previewItems" :key="index" :class="{ active: activePreview === index }" @click="activePreview = index" /></div>
              </section>
              <section v-else class="preview-media-empty"><PhImage :size="25" /><strong>暂无课程封面</strong><span>保存上传后，课程图片或视频会展示在这里。</span></section>
              <section class="preview-facts">
                <div><PhCalendarBlank :size="20" /><span>上课日期<strong>{{ form.starts_at ? formatWeekday(toIso(form.starts_at)) : '—' }}</strong></span></div>
                <div><PhClock :size="20" /><span>上课时间<strong>{{ form.starts_at ? formatDateTime(toIso(form.starts_at)) : '—' }} · {{ duration }}分钟</strong></span></div>
                <div><PhMapPin :size="20" /><span>上课地点<strong>{{ selectedVenue?.name || '待选择' }}</strong></span></div>
                <div><PhUser :size="20" /><span>授课教练<strong>{{ selectedCoach?.name || '待选择' }}</strong></span></div>
                <div><PhUsersThree :size="20" /><span>课程会员<strong>{{ selectedMembers.length ? selectedMembers.map(item => item.name).join('、') : '待选择' }}</strong></span></div>
              </section>
              <section class="preview-copy"><h2>课程介绍</h2><p>{{ form.description || '课程内容与练习要求请以授课教练和门店发布的信息为准。' }}</p><h2>练习提醒</h2><p>{{ form.practice_reminder || '请提前 10 分钟到店，穿着舒适运动服并自备饮水。' }}</p></section>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </PageState>
</template>

<style scoped>
.course-editor-page{max-width:1500px;margin:0 auto}.course-editor-toolbar{display:flex;min-height:42px;align-items:flex-start;justify-content:space-between;gap:18px}.editor-actions{display:flex;align-items:center;gap:9px}.editor-notice{max-width:430px;color:#6b7280;font-size:10px}.course-editor-grid{display:grid;grid-template-columns:minmax(560px,1fr) 430px;gap:24px;align-items:start}.course-editor-form{overflow:visible}.editor-section-head{padding:24px 26px 18px;border-bottom:1px solid #eee}.editor-section-head h2{margin:5px 0 4px;font-size:18px}.editor-section-head>span{color:#999;font-size:10px}.editor-fields{display:grid;padding:22px 26px 26px;gap:17px}.editor-fields label{display:grid;gap:8px;color:#4b5563;font-size:11px;font-weight:600}.editor-fields input,.editor-fields select{width:100%;height:43px;padding:0 12px;border:1px solid #ddd;border-radius:11px;background:#fff;color:#222;font:inherit}.editor-fields input:focus,.editor-fields select:focus{border-color:#111;outline:0;box-shadow:0 0 0 3px rgb(17 17 17/.06)}.editor-fields label small{color:#999;font-size:9px;font-weight:400}.editor-time-grid{display:grid;grid-template-columns:1fr 1fr;gap:13px}.media-head{border-top:1px solid #eee}.course-media-drop{position:relative;display:grid;margin:22px 26px;padding:25px;place-items:center;gap:7px;border:1px dashed #cfd1d4;border-radius:13px;background:#fafafa;text-align:center;cursor:pointer}.course-media-drop strong{font-size:12px}.course-media-drop span{color:#999;font-size:9px}.course-media-drop input{position:absolute;inset:0;opacity:0;cursor:pointer}.course-media-list{display:grid;padding:0 26px 26px;gap:8px}.course-media-list article{display:grid;grid-template-columns:62px 1fr 34px;gap:11px;padding:7px;align-items:center;border:1px solid #eee;border-radius:11px;cursor:pointer}.course-media-list article.active{border-color:#111}.course-media-list img,.course-media-list video{width:62px;height:48px;border-radius:7px;background:#111;object-fit:cover}.course-media-list article>span{display:grid;min-width:0;gap:4px}.course-media-list strong{overflow:hidden;font-size:10px;text-overflow:ellipsis;white-space:nowrap}.course-media-list small{color:#999;font-size:8px}.course-media-list button{display:grid;width:30px;height:30px;place-items:center;border:0;border-radius:8px;color:#777;background:#f4f4f5}.course-mobile-preview{position:sticky;top:22px}.preview-label{display:flex;margin-bottom:9px;align-items:center;justify-content:space-between;color:#555;font-size:10px}.preview-label small{color:#999}.mobile-frame{width:390px;height:780px;margin-left:auto;overflow:hidden;border:8px solid #171717;border-radius:31px;background:#fff;box-shadow:0 24px 70px rgb(0 0 0/.16)}.mobile-frame>header{display:grid;height:52px;padding:0 13px;grid-template-columns:32px 1fr 32px;align-items:center;border-bottom:1px solid #eee}.mobile-frame header button{display:grid;place-items:center;border:0;background:none}.mobile-frame header strong{text-align:center;font-size:14px}.mobile-frame header span{font-size:13px}.mobile-preview-scroll{height:calc(100% - 52px);overflow:auto}.preview-hero{padding:24px 18px 28px;background:#fffaf6}.preview-hero>span{color:#ea580c;font-size:11px;font-weight:700}.preview-hero h1{margin:18px 0 12px;font-family:serif;font-size:31px}.preview-hero p{margin:0;color:#999;font-size:11px}.preview-media{position:relative;height:218px;background:#111}.preview-media img,.preview-media video{width:100%;height:100%;object-fit:cover}.preview-dots{position:absolute;bottom:10px;left:0;right:0;display:flex;justify-content:center;gap:5px}.preview-dots i{width:5px;height:5px;border-radius:50%;background:rgb(255 255 255/.5)}.preview-dots i.active{width:13px;border-radius:99px;background:#fff}.preview-media-empty{display:grid;height:180px;margin:12px;place-items:center;align-content:center;gap:8px;border:1px dashed #e4d8d1;border-radius:14px;color:#999;background:#fff7f2;text-align:center}.preview-media-empty strong{color:#333;font-size:12px}.preview-media-empty span{max-width:250px;font-size:9px;line-height:1.5}.preview-facts{padding:9px 17px}.preview-facts>div{display:flex;padding:15px 2px;align-items:center;gap:12px;border-bottom:1px solid #eee;color:#f4511e}.preview-facts span{display:flex;flex:1;justify-content:space-between;color:#999;font-size:10px}.preview-facts strong{color:#333;font-size:11px}.preview-copy{padding:20px 17px 35px}.preview-copy h2{margin:0 0 10px;font-size:14px}.preview-copy h2:not(:first-child){margin-top:25px}.preview-copy p{margin:0;color:#777;font-size:10px;line-height:1.7}@media(max-width:1150px){.course-editor-grid{grid-template-columns:1fr}.course-mobile-preview{position:static}.mobile-frame{margin:0 auto}}@media(max-width:650px){.course-editor-toolbar{align-items:stretch;flex-direction:column}.editor-actions{align-items:stretch;flex-wrap:wrap}.course-editor-grid{display:block}.editor-time-grid{grid-template-columns:1fr}.mobile-frame{width:100%;max-width:390px}.course-mobile-preview{margin-top:18px}}
.editor-fields textarea{width:100%;min-height:92px;padding:12px;border:1px solid #ddd;border-radius:11px;background:#fff;color:#222;font:inherit;resize:vertical}.editor-fields textarea:focus{border-color:#111;outline:0;box-shadow:0 0 0 3px rgb(17 17 17/.06)}
.mobile-preview-scroll{scrollbar-width:none;-ms-overflow-style:none}.mobile-preview-scroll::-webkit-scrollbar{display:none;width:0;height:0}
.course-editor-grid{align-items:stretch}.course-editor-form{display:flex;min-height:828px;flex-direction:column}.course-media-inline{display:grid;padding:18px 26px;grid-template-columns:minmax(190px,.6fr) minmax(260px,1fr);align-items:center;gap:18px;border-bottom:1px solid #eee;background:linear-gradient(135deg,#fff 0%,#fbfbfb 100%)}.course-media-inline>div{display:grid;gap:5px}.course-media-inline>div>strong{font-size:13px}.course-media-inline>div>span{color:#999;font-size:9px}.course-media-inline .course-media-drop{min-height:86px;margin:0;padding:15px}.course-media-list{grid-template-columns:repeat(2,minmax(0,1fr));padding:14px 26px;border-bottom:1px solid #eee}.member-picker-field{display:grid;gap:8px}.member-picker-label{display:flex;align-items:center;justify-content:space-between;color:#4b5563;font-size:11px;font-weight:600}.member-picker-label small,.member-picker-field>small{color:#999;font-size:9px;font-weight:400}.member-picker{display:grid;max-height:178px;padding:8px;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;overflow:auto;border:1px solid #ddd;border-radius:12px;background:#fafafa}.member-picker>label{display:grid;min-height:51px;padding:9px 10px;grid-template-columns:1fr auto;align-items:center;gap:7px;border:1px solid transparent;border-radius:9px;background:#fff;cursor:pointer}.member-picker>label.selected{border-color:#111;background:#f4f4f5}.member-picker input{position:absolute;width:1px;height:1px;opacity:0}.member-picker label>span{display:grid;gap:3px}.member-picker label strong{font-size:10px}.member-picker label small{color:#999;font-size:8px}.member-picker>p{margin:10px;color:#999;font-size:10px}.course-mobile-preview{display:flex;height:100%;min-height:828px;flex-direction:column}.mobile-frame{height:auto;min-height:780px;flex:1}.preview-facts strong{max-width:210px;text-align:right}.editor-fields{flex:1}@media(max-width:700px){.course-media-inline{grid-template-columns:1fr}.course-media-list,.member-picker{grid-template-columns:1fr}.course-editor-form,.course-mobile-preview{min-height:0}}
.course-editor-page{display:flex;min-height:calc(100vh - 224px);flex-direction:column;overflow:visible}.course-editor-toolbar{flex:0 0 42px}.course-editor-grid{min-height:0;flex:1;align-items:start}.course-editor-form{height:auto;min-height:0;overflow:visible}.course-mobile-preview{height:auto;min-height:0}.editor-section-head{padding:12px 20px 10px}.editor-section-head h2{margin:2px 0;font-size:16px}.course-media-inline{padding:8px 20px;grid-template-columns:minmax(170px,.55fr) minmax(240px,1fr);gap:12px}.course-media-inline .course-media-drop{min-height:55px;padding:7px}.course-media-list{max-height:70px;padding:6px 20px;overflow:auto}.course-media-list article{padding:4px}.course-media-list img,.course-media-list video{height:34px}.editor-fields{padding:9px 20px 11px;gap:7px}.editor-fields label{gap:4px}.editor-fields input,.editor-fields select{height:34px}.editor-copy-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}.editor-fields textarea{min-height:48px;height:48px;padding:8px}.member-picker-field{gap:4px}.member-picker{max-height:72px;padding:4px;gap:4px}.member-picker>label{min-height:30px;padding:4px 7px}.mobile-frame{width:min(390px,100%);height:clamp(520px,calc(100vh - 250px),780px);min-height:0;flex:none}.preview-label{margin-bottom:5px}@media(max-height:800px){.preview-hero{padding:15px 18px}.preview-media,.preview-media-empty{height:145px}.preview-facts>div{padding:10px 2px}.preview-copy{padding-top:12px}.editor-fields textarea{min-height:42px;height:42px}}@media(max-width:700px){.editor-copy-grid{grid-template-columns:1fr}}
@media(max-width:1150px){.course-editor-page{min-height:0}.course-editor-grid{min-height:auto}.course-editor-form,.course-mobile-preview{height:auto;overflow:visible}.mobile-frame{height:clamp(560px,80vh,720px);min-height:0}.course-mobile-preview{margin-top:18px}}@media(max-width:700px){.mobile-frame{height:clamp(520px,78vh,680px);min-height:0}}
</style>
