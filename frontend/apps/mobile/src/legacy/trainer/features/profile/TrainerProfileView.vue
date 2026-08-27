<script setup lang="ts">
import type { MobileUser } from '@api-adapter';
import { onMounted, ref, watch } from 'vue';
import trainerAvatar from '../../assets/student-avatar.webp';
import trainerCover from '../../assets/course-gallery-guidance.webp';
import type { TrainerCourse, TrainerRecord } from '../../model';
import TrainerGeneralSettingsView from './TrainerGeneralSettingsView.vue';
import TrainerMyCoursesView from './TrainerMyCoursesView.vue';
import TrainerProfessionalView from './TrainerProfessionalView.vue';
import TrainerProfileEditor from './TrainerProfileEditor.vue';
import TrainerProfileOverview from './TrainerProfileOverview.vue';
import TrainerPublicProfileView from './TrainerPublicProfileView.vue';
import TrainerTeachingView from './TrainerTeachingView.vue';
import {
  TRAINER_PROFILE_STORAGE_KEY,
  type TrainerProfileCard,
  type TrainerProfilePage,
} from './profile.types';
import '@mobile-ui/profile.css';

const props = defineProps<{
  user: MobileUser | null;
  courses: TrainerCourse[];
  records: TrainerRecord[];
  studentCount: number;
  profileSaveState: 'idle' | 'saving' | 'saved' | 'error';
  passwordSaveState: 'idle' | 'saving' | 'saved' | 'error';
  usingRealApi: boolean;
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

const page = ref<TrainerProfilePage>('overview');
const editorReturnPage = ref<Extract<TrainerProfilePage, 'public' | 'settings'>>('public');
const saving = ref(false);
const saved = ref(false);
const saveFailed = ref(false);
const pendingCard = ref<TrainerProfileCard | null>(null);
const card = ref<TrainerProfileCard>({
  nickname: props.user?.name || '张教练',
  bio: props.usingRealApi ? '' : '专注安全、清晰和可持续的练习，用专业陪伴每一次成长。',
  city: props.usingRealApi ? '' : '北京',
  avatarUrl: props.user?.avatarUrl || trainerAvatar,
  coverUrl: trainerCover,
  studentCount: props.studentCount,
  courseCount: props.courses.length,
  praiseCount: props.usingRealApi ? 0 : 28,
  showAchievements: true,
  showData: true,
});

onMounted(() => {
  try {
    const stored = globalThis.localStorage.getItem(TRAINER_PROFILE_STORAGE_KEY);
    if (stored) {
      card.value = {
        ...card.value,
        ...(JSON.parse(stored) as Partial<TrainerProfileCard>),
        studentCount: props.studentCount,
        courseCount: props.courses.length,
      };
    }
  } catch {
    globalThis.localStorage.removeItem(TRAINER_PROFILE_STORAGE_KEY);
  }
});
watch(
  () => props.user,
  (user) => {
    if (!user) return;
    card.value = {
      ...card.value,
      nickname: user.name || card.value.nickname,
      avatarUrl: user.avatarUrl || card.value.avatarUrl,
    };
  },
);

function open(next: TrainerProfilePage) {
  page.value = next;
  emit('subpageChange', next !== 'overview');
  globalThis.scrollTo({ top: 0, behavior: 'smooth' });
}
function overview() {
  open('overview');
}
function openEditor(from: Extract<TrainerProfilePage, 'public' | 'settings'>) {
  editorReturnPage.value = from;
  open('edit');
}
function saveProfile(next: TrainerProfileCard) {
  saving.value = true;
  saved.value = false;
  saveFailed.value = false;
  pendingCard.value = next;
  emit('updateProfile', {
    name: next.nickname,
    avatarUrl: next.avatarUrl.startsWith('http') ? next.avatarUrl : (props.user?.avatarUrl ?? null),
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
    globalThis.localStorage.setItem(TRAINER_PROFILE_STORAGE_KEY, JSON.stringify(pendingCard.value));
    pendingCard.value = null;
    saving.value = false;
    saved.value = true;
    open(editorReturnPage.value);
    globalThis.setTimeout(() => (saved.value = false), 1800);
  },
);
</script>

<template>
  <div class="student-profile-root trainer-profile-root">
    <TrainerProfileOverview
      v-if="page === 'overview'"
      :card="card"
      :pending-records="records.filter((record) => record.tone === 'pending').length"
      @open="open"
    />
    <TrainerPublicProfileView
      v-else-if="page === 'public'"
      :card="card"
      :records="records"
      @back="overview"
      @edit="openEditor('public')"
      @open-record="emit('openRecord', $event)"
    />
    <TrainerProfileEditor
      v-else-if="page === 'edit'"
      :card="card"
      :saving="saving || profileSaveState === 'saving'"
      @back="open(editorReturnPage)"
      @save="saveProfile"
    />
    <TrainerTeachingView
      v-else-if="page === 'teaching'"
      :records="records"
      @back="overview"
      @open-record="emit('openRecord', $event)"
    />
    <TrainerMyCoursesView
      v-else-if="page === 'courses'"
      :courses="courses"
      @back="overview"
      @open-course="emit('openCourse', $event)"
    />
    <TrainerProfessionalView v-else-if="page === 'professional'" :card="card" @back="overview" />
    <TrainerGeneralSettingsView
      v-else
      :phone="user?.phone || '13800000003'"
      :avatar-url="card.avatarUrl"
      :password-save-state="passwordSaveState"
      @back="overview"
      @edit-profile="openEditor('settings')"
      @change-password="emit('changePassword', $event)"
      @logout="emit('logout')"
    />
    <p v-if="saved" class="student-profile-toast">教练主页已保存</p>
    <p v-if="saveFailed" class="student-profile-toast is-error" role="alert">
      保存失败，请检查网络后重试
    </p>
  </div>
</template>
