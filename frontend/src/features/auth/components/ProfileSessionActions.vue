<script setup lang="ts">
import { useRouter } from 'vue-router';
import { logoutSession } from '@/shared/session';

const router = useRouter();

async function logout() {
  await logoutSession();
  await router.replace('/login');
}
</script>

<template>
  <section class="session-actions" aria-labelledby="account-security-title">
    <div>
      <h2 id="account-security-title">账户与安全</h2>
      <p>定期更新密码；退出登录会清除当前设备的会话。</p>
    </div>
    <div class="session-actions__buttons">
      <RouterLink to="/change-password">修改密码</RouterLink>
      <button type="button" @click="logout">退出登录</button>
    </div>
  </section>
</template>

<style scoped>
.session-actions {
  display: flex;
  gap: var(--space-4);
  align-items: center;
  justify-content: space-between;
  padding: var(--space-4);
  background: var(--mobile-surface);
  border: 1px solid var(--mobile-border);
  border-radius: var(--radius-card);
}
.session-actions h2,
.session-actions p {
  margin: 0;
}
.session-actions h2 {
  font-size: var(--text-base);
}
.session-actions p {
  margin-top: var(--space-1);
  color: var(--mobile-text-muted);
  font-size: var(--text-sm);
}
.session-actions__buttons {
  display: flex;
  gap: var(--space-2);
}
.session-actions a,
.session-actions button {
  display: inline-grid;
  min-height: var(--mobile-control-height);
  padding: 0 var(--space-4);
  place-items: center;
  color: var(--mobile-text);
  font: inherit;
  text-decoration: none;
  background: var(--mobile-surface);
  border: 1px solid var(--mobile-border);
  border-radius: var(--radius-button);
}
.session-actions button {
  color: var(--color-error);
}
@media (max-width: 640px) {
  .session-actions {
    align-items: stretch;
    flex-direction: column;
  }
  .session-actions__buttons > * {
    flex: 1;
  }
}
</style>
