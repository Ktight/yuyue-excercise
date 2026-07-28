<script setup lang="ts">
import { useRouter } from 'vue-router';
import { sessionSummary } from '@/shared/session';
/**
 * 404 页面。
 */
const router = useRouter();
function goHome() {
  const target =
    sessionSummary.value?.role === 'trainer'
      ? '/trainer'
      : sessionSummary.value?.role === 'student'
        ? '/student'
        : '/admin';
  void router.push(sessionSummary.value ? target : '/login');
}
</script>

<template>
  <div class="not-found">
    <p class="not-found__code">404 页面未找到</p>
    <div class="not-found__illustration" aria-hidden="true">404</div>
    <h2>页面未找到</h2>
    <p>抱歉，您访问的页面不存在或已被移除。</p>
    <button @click="goHome">检查访问地址</button>
  </div>
</template>

<style scoped>
.not-found {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-height: 100vh;
  padding: 42px 24px 80px;
  text-align: center;
  color: var(--color-text-secondary);
  background: #fff;
}
.not-found button {
  width: min(100%, 360px);
  margin-top: auto;
  padding: 12px 18px;
  color: #d7470b;
  background: #fff;
  border: 1px solid #d7470b;
  border-radius: 7px;
}
.not-found h2 {
  margin: 0 0 10px;
  font-size: 20px;
  color: var(--color-text-primary);
}
.not-found p {
  margin: 0;
  font-size: 13px;
}
.not-found__code {
  color: #25211e;
  font-size: 17px !important;
  font-weight: 650;
}
.not-found__illustration {
  display: grid;
  width: 190px;
  height: 180px;
  margin: 46px 0 22px;
  place-items: center;
  color: #6d6965;
  background: radial-gradient(circle, #f7f1ed 0 48%, transparent 49%);
  font-family: Georgia, serif;
  font-size: 48px;
  font-weight: 700;
}
</style>
