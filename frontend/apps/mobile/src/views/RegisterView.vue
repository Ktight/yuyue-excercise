<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { ApiError, registrationApi } from '@newyoga/api-client';
import AnimatedNotice from '../components/AnimatedNotice.vue';

const router = useRouter();
const mobile = ref('');
const name = ref('');
const password = ref('');
const passwordAgain = ref('');
const notice = ref('');
const noticeTarget = ref<'mobile' | 'name' | 'password' | null>(null);
const noticePulse = ref(0);
const submitting = ref(false);
let noticeTimer: number | undefined;
let noticeLeaving = false;
type NoticeTarget = typeof noticeTarget.value;
type NoticeItem = { message: string; target: NoticeTarget; duration: number };
const noticeQueue: NoticeItem[] = [];

function clearNotice() {
  noticeQueue.splice(0);
  noticeLeaving = Boolean(notice.value);
  notice.value = '';
  noticeTarget.value = null;
  if (noticeTimer !== undefined) window.clearTimeout(noticeTimer);
  noticeTimer = undefined;
}

function showNextNotice() {
  if (notice.value || noticeTimer !== undefined || noticeLeaving) return;
  const nextNotice = noticeQueue.shift();
  if (!nextNotice) return;

  notice.value = nextNotice.message;
  noticeTarget.value = nextNotice.target;
  noticePulse.value += 1;
  noticeTimer = window.setTimeout(() => {
    noticeTimer = undefined;
    noticeLeaving = true;
    notice.value = '';
    noticeTarget.value = null;
  }, nextNotice.duration);
}

function handleNoticeAfterLeave() {
  noticeLeaving = false;
  showNextNotice();
}

function showNotice(message: string, target: NoticeTarget = null, duration = 2600) {
  noticeQueue.push({ message, target, duration });
  showNextNotice();
}

async function submit() {
  if (!mobile.value || !/^1\d{10}$/.test(mobile.value)) {
    return showNotice('请填写正确的手机号', 'mobile');
  }
  if (!name.value.trim()) return showNotice('请填写姓名', 'name');
  if (password.value.length < 8) return showNotice('密码至少需要 8 位', 'password');
  if (password.value !== passwordAgain.value) return showNotice('两次密码不一致', 'password');

  submitting.value = true;
  try {
    await registrationApi.submit({
      name: name.value.trim(),
      mobile: mobile.value,
      password: password.value,
    });
    showNotice('注册申请已提交，请等待管理员审核', null, 3200);
    window.setTimeout(() => router.replace('/login'), 1400);
  } catch (error) {
    if (error instanceof ApiError) {
      const messages: Record<string, string> = {
        registration_already_pending: '该手机号已有申请，正在等待管理员审核',
        account_already_exists: '该手机号已经注册，请直接登录',
        invalid_password: '密码强度不足，请更换密码',
      };
      showNotice(messages[error.body.code] ?? error.body.message);
    } else {
      showNotice('提交失败，请稍后重试');
    }
  } finally {
    submitting.value = false;
  }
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

          <label :class="{ 'field-highlight': noticeTarget === 'name' }">
            <span :key="`name-${noticePulse}`" class="field-name">姓名</span>
            <input v-model.trim="name" autocomplete="name" @focus="clearNotice" @input="clearNotice" />
          </label>

          <label :class="{ 'field-highlight': noticeTarget === 'password' }">
            <span :key="`password-${noticePulse}`" class="field-name">设置密码</span>
            <input v-model="password" type="password" autocomplete="new-password" @focus="clearNotice" @input="clearNotice" />
          </label>

          <label :class="{ 'field-highlight': noticeTarget === 'password' }">
            <span :key="`password-again-${noticePulse}`" class="field-name">确认密码</span>
            <input v-model="passwordAgain" type="password" autocomplete="new-password" @focus="clearNotice" @input="clearNotice" />
          </label>

          <button class="primary-button login-submit" :disabled="submitting">
            {{ submitting ? '正在提交…' : '注册' }}
          </button>
        </form>
      </div>
    </article>

    <Transition name="notice-fade" @after-leave="handleNoticeAfterLeave">
      <AnimatedNotice v-if="notice" :key="noticePulse" :text="notice" />
    </Transition>
  </section>
</template>
