<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ApiError } from '@newyoga/api-client';
import { useSessionStore } from '../session';

const login = ref('');
const password = ref('');
const verificationCode = ref('');
const notice = ref('');
const noticeTarget = ref<'login' | 'password' | 'verification' | 'credentials' | 'registration' | null>(null);
const noticePulse = ref(0);
const busy = ref(false);
const showForm = ref(false);
const loginMode = ref<'password' | 'sms'>('password');
const modeAttention = ref(false);
const session = useSessionStore();
const router = useRouter();
const route = useRoute();
let noticeTimer: number | undefined;
let attentionTimer: number | undefined;

// 后台配置接口接入前使用本地兜底图；配置为空时应直接显示登录屏。
const illustrationUrl = ref(new URL('../assets/student-welcome.webp', import.meta.url).href);
if (route.query.from === 'register') showForm.value = true;

function revealLogin() {
  showForm.value = true;
}

function clearNotice() {
  notice.value = '';
  noticeTarget.value = null;
  if (noticeTimer !== undefined) {
    window.clearTimeout(noticeTimer);
    noticeTimer = undefined;
  }
}

function showNotice(message: string, target: typeof noticeTarget.value = null) {
  clearNotice();
  notice.value = message;
  noticeTarget.value = target;
  noticePulse.value += 1;
  noticeTimer = window.setTimeout(clearNotice, 2600);
}

async function toggleLoginMode() {
  loginMode.value = loginMode.value === 'password' ? 'sms' : 'password';
  clearNotice();
  modeAttention.value = false;
  if (attentionTimer !== undefined) window.clearTimeout(attentionTimer);
  await nextTick();
  modeAttention.value = true;
  attentionTimer = window.setTimeout(() => {
    modeAttention.value = false;
    attentionTimer = undefined;
  }, 620);
}

function requestRegistration() {
  clearNotice();
  router.push('/register');
}

function requestVerificationCode() {
  if (!login.value) {
    showNotice('请先填写手机号', 'login');
    return;
  }
  showNotice('短信验证码功能需要后端开放后才能使用');
}

onMounted(() => {
  if (!illustrationUrl.value) {
    revealLogin();
  }

  const startedAt = performance.now();
  let stop: (() => void) | undefined;
  stop = watch(
    () => session.initialized,
    async (initialized) => {
      if (!initialized) return;
      stop?.();
      if (session.identity) {
        await router.replace(session.hasRole('coach') ? '/coach' : session.hasRole('member') ? '/member' : '/profile');
        return;
      }
      if (showForm.value) return;
      const remaining = Math.max(0, 800 - (performance.now() - startedAt));
      window.setTimeout(revealLogin, remaining);
    },
    { immediate: true },
  );
});

async function submit() {
  clearNotice();
  if (!login.value) {
    showNotice('请填写手机号', 'login');
    return;
  }

  if (loginMode.value === 'sms') {
    if (!verificationCode.value) {
      showNotice('请填写验证码', 'verification');
      return;
    }
    showNotice('短信登录功能需要后端开放后才能使用');
    return;
  }

  if (!password.value) {
    showNotice('请填写密码', 'password');
    return;
  }

  busy.value = true;
  try {
    await session.login(login.value, password.value);
    router.replace(session.hasRole('coach') ? '/coach' : session.hasRole('member') ? '/member' : '/profile');
  } catch (cause) {
    if (cause instanceof ApiError) {
      const target = ['account_not_found', 'unregistered'].includes(cause.body.code) ? 'registration' : 'credentials';
      showNotice(cause.message, target);
    } else {
      showNotice('暂时无法登录');
    }
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <section class="login-flow">
    <article class="login-form-slide">
      <button :key="`registration-${noticePulse}`" class="login-mode-switch" :class="{ 'action-highlight': noticeTarget === 'registration' }" type="button" @click="requestRegistration">
        注册
      </button>

      <div class="login-card">
        <h1>登录</h1>
        <form novalidate @submit.prevent="submit">
          <label :class="{ 'field-highlight': noticeTarget === 'login' || noticeTarget === 'credentials' }">
            <span :key="`login-${noticePulse}`" class="field-name">手机号</span>
            <input v-model.trim="login" inputmode="tel" autocomplete="username" @focus="clearNotice" @input="clearNotice" />
          </label>

          <label v-if="loginMode === 'password'" :class="{ 'field-highlight': noticeTarget === 'password' || noticeTarget === 'credentials', 'mode-emphasis': modeAttention }">
            <span :key="`password-${noticePulse}`" class="field-name">密码</span>
            <input v-model="password" type="password" autocomplete="current-password" @focus="clearNotice" @input="clearNotice" />
          </label>

          <label v-else :class="{ 'field-highlight': noticeTarget === 'verification', 'mode-emphasis': modeAttention }">
            <span :key="`verification-${noticePulse}`" class="field-name">验证码</span>
            <span class="verification-field">
              <input v-model.trim="verificationCode" inputmode="numeric" autocomplete="one-time-code" @focus="clearNotice" @input="clearNotice" />
              <button type="button" @click="requestVerificationCode">获取验证码</button>
            </span>
          </label>

          <div class="login-secondary-actions">
            <button type="button" @click="toggleLoginMode">
              {{ loginMode === 'password' ? '手机号登录' : '密码登录' }}
            </button>
          </div>

          <button class="primary-button login-submit" :disabled="busy">
            {{ busy ? '登录中…' : '登录' }}
          </button>
        </form>
      </div>
    </article>

    <Transition name="notice-fade">
      <p v-if="notice" class="login-notice" role="status">{{ notice }}</p>
    </Transition>

    <Transition name="splash-fade">
      <article
        v-if="illustrationUrl && !showForm"
        class="login-intro"
        :style="{ backgroundImage: `url(${illustrationUrl})` }"
        aria-label="正在加载"
      />
    </Transition>
  </section>
</template>
