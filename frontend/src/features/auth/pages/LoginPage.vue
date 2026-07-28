<script setup lang="ts">
/**
 * 登录页面 — 组装 LoginForm + authStore + router。
 */
import { useRoute, useRouter } from 'vue-router';
import { ROLE_HOME } from '../model';
import { DemoAccountPicker, LoginForm } from '../components';
import { useAuthStore } from '../model';

const router = useRouter();
const route = useRoute();
const authStore = useAuthStore();
const showDemoAccounts = import.meta.env.VITE_ENABLE_MOCK === 'true';

async function handleLogin(phone: string, password: string) {
  await authStore.login(phone, password);
  const role = authStore.userRole;
  const requested = typeof route.query.redirect === 'string' ? route.query.redirect : '';
  const safeRedirect =
    requested.startsWith('/') && !requested.startsWith('//') && requested !== '/login'
      ? requested
      : null;
  await router.replace(safeRedirect ?? (role ? ROLE_HOME[role] : '/login'));
}
</script>

<template>
  <div class="login-page">
    <div class="login-page__shell" :class="{ 'login-page__shell--demo': showDemoAccounts }">
      <div class="login-page__card">
        <h1 class="login-page__title">瑜悦练</h1>
        <p class="login-page__subtitle">瑜伽馆管理系统</p>
        <LoginForm :on-submit="handleLogin" />
      </div>
      <DemoAccountPicker v-if="showDemoAccounts" :on-select="handleLogin" />
    </div>
  </div>
</template>

<style scoped>
.login-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: var(--space-4);
  overflow: hidden;
  background:
    radial-gradient(circle at 18% 18%, rgba(220, 79, 11, 0.13), transparent 28rem),
    radial-gradient(circle at 86% 82%, rgba(220, 79, 11, 0.08), transparent 24rem), #fbfaf7;
}
.login-page::before {
  content: '瑜';
  position: fixed;
  right: max(5vw, var(--space-6));
  bottom: -8vh;
  font-family: Georgia, serif;
  font-size: min(52vw, 36rem);
  line-height: 1;
  color: rgba(220, 79, 11, 0.035);
  pointer-events: none;
}
.login-page__shell {
  position: relative;
  z-index: 1;
  display: grid;
  width: min(100%, 1080px);
  place-items: center;
}
.login-page__shell--demo {
  grid-template-columns: minmax(340px, 420px) minmax(0, 1fr);
  gap: var(--space-10);
  align-items: center;
}

.login-page__card {
  width: 100%;
  position: relative;
  max-width: 420px;
  padding: var(--space-10);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-2xl);
  box-shadow: var(--shadow-lg);
}

.login-page__title {
  margin: 0 0 var(--space-1);
  text-align: center;
  font-family: Georgia, 'Noto Serif SC', serif;
  font-size: var(--text-4xl);
  color: var(--color-brand);
}

.login-page__subtitle {
  margin: 0 0 var(--space-8);
  text-align: center;
  font-size: var(--text-sm);
  color: var(--color-text-tertiary);
}

@media (max-width: 640px) {
  .login-page {
    align-items: flex-start;
    padding: 56px 20px 28px;
    overflow: auto;
    background: #fff;
  }
  .login-page__shell,
  .login-page__shell--demo {
    grid-template-columns: 1fr;
    gap: var(--space-6);
  }
  .login-page__card {
    margin: 0;
    padding: 58px 0 0;
    border: 0;
    box-shadow: none;
  }
  .login-page__card::before {
    content: '瑜';
    position: absolute;
    top: 0;
    right: 18px;
    display: grid;
    width: 92px;
    height: 92px;
    place-items: center;
    color: #d5ccc5;
    border: 1px solid #e9e2dc;
    border-radius: 50% 50% 45% 55%;
    font-family: Georgia, 'Noto Serif SC', serif;
    font-size: 38px;
  }
  .login-page__title,
  .login-page__subtitle {
    text-align: left;
  }
  .login-page__title {
    color: #25211e;
    font-size: 30px;
  }
  .login-page__subtitle {
    margin-bottom: 46px;
  }
}
</style>
