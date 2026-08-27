<script setup lang="ts">
import {
  PhArrowLeft,
  PhBell,
  PhCaretRight,
  PhChalkboardTeacher,
  PhDeviceMobile,
  PhEye,
  PhIdentificationCard,
  PhLockKey,
  PhShieldCheck,
  PhSignOut,
  PhSlidersHorizontal,
  PhUserCircle,
  PhWifiHigh,
} from '@phosphor-icons/vue';
import { computed, reactive, ref } from 'vue';

type SettingsPage = 'overview' | 'security' | 'privacy' | 'notifications' | 'preferences';

const props = defineProps<{
  phone: string;
  avatarUrl: string;
  passwordSaveState: 'idle' | 'saving' | 'saved' | 'error';
}>();
const emit = defineEmits<{
  back: [];
  logout: [];
  editProfile: [];
  changePassword: [input: { currentPassword: string; newPassword: string }];
}>();

const page = ref<SettingsPage>('overview');
const settings = reactive({
  classReminder: true,
  recordReminder: true,
  reduceMotion: false,
  publicProfile: true,
  publicRecords: true,
});
const currentPassword = ref('');
const newPassword = ref('');
const error = ref('');
const title = computed(() => {
  const titles: Record<SettingsPage, string> = {
    overview: '设置',
    security: '隐私与安全',
    privacy: '隐私设置',
    notifications: '消息与提醒',
    preferences: '教学设置',
  };
  return titles[page.value];
});
const maskedPhone = computed(() =>
  props.phone.length >= 7 ? `${props.phone.slice(0, 3)}****${props.phone.slice(-4)}` : props.phone,
);

function goBack() {
  if (page.value === 'overview') emit('back');
  else page.value = 'overview';
}
function savePassword() {
  error.value = '';
  if (currentPassword.value.length < 8 || newPassword.value.length < 8) {
    error.value = '当前密码和新密码均需至少 8 位';
    return;
  }
  emit('changePassword', {
    currentPassword: currentPassword.value,
    newPassword: newPassword.value,
  });
}
</script>

<template>
  <section class="student-profile-subpage student-settings trainer-settings">
    <header class="student-profile-page-header student-settings-header">
      <button type="button" aria-label="返回" @click="goBack">
        <PhArrowLeft :size="24" />
      </button>
      <h1>{{ title }}</h1>
      <span />
    </header>

    <template v-if="page === 'overview'">
      <p class="student-profile-section-label">账户</p>
      <div class="student-settings-menu">
        <button type="button" @click="emit('editProfile')">
          <PhIdentificationCard :size="22" />
          <span>教练名片<small>头像、昵称与主页展示</small></span>
          <img :src="avatarUrl" alt="" />
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="emit('editProfile')">
          <PhUserCircle :size="22" />
          <span>个人基本信息<small>城市、简介与专业资料</small></span>
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="page = 'security'">
          <PhShieldCheck :size="22" />
          <span>隐私与安全<small>登录、密码与可见范围</small></span>
          <PhCaretRight :size="18" />
        </button>
      </div>

      <p class="student-profile-section-label">通用</p>
      <div class="student-settings-menu">
        <button type="button" @click="page = 'preferences'">
          <PhChalkboardTeacher :size="22" />
          <span>教学设置<small>课表与课后记录偏好</small></span>
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="page = 'notifications'">
          <PhBell :size="22" />
          <span>消息与提醒<small>上课与课后待办提醒</small></span>
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="page = 'privacy'">
          <PhSlidersHorizontal :size="22" />
          <span>通用设置<small>主页内容与教学记录展示</small></span>
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="page = 'security'">
          <PhWifiHigh :size="22" />
          <span>网络诊断<small>查看当前连接状态</small></span>
          <strong class="student-settings-status">正常</strong>
          <PhCaretRight :size="18" />
        </button>
      </div>
      <button class="student-logout-button" type="button" @click="emit('logout')">
        <PhSignOut :size="20" />退出登录
      </button>
    </template>

    <template v-else-if="page === 'security'">
      <p class="student-settings-explainer">管理登录凭证、设备与教练主页可见范围。</p>
      <div class="student-settings-summary">
        <div>
          <PhDeviceMobile :size="22" />
          <span
            >登录手机号<small>{{ maskedPhone }}</small></span
          >
        </div>
      </div>
      <p class="student-profile-section-label">修改密码</p>
      <form class="student-settings-account" @submit.prevent="savePassword">
        <label>
          <span>当前密码</span>
          <input
            v-model="currentPassword"
            type="password"
            autocomplete="current-password"
            placeholder="请输入当前密码"
          />
        </label>
        <label>
          <span>新密码</span>
          <input
            v-model="newPassword"
            type="password"
            autocomplete="new-password"
            placeholder="至少 8 位"
          />
        </label>
        <button type="submit" :disabled="passwordSaveState === 'saving'">
          <PhLockKey :size="18" />
          {{ passwordSaveState === 'saving' ? '正在保存' : '保存新密码' }}
        </button>
        <p v-if="passwordSaveState === 'saved'" class="student-profile-success" role="status">
          密码已修改
        </p>
        <p v-if="passwordSaveState === 'error' || error" class="student-profile-error" role="alert">
          {{ error || '密码修改失败，请检查当前密码' }}
        </p>
      </form>
      <p class="student-profile-section-label">登录安全</p>
      <div class="student-settings-menu">
        <button type="button" @click="page = 'privacy'">
          <PhEye :size="22" />
          <span>隐私设置<small>控制主页和教学记录可见范围</small></span>
          <PhCaretRight :size="18" />
        </button>
        <button type="button">
          <PhDeviceMobile :size="22" />
          <span>登录设备<small>本机 · 当前设备</small></span>
          <strong class="student-settings-status">1 台</strong>
          <PhCaretRight :size="18" />
        </button>
      </div>
    </template>

    <template v-else-if="page === 'notifications'">
      <p class="student-profile-section-label">工作提醒</p>
      <div class="student-settings-list">
        <label>
          <span>上课提醒<small>后台排课开始前提醒</small></span>
          <input v-model="settings.classReminder" type="checkbox" />
        </label>
        <label>
          <span>课后记录提醒<small>课程结束后提示补充记录</small></span>
          <input v-model="settings.recordReminder" type="checkbox" />
        </label>
      </div>
    </template>

    <template v-else-if="page === 'preferences'">
      <p class="student-profile-section-label">体验</p>
      <div class="student-settings-list">
        <label>
          <span>减少动效<small>降低页面转场和视差动画</small></span>
          <input v-model="settings.reduceMotion" type="checkbox" />
        </label>
      </div>
    </template>

    <template v-else>
      <p class="student-settings-explainer">控制学员与同事能看到的教练主页内容。</p>
      <div class="student-settings-list">
        <label>
          <span>公开教练主页<small>允许所属门店学员查看</small></span>
          <input v-model="settings.publicProfile" type="checkbox" />
        </label>
        <label>
          <span>展示教学记录<small>仅展示已发布的公开记录</small></span>
          <input v-model="settings.publicRecords" type="checkbox" />
        </label>
      </div>
    </template>
  </section>
</template>
