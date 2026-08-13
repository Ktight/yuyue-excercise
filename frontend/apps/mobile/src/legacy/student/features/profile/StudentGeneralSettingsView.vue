<script setup lang="ts">
import {
  PhArrowLeft,
  PhBell,
  PhCaretRight,
  PhDeviceMobile,
  PhEye,
  PhIdentificationCard,
  PhLockKey,
  PhPersonSimpleRun,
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
  encouragement: true,
  reduceMotion: false,
  publicProfile: true,
  publicRecords: false,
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
    preferences: '训练设置',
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

function submitPassword() {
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
  <section class="student-profile-subpage student-settings">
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
          <span>运动名片<small>头像、昵称与主页展示</small></span>
          <img :src="avatarUrl" alt="" />
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="emit('editProfile')">
          <PhUserCircle :size="22" />
          <span>个人基本信息<small>生日、身高与训练目标</small></span>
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
          <PhPersonSimpleRun :size="22" />
          <span>训练设置<small>训练偏好与动效体验</small></span>
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="page = 'notifications'">
          <PhBell :size="22" />
          <span>消息与提醒<small>课程提醒与教练反馈</small></span>
          <PhCaretRight :size="18" />
        </button>
        <button type="button" @click="page = 'privacy'">
          <PhSlidersHorizontal :size="22" />
          <span>通用设置<small>主页内容与记录展示</small></span>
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
      <p class="student-settings-explainer">管理登录凭证、设备与个人信息可见范围。</p>
      <div class="student-settings-summary">
        <div>
          <PhDeviceMobile :size="22" />
          <span
            >登录手机号<small>{{ maskedPhone }}</small></span
          >
        </div>
      </div>
      <p class="student-profile-section-label">修改密码</p>
      <form class="student-settings-account" @submit.prevent="submitPassword">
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
          <span>隐私设置<small>控制主页和训练记录可见范围</small></span>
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
      <p class="student-profile-section-label">提醒方式</p>
      <div class="student-settings-list">
        <label>
          <span>课程开始提醒<small>上课前收到提醒</small></span>
          <input v-model="settings.classReminder" type="checkbox" />
        </label>
        <label>
          <span>训练鼓励通知<small>教练反馈与新动态</small></span>
          <input v-model="settings.encouragement" type="checkbox" />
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
      <p class="student-settings-explainer">这些设置仅控制其他用户能看到的内容。</p>
      <div class="student-settings-list">
        <label>
          <span>公开个人主页<small>允许教练查看你的运动名片</small></span>
          <input v-model="settings.publicProfile" type="checkbox" />
        </label>
        <label>
          <span>公开训练记录<small>默认仅你和负责教练可见</small></span>
          <input v-model="settings.publicRecords" type="checkbox" />
        </label>
      </div>
    </template>
  </section>
</template>
