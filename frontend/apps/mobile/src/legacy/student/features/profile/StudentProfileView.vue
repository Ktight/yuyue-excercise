<script setup lang="ts">
import type { StudentMobileProfile } from '@api-adapter';
import { computed, onMounted, ref, watch } from 'vue';
import studentAvatar from '../../assets/student-avatar.webp';
import profileCover from '../../assets/course-gallery-restorative.webp';
import type { StudentCourse, TrainingRecord } from '../../model';
import StudentActivityView from './StudentActivityView.vue';
import StudentGeneralSettingsView from './StudentGeneralSettingsView.vue';
import StudentMembershipView from './StudentMembershipView.vue';
import StudentMyCoursesView from './StudentMyCoursesView.vue';
import StudentProfileEditor from './StudentProfileEditor.vue';
import StudentProfileOverview from './StudentProfileOverview.vue';
import StudentPublicProfileView from './StudentPublicProfileView.vue';
import {
  STUDENT_PROFILE_STORAGE_KEY,
  type StudentProfileCard,
  type StudentProfilePage,
} from './profile.types';
import '@mobile-ui/profile.css';

const props = defineProps<{
  profile: StudentMobileProfile | null;
  courses: StudentCourse[];
  bookedCourseIds: number[];
  records: TrainingRecord[];
  usingRealApi: boolean;
  profileSaveState: 'idle' | 'saving' | 'saved' | 'error';
  passwordSaveState: 'idle' | 'saving' | 'saved' | 'error';
}>();
const emit = defineEmits<{
  back: [];
  logout: [];
  updateProfile: [input: { name: string; avatarUrl: string | null }];
  changePassword: [input: { currentPassword: string; newPassword: string }];
  openCourse: [id: number];
  openRecord: [id: number];
  subpageChange: [open: boolean];
}>();

const page = ref<StudentProfilePage>('overview');
const editorReturnPage = ref<Extract<StudentProfilePage, 'public' | 'settings'>>('public');
const saving = ref(false);
const saved = ref(false);
const saveFailed = ref(false);
const pendingCard = ref<StudentProfileCard | null>(null);
const card = ref<StudentProfileCard>({
  nickname: props.profile?.name || '李学员',
  bio: '认真练习，也认真感受身体的每一次变化。',
  city: '上海',
  avatarUrl: props.profile?.avatarUrl || studentAvatar,
  coverUrl: profileCover,
  followingCount: 1,
  followerCount: 0,
  encouragementCount: 3,
  showAchievements: true,
  showData: true,
});
const totalMinutes = computed(() => props.records.reduce((sum, item) => sum + item.duration, 0));

onMounted(() => {
  try {
    const stored = globalThis.localStorage.getItem(STUDENT_PROFILE_STORAGE_KEY);
    if (stored)
      card.value = { ...card.value, ...(JSON.parse(stored) as Partial<StudentProfileCard>) };
  } catch {
    globalThis.localStorage.removeItem(STUDENT_PROFILE_STORAGE_KEY);
  }
});

watch(
  () => props.profile,
  (profile) => {
    if (!profile) return;
    card.value = {
      ...card.value,
      nickname: profile.name || card.value.nickname,
      avatarUrl: profile.avatarUrl || card.value.avatarUrl,
    };
  },
);

function open(next: StudentProfilePage) {
  page.value = next;
  emit('subpageChange', next !== 'overview');
  globalThis.scrollTo({ top: 0, behavior: 'smooth' });
}

function goOverview() {
  open('overview');
}

function openEditor(from: Extract<StudentProfilePage, 'public' | 'settings'>) {
  editorReturnPage.value = from;
  open('edit');
}

function goBack() {
  if (page.value === 'overview') emit('back');
  else if (page.value === 'edit') open(editorReturnPage.value);
  else goOverview();
}

function saveProfile(next: StudentProfileCard) {
  saving.value = true;
  saved.value = false;
  saveFailed.value = false;
  pendingCard.value = next;
  emit('updateProfile', {
    name: next.nickname,
    avatarUrl: next.avatarUrl.startsWith('http')
      ? next.avatarUrl
      : (props.profile?.avatarUrl ?? null),
  });
}

watch(
  () => props.profileSaveState,
  (state) => {
    if (!pendingCard.value) return;
    if (state === 'error') {
      saving.value = false;
      saveFailed.value = true;
      pendingCard.value = null;
      return;
    }
    if (state !== 'saved') return;
    card.value = pendingCard.value;
    globalThis.localStorage.setItem(STUDENT_PROFILE_STORAGE_KEY, JSON.stringify(pendingCard.value));
    pendingCard.value = null;
    saving.value = false;
    saved.value = true;
    open(editorReturnPage.value);
    globalThis.setTimeout(() => (saved.value = false), 1800);
  },
);
</script>

<template>
  <div class="student-profile-root">
    <StudentProfileOverview
      v-if="page === 'overview'"
      :card="card"
      :profile="profile"
      :course-count="courses.length"
      :activity-count="records.length"
      :total-minutes="totalMinutes"
      @open="open"
    />
    <StudentPublicProfileView
      v-else-if="page === 'public'"
      :card="card"
      :records="records"
      :total-minutes="totalMinutes"
      @back="goOverview"
      @edit="openEditor('public')"
      @open-record="emit('openRecord', $event)"
    />
    <StudentProfileEditor
      v-else-if="page === 'edit'"
      :card="card"
      :saving="saving || profileSaveState === 'saving'"
      @back="open(editorReturnPage)"
      @save="saveProfile"
    />
    <StudentActivityView
      v-else-if="page === 'activity'"
      :records="records"
      @back="goOverview"
      @open-record="emit('openRecord', $event)"
    />
    <StudentMyCoursesView
      v-else-if="page === 'courses'"
      :courses="courses"
      :booked-course-ids="bookedCourseIds"
      @back="goOverview"
      @open-course="emit('openCourse', $event)"
    />
    <StudentMembershipView
      v-else-if="page === 'membership'"
      :profile="profile"
      @back="goOverview"
    />
    <StudentGeneralSettingsView
      v-else
      :phone="profile?.phone || '13800000004'"
      :avatar-url="card.avatarUrl"
      :password-save-state="passwordSaveState"
      @back="goBack"
      @edit-profile="openEditor('settings')"
      @change-password="emit('changePassword', $event)"
      @logout="emit('logout')"
    />
    <p v-if="saved" class="student-profile-toast" role="status">主页资料已保存</p>
    <p v-if="saveFailed" class="student-profile-toast is-error" role="alert">
      保存失败，请检查网络后重试
    </p>
  </div>
</template>
