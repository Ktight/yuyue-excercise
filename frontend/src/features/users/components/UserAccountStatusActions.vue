<script setup lang="ts">
import { ref } from 'vue';
import { confirmAction } from '@/app/components';
import type { UserDto } from '@/features/users/model';
import { getErrorMessage } from '@/shared/api';

const props = defineProps<{
  user: UserDto;
  onToggle: (isActive: boolean) => Promise<void>;
}>();

const busy = ref(false);
const error = ref('');

async function toggle() {
  if (busy.value) return;
  const nextActive = !props.user.isActive;
  const confirmed = await confirmAction({
    title: nextActive ? '重新启用用户' : '停用用户',
    message: nextActive
      ? '启用后，该用户可以重新登录并继续使用其权限范围内的功能。'
      : '停用后，该用户将无法登录；预约、考勤和历史业务记录仍会保留。',
    confirmText: nextActive ? '确认启用' : '确认停用',
    danger: !nextActive,
  });
  if (!confirmed) return;

  busy.value = true;
  error.value = '';
  try {
    await props.onToggle(nextActive);
  } catch (cause) {
    error.value = getErrorMessage(cause, nextActive ? '用户启用失败' : '用户停用失败');
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <section class="account-status" aria-labelledby="account-status-title">
    <div>
      <div class="account-status__heading">
        <h2 id="account-status-title">账户状态</h2>
        <span :class="{ 'is-inactive': !user.isActive }">
          {{ user.isActive ? '可正常登录' : '已停用' }}
        </span>
      </div>
      <p>
        {{
          user.isActive
            ? '停用后将禁止登录，但不会删除用户及其历史业务记录。'
            : '重新启用后，用户将恢复登录和原有权限。'
        }}
      </p>
    </div>
    <button
      type="button"
      :class="{ danger: user.isActive, primary: !user.isActive }"
      :disabled="busy"
      @click="toggle"
    >
      {{ busy ? '处理中…' : user.isActive ? '停用用户' : '重新启用' }}
    </button>
    <p v-if="error" class="account-status__error" role="alert">{{ error }}</p>
  </section>
</template>

<style scoped>
.account-status {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: var(--space-4);
  align-items: center;
  max-width: 720px;
  padding: var(--space-5);
  margin-top: var(--space-5);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
.account-status__heading {
  display: flex;
  gap: var(--space-3);
  align-items: center;
}
.account-status h2,
.account-status p {
  margin: 0;
}
.account-status h2 {
  font-size: var(--text-lg);
}
.account-status p {
  margin-top: var(--space-1);
  color: var(--color-text-secondary);
}
.account-status span {
  padding: 3px var(--space-2);
  color: var(--color-success);
  font-size: var(--text-xs);
  background: var(--color-success-bg);
  border-radius: var(--radius-full);
}
.account-status span.is-inactive {
  color: var(--color-error-600);
  background: var(--color-error-bg);
}
.account-status button {
  min-width: 112px;
}
.account-status__error {
  grid-column: 1 / -1;
  color: var(--color-error-600) !important;
}
@media (max-width: 640px) {
  .account-status {
    align-items: stretch;
    grid-template-columns: 1fr;
    padding: var(--space-4);
  }
  .account-status button {
    width: 100%;
  }
}
</style>
