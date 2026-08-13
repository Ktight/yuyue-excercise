<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';

const router = useRouter();
const mobile = ref('');
const code = ref('');
const password = ref('');
const passwordAgain = ref('');
const notice = ref('');
const noticeTarget = ref<'mobile' | 'code' | 'password' | null>(null);
const noticePulse = ref(0);
let noticeTimer: number | undefined;

function clearNotice() {
  notice.value = '';
  noticeTarget.value = null;
  if (noticeTimer !== undefined) window.clearTimeout(noticeTimer);
  noticeTimer = undefined;
}

function showNotice(message: string, target: typeof noticeTarget.value = null) {
  clearNotice();
  notice.value = message;
  noticeTarget.value = target;
  noticePulse.value += 1;
  noticeTimer = window.setTimeout(clearNotice, 2600);
}

function requestCode() {
  if (!mobile.value) {
    showNotice('请先填写手机号', 'mobile');
    return;
  }
  showNotice('短信验证码功能需要后端开放后才能使用', 'code');
}

function submit() {
  if (!mobile.value) return showNotice('请填写手机号', 'mobile');
  if (!code.value) return showNotice('请填写验证码', 'code');
  if (!password.value || password.value !== passwordAgain.value) {
    return showNotice(password.value ? '两次密码不一致' : '请设置密码', 'password');
  }
  showNotice('注册功能尚未开放');
}
</script>

<template>
  <section class="login-flow register-view">
    <article class="login-form-slide register-form-slide">
      <button class="login-mode-switch" type="button" @click="router.replace({ path: '/login', query: { from: 'register' } })">登录</button>

      <div class="login-card">
        <h1>注册</h1>
        <form novalidate @submit.prevent="submit">
          <label :class="{ 'field-highlight': noticeTarget === 'mobile' }">
            <span :key="`mobile-${noticePulse}`" class="field-name">手机号</span>
            <input v-model.trim="mobile" inputmode="tel" autocomplete="tel" @focus="clearNotice" @input="clearNotice" />
          </label>

          <label :class="{ 'field-highlight': noticeTarget === 'code' }">
            <span :key="`code-${noticePulse}`" class="field-name">验证码</span>
            <span class="verification-field">
              <input v-model.trim="code" inputmode="numeric" autocomplete="one-time-code" @focus="clearNotice" @input="clearNotice" />
              <button type="button" @click="requestCode">获取验证码</button>
            </span>
          </label>

          <label :class="{ 'field-highlight': noticeTarget === 'password' }">
            <span :key="`password-${noticePulse}`" class="field-name">设置密码</span>
            <input v-model="password" type="password" autocomplete="new-password" @focus="clearNotice" @input="clearNotice" />
          </label>

          <label :class="{ 'field-highlight': noticeTarget === 'password' }">
            <span :key="`password-again-${noticePulse}`" class="field-name">确认密码</span>
            <input v-model="passwordAgain" type="password" autocomplete="new-password" @focus="clearNotice" @input="clearNotice" />
          </label>

          <button class="primary-button login-submit">注册</button>
        </form>
      </div>
    </article>

    <Transition name="notice-fade">
      <p v-if="notice" class="login-notice" role="status">{{ notice }}</p>
    </Transition>
  </section>
</template>
