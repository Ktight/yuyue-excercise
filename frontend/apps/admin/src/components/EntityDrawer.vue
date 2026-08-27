<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { PhCalendarBlank, PhCheckCircle, PhImage, PhMapPin, PhTrash, PhUploadSimple, PhUserCircle, PhUsersThree, PhX } from '@phosphor-icons/vue'
import {
  ApiError,
  courseApi,
  peopleApi,
  venueApi,
  type Coach,
  type Course,
  type Member,
  type Venue,
} from '@newyoga/api-client'
import ImageUploadField from './ImageUploadField.vue'
import ProfileLifecycleActions from './ProfileLifecycleActions.vue'
import {
  closeEntityDrawer,
  drawerEntity,
  drawerKind,
  drawerMode,
  drawerOpen,
  notifyEntitySaved,
  refreshToken,
} from '../adminUi'
import { toLocalInput, toUtcInput } from '../utils/format'
import { courseSubmissionFeedback } from '../utils/courseSubmissionErrors'

const form = ref<HTMLFormElement | null>(null)
const router = useRouter()
const saving = ref(false)
const notice = ref('')
const courseFieldErrors = ref<Record<string, string>>({})
const coaches = ref<Coach[]>([])
const members = ref<Member[]>([])
const venues = ref<Venue[]>([])
const courseMedia = ref<Array<{ file: File; url: string; kind: 'image' | 'video' }>>([])
const draft = reactive({
  name: '', avatar: '', image: '', contact: '', bio: '', training_goal: '', current_condition: '', precautions: '',
  login_mobile: '', login_password: '12345678', new_password: '',
  address: '', location_info: '', coach_id: '', member_ids: [] as string[], venue_id: '', starts_at: '', ends_at: '',
  course_title: '私教课程', course_description: '', practice_reminder: '',
})

const nouns = { courses: '课程', members: '会员', coaches: '教练', venues: '场馆' }
const title = computed(() => `${drawerMode.value === 'create' ? '新建' : '编辑'}${nouns[drawerKind.value]}`)
const icon = computed(() => ({
  courses: PhCalendarBlank,
  members: PhUsersThree,
  coaches: PhUserCircle,
  venues: PhMapPin,
}[drawerKind.value]))
const eligibleMembers = computed(() => members.value.filter((member) => (
  member.status === 'active' && (!draft.coach_id || member.current_coach_id === draft.coach_id)
)))

function clearCourseMedia() {
  courseMedia.value.forEach((item) => URL.revokeObjectURL(item.url))
  courseMedia.value = []
}

function selectCourseMedia(event: Event) {
  const input = event.target as HTMLInputElement
  notice.value = ''
  for (const file of [...(input.files ?? [])]) {
    if (!['image/jpeg', 'image/png', 'image/webp', 'video/mp4', 'video/quicktime'].includes(file.type)) {
      notice.value = `${file.name} 不是支持的图片或视频格式。`
      continue
    }
    courseMedia.value.push({
      file,
      url: URL.createObjectURL(file),
      kind: file.type.startsWith('image/') ? 'image' : 'video',
    })
  }
  input.value = ''
}

function removeCourseMedia(index: number) {
  URL.revokeObjectURL(courseMedia.value[index].url)
  courseMedia.value.splice(index, 1)
}

function handleDrawerKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && drawerOpen.value) closeEntityDrawer()
}

function handleProfileDeleted() {
  const destination = drawerKind.value === 'members' ? '/members' : '/coaches'
  refreshToken.value += 1
  closeEntityDrawer()
  void router.push(destination)
}

function resetDraft() {
  courseFieldErrors.value = {}
  Object.assign(draft, {
    name: '', avatar: '', image: '', contact: '', bio: '', training_goal: '', current_condition: '', precautions: '',
    login_mobile: '', login_password: '12345678', new_password: '',
    address: '', location_info: '', coach_id: '', member_ids: [], venue_id: '', starts_at: '', ends_at: '',
    course_title: '私教课程', course_description: '', practice_reminder: '',
  })

  const entity = drawerEntity.value
  if (!entity) return
  if (drawerKind.value === 'courses') {
    const item = entity as Course
    Object.assign(draft, {
      coach_id: item.coach_id,
      member_ids: [...(item.member_ids?.length ? item.member_ids : [item.member_id])],
      venue_id: item.venue_id,
      starts_at: toLocalInput(item.starts_at),
      ends_at: toLocalInput(item.ends_at),
      course_title: item.title,
      course_description: item.description,
      practice_reminder: item.practice_reminder,
    })
  } else if (drawerKind.value === 'members') {
    const item = entity as Member
    Object.assign(draft, { name: item.name, avatar: item.avatar, contact: item.contact })
  } else if (drawerKind.value === 'coaches') {
    const item = entity as Coach
    Object.assign(draft, { name: item.name, avatar: item.avatar, contact: item.contact, bio: item.bio })
  } else {
    const item = entity as Venue
    Object.assign(draft, {
      name: item.name,
      image: item.image,
      address: item.address,
      location_info: item.location_info,
      contact: item.contact,
    })
  }
}

async function loadCourseOptions() {
  const [coachResult, memberResult, venueResult] = await Promise.all([
    peopleApi.allCoaches(),
    peopleApi.allMembers(),
    venueApi.all(),
  ])
  coaches.value = coachResult
  members.value = memberResult
  venues.value = venueResult
}

onMounted(() => {
  void loadCourseOptions()
  window.addEventListener('keydown', handleDrawerKeydown)
})
watch(refreshToken, () => { void loadCourseOptions() })
watch(drawerOpen, (open) => {
  if (!open) return
  notice.value = ''
  clearCourseMedia()
  resetDraft()
}, { flush: 'sync' })
watch(() => draft.coach_id, () => {
  const eligibleIds = new Set(eligibleMembers.value.map((member) => member.id))
  draft.member_ids = draft.member_ids.filter((id) => eligibleIds.has(id))
})

async function submit() {
  notice.value = ''
  courseFieldErrors.value = {}
  if (!form.value?.reportValidity()) return
  if (drawerKind.value === 'courses' && new Date(draft.ends_at) <= new Date(draft.starts_at)) {
    notice.value = '结束时间必须晚于开始时间。'
    return
  }
  if (drawerKind.value === 'courses' && !draft.member_ids.length) {
    notice.value = '请至少选择一名课程会员。'
    return
  }

  saving.value = true
  try {
    if (drawerKind.value === 'courses') {
      const body = {
        title: draft.course_title.trim(),
        description: draft.course_description.trim(),
        practice_reminder: draft.practice_reminder.trim(),
        coach_id: draft.coach_id,
        member_id: draft.member_ids[0],
        member_ids: [...draft.member_ids],
        venue_id: draft.venue_id,
        starts_at: toUtcInput(draft.starts_at),
        ends_at: toUtcInput(draft.ends_at),
      }
      if (drawerMode.value === 'create') {
        const created = await courseApi.create(body)
        for (const item of courseMedia.value) await courseApi.uploadMedia(created.data.id, item.file)
        clearCourseMedia()
      } else await courseApi.update((drawerEntity.value as Course).id, body)
    } else if (drawerKind.value === 'members') {
      const body = drawerMode.value === 'create'
        ? {
            name: draft.name.trim(), avatar: draft.avatar, contact: draft.contact.trim(),
            training_goal: draft.training_goal.trim(), current_condition: draft.current_condition.trim(),
            precautions: draft.precautions.trim(),
          }
        : { name: draft.name.trim(), avatar: draft.avatar, contact: draft.contact.trim() }
      if (drawerMode.value === 'create') await peopleApi.createMember(body)
      else await peopleApi.updateMember((drawerEntity.value as Member).id, body)
    } else if (drawerKind.value === 'coaches') {
      const body = {
        name: draft.name.trim(), avatar: draft.avatar, contact: draft.contact.trim(), bio: draft.bio.trim(),
      }
      if (drawerMode.value === 'create') {
        await peopleApi.createCoach({
          ...body,
          contact: body.contact || draft.login_mobile.trim(),
          mobile: draft.login_mobile.trim(),
          password: draft.login_password,
        })
      } else {
        const coachId = (drawerEntity.value as Coach).id
        await peopleApi.updateCoach(coachId, body)
        if (draft.new_password) await peopleApi.resetCoachPassword(coachId, draft.new_password)
      }
    } else {
      const body = {
        name: draft.name.trim(), image: draft.image, address: draft.address.trim(),
        location_info: draft.location_info.trim(), contact: draft.contact.trim(),
      }
      if (drawerMode.value === 'create') await venueApi.create(body)
      else await venueApi.update((drawerEntity.value as Venue).id, body)
    }
    notifyEntitySaved()
  } catch (error) {
    if (error instanceof ApiError && drawerKind.value === 'courses') {
      const feedback = courseSubmissionFeedback(error.body)
      notice.value = feedback.summary
      courseFieldErrors.value = feedback.fields
    } else {
      notice.value = error instanceof ApiError ? error.message : '保存失败，请检查填写内容后重试。'
    }
  } finally {
    saving.value = false
  }
}
onBeforeUnmount(() => {
  clearCourseMedia()
  window.removeEventListener('keydown', handleDrawerKeydown)
})
</script>

<template>
  <Transition name="drawer">
    <div v-if="drawerOpen" class="drawer-layer" @click.self="closeEntityDrawer">
      <aside class="create-drawer" role="dialog" aria-modal="true" :aria-label="title">
        <header>
          <div>
            <p class="eyebrow">{{ drawerMode === 'create' ? 'CREATE' : 'EDIT' }}</p>
            <h2>{{ title }}</h2>
            <span>字段、关联关系和边界与后台公开数据对象保持一致。</span>
          </div>
          <button type="button" aria-label="关闭" @click.stop="closeEntityDrawer"><PhX :size="18" /></button>
        </header>

        <form ref="form" class="create-form" @submit.prevent="submit">
          <div class="form-intro">
            <component :is="icon" :size="20" />
            <span><strong>{{ title }}</strong><small>带星号的字段为必填项，提交后由后端再次校验。</small></span>
          </div>

          <template v-if="drawerKind === 'courses'">
            <label :class="{ 'has-field-error': courseFieldErrors.title }">课程名称 <span>必填 · 最大 120 字符</span><input v-model="draft.course_title" required maxlength="120" placeholder="例如：肩颈舒缓私教课" /><small v-if="courseFieldErrors.title" class="field-error">{{ courseFieldErrors.title }}</small></label>
            <div v-if="drawerMode === 'create'" class="drawer-course-media">
              <label class="drawer-course-upload">
                <PhUploadSimple :size="20" />
                <span><strong>上传课程图片或视频</strong><small>JPEG、PNG、WebP、MP4 或 QuickTime；创建课程后自动上传。</small></span>
                <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime" @change="selectCourseMedia" />
              </label>
              <div v-if="courseMedia.length" class="drawer-course-media-list">
                <article v-for="(item, index) in courseMedia" :key="item.url">
                  <img v-if="item.kind === 'image'" :src="item.url" alt="待上传课程图片" />
                  <span v-else class="drawer-video-preview"><PhImage :size="18" />视频</span>
                  <span><strong>{{ item.file.name }}</strong><small>待课程创建后上传</small></span>
                  <button type="button" aria-label="移除待上传媒体" @click="removeCourseMedia(index)"><PhTrash :size="14" /></button>
                </article>
              </div>
            </div>
            <label :class="{ 'has-field-error': courseFieldErrors.description }">课程介绍 <span>可选</span><textarea v-model="draft.course_description" maxlength="4000" placeholder="介绍本节课程的内容和训练方向"></textarea><small v-if="courseFieldErrors.description" class="field-error">{{ courseFieldErrors.description }}</small></label>
            <label :class="{ 'has-field-error': courseFieldErrors.practice_reminder }">练习提醒 <span>可选</span><textarea v-model="draft.practice_reminder" maxlength="4000" placeholder="课前准备、服装、饮水或注意事项"></textarea><small v-if="courseFieldErrors.practice_reminder" class="field-error">{{ courseFieldErrors.practice_reminder }}</small></label>
            <label :class="{ 'has-field-error': courseFieldErrors.coach_id }">教练 <span>必填 · coach_id</span>
              <select v-model="draft.coach_id" required>
                <option value="">选择正常教练</option>
                <option v-for="item in coaches.filter((item) => item.status === 'active')" :key="item.id" :value="item.id">{{ item.name }} · #{{ item.id }}</option>
              </select><small v-if="courseFieldErrors.coach_id" class="field-error">{{ courseFieldErrors.coach_id }}</small>
            </label>
            <div class="drawer-member-field" :class="{ 'has-field-error': courseFieldErrors.member_ids }"><div><strong>课程会员</strong><span>必填 · 支持多选 · 已选 {{ draft.member_ids.length }} 人</span></div><div class="drawer-member-picker"><label v-for="item in eligibleMembers" :key="item.id" :class="{ selected: draft.member_ids.includes(item.id) }"><input v-model="draft.member_ids" type="checkbox" :value="item.id" :disabled="!draft.coach_id" /><span>{{ item.name }} · #{{ item.id }}</span><PhCheckCircle v-if="draft.member_ids.includes(item.id)" :size="16" /></label><p v-if="!draft.coach_id">请先选择教练</p></div><small class="field-help">仅显示当前归属于所选教练的正常会员。</small><small v-if="courseFieldErrors.member_ids" class="field-error">{{ courseFieldErrors.member_ids }}</small></div>
            <label :class="{ 'has-field-error': courseFieldErrors.venue_id }">场馆 <span>必填 · venue_id</span>
              <select v-model="draft.venue_id" required>
                <option value="">选择正常场馆</option>
                <option v-for="item in venues.filter((item) => item.status === 'active')" :key="item.id" :value="item.id">{{ item.name }} · {{ item.address }}</option>
              </select><small v-if="courseFieldErrors.venue_id" class="field-error">{{ courseFieldErrors.venue_id }}</small>
            </label>
            <div class="form-columns">
              <label :class="{ 'has-field-error': courseFieldErrors.starts_at }">开始时间 <span>必填 · starts_at</span><input v-model="draft.starts_at" type="datetime-local" required /><small v-if="courseFieldErrors.starts_at" class="field-error">{{ courseFieldErrors.starts_at }}</small></label>
              <label :class="{ 'has-field-error': courseFieldErrors.ends_at }">结束时间 <span>必填 · ends_at</span><input v-model="draft.ends_at" type="datetime-local" required /><small v-if="courseFieldErrors.ends_at" class="field-error">{{ courseFieldErrors.ends_at }}</small></label>
            </div>
          </template>

          <template v-else-if="drawerKind === 'members'">
            <label>会员姓名 <span>必填 · 最大 100 字符</span><input v-model="draft.name" required maxlength="100" placeholder="输入会员姓名" /></label>
            <ImageUploadField v-model="draft.avatar" label="上传会员头像" />
            <label>联系方式 <span>可选 · 最大 100 字符</span><input v-model="draft.contact" maxlength="100" placeholder="手机号或其他联系方式" /></label>
            <template v-if="drawerMode === 'create'">
              <label>训练目标 <span>可选 · training_goal</span><textarea v-model="draft.training_goal" placeholder="例如：提升柔韧性、改善体态"></textarea></label>
              <label>当前身体状况 <span>可选 · current_condition</span><textarea v-model="draft.current_condition" placeholder="近期身体状态、运动基础等"></textarea></label>
              <label>注意事项 <span>可选 · precautions</span><textarea v-model="draft.precautions" placeholder="伤病史、运动禁忌等"></textarea></label>
            </template>
            <p v-else class="object-note">训练目标、身体状况和注意事项属于训练资料，由当前教练通过独立权限边界维护。</p>
            <div v-if="drawerMode === 'edit'" class="drawer-lifecycle-section">
              <div><strong>业务档案状态</strong><small>停用后仍可登录和查看历史，但不能参与新课程或新业务。</small></div>
              <ProfileLifecycleActions kind="member" :profile-id="(drawerEntity as Member).id" :status="(drawerEntity as Member).status" @changed="notifyEntitySaved" @deleted="handleProfileDeleted" />
            </div>
          </template>

          <template v-else-if="drawerKind === 'coaches'">
            <label>教练姓名 <span>必填 · 最大 100 字符</span><input v-model="draft.name" required maxlength="100" placeholder="输入教练姓名" /></label>
            <ImageUploadField v-model="draft.avatar" label="上传教练头像" />
            <template v-if="drawerMode === 'create'">
              <label>登录手机号 <span>必填 · 创建后可直接登录</span><input v-model="draft.login_mobile" required maxlength="32" inputmode="tel" autocomplete="username" placeholder="输入教练登录手机号" /></label>
              <label>初始密码 <span>必填 · 默认 12345678</span><input v-model="draft.login_password" required maxlength="128" type="password" autocomplete="new-password" /></label>
              <p class="object-note">教练创建后可直接使用手机号和初始密码登录，建议首次登录后立即修改密码。</p>
            </template>
            <label>联系方式 <span>可选 · 最大 100 字符</span><input v-model="draft.contact" maxlength="100" placeholder="手机号或其他联系方式" /></label>
            <label>个人简介 <span>可选 · bio</span><textarea v-model="draft.bio" placeholder="教学方向、经验与擅长领域"></textarea></label>
            <template v-if="drawerMode === 'edit'">
              <label>重置登录密码 <span>可选 · 留空则不修改</span><input v-model="draft.new_password" maxlength="128" type="password" autocomplete="new-password" placeholder="输入新的登录密码" /></label>
              <div class="drawer-lifecycle-section">
                <div><strong>业务档案状态</strong><small>停用后仍可登录和查看历史，但不能参与新课程或新业务。</small></div>
                <ProfileLifecycleActions kind="coach" :profile-id="(drawerEntity as Coach).id" :status="(drawerEntity as Coach).status" @changed="notifyEntitySaved" @deleted="handleProfileDeleted" />
              </div>
            </template>
          </template>

          <template v-else>
            <label>场馆名称 <span>必填 · 最大 200 字符</span><input v-model="draft.name" required maxlength="200" placeholder="例如：静心教室 A" /></label>
            <ImageUploadField v-model="draft.image" label="上传场馆图片" hint="JPEG、PNG 或 WebP，最大 5 MB；新建和编辑后均会保存。" alt="场馆图片预览" />
            <label>详细地址 <span>必填 · 最大 500 字符</span><input v-model="draft.address" required maxlength="500" placeholder="输入完整地址" /></label>
            <label>位置说明 <span>可选 · 最大 500 字符</span><textarea v-model="draft.location_info" maxlength="500" placeholder="楼层、门牌或到达方式"></textarea></label>
            <label>联系电话 <span>可选 · 最大 100 字符</span><input v-model="draft.contact" maxlength="100" placeholder="场馆联系电话" /></label>
          </template>

          <p v-if="notice" class="form-error">{{ notice }}</p>
        </form>

        <footer>
          <p class="validation-ready"><PhCheckCircle :size="14" />必填项、长度、关联关系、文件类型和时间边界会在提交时检查。</p>
          <div>
            <button class="drawer-cancel" type="button" @click="closeEntityDrawer">取消</button>
            <button class="drawer-submit active-submit" :disabled="saving" @click="submit">{{ saving ? '保存中…' : drawerMode === 'create' ? '创建' : '保存' }}</button>
          </div>
        </footer>
      </aside>
    </div>
  </Transition>
</template>

<style scoped>
.drawer-member-field{display:grid;gap:8px}.drawer-member-field>div:first-child{display:flex;align-items:center;justify-content:space-between}.drawer-member-field>div:first-child strong{font-size:12px}.drawer-member-field>div:first-child span,.field-help{color:#999;font-size:9px}.drawer-member-picker{display:grid;max-height:170px;padding:8px;grid-template-columns:1fr 1fr;gap:7px;overflow:auto;border:1px solid #ddd;border-radius:12px;background:#fafafa}.drawer-member-picker label{display:grid;min-height:44px;padding:9px;grid-template-columns:1fr auto;align-items:center;border:1px solid transparent;border-radius:9px;background:#fff;cursor:pointer}.drawer-member-picker label.selected{border-color:#111;background:#f2f2f3}.drawer-member-picker input{position:absolute;width:1px;height:1px;opacity:0}.drawer-member-picker span{font-size:10px}.drawer-member-picker p{margin:9px;color:#999;font-size:10px}@media(max-width:520px){.drawer-member-picker{grid-template-columns:1fr}}
.drawer-course-media{display:grid;gap:8px}.drawer-course-upload{position:relative;display:flex;min-height:78px;padding:13px;align-items:center;gap:12px;border:1px dashed #cfd1d4;border-radius:12px;background:#fafafa;cursor:pointer}.drawer-course-upload:hover{border-color:#777;background:#f7f7f7}.drawer-course-upload>span{display:grid;gap:4px}.drawer-course-upload strong{font-size:11px}.drawer-course-upload small{color:#999;font-size:9px;font-weight:400}.drawer-course-upload input{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:pointer}.drawer-course-media-list{display:grid;gap:6px}.drawer-course-media-list article{display:grid;grid-template-columns:50px 1fr 30px;gap:9px;padding:6px;align-items:center;border:1px solid #eee;border-radius:10px}.drawer-course-media-list img,.drawer-video-preview{display:grid;width:50px;height:38px;place-items:center;border-radius:7px;background:#eee;object-fit:cover;color:#777;font-size:8px}.drawer-course-media-list article>span:nth-child(2){display:grid;min-width:0;gap:3px}.drawer-course-media-list article>span:nth-child(2) strong{overflow:hidden;font-size:9px;text-overflow:ellipsis;white-space:nowrap}.drawer-course-media-list article>span:nth-child(2) small{color:#999;font-size:8px}.drawer-course-media-list button{display:grid;width:28px;height:28px;place-items:center;border:0;border-radius:7px;color:#777;background:#f4f4f5}
.drawer-lifecycle-section{display:grid;padding:15px;gap:13px;border:1px solid #ece5e3;border-radius:12px;background:#fffafa}.drawer-lifecycle-section>div:first-child{display:grid;gap:4px}.drawer-lifecycle-section strong{font-size:11px}.drawer-lifecycle-section small{color:#8d7773;font-size:9px;line-height:1.55}
.has-field-error input,.has-field-error select,.has-field-error textarea,.has-field-error .drawer-member-picker{border-color:#dc2626!important;box-shadow:0 0 0 3px rgb(220 38 38/.07)}.field-error{display:block!important;color:#b91c1c!important;font-size:9px!important;font-weight:500!important;line-height:1.45}
</style>
