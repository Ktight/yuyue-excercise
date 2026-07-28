<script setup lang="ts">
export interface BatchFailureItem {
  key: string;
  label: string;
  code: string;
  message: string;
  retryable: boolean;
}

defineProps<{
  total: number;
  succeeded: number;
  failures: BatchFailureItem[];
  retrying?: boolean;
}>();
defineEmits<{ retry: [string[]] }>();
</script>

<template>
  <section class="batch-result" aria-labelledby="batch-result-title">
    <header>
      <div>
        <p>批量操作结果</p>
        <h2 id="batch-result-title">
          {{ failures.length ? '部分项目需要处理' : '全部处理完成' }}
        </h2>
      </div>
      <strong>{{ succeeded }}/{{ total }}</strong>
    </header>
    <div class="batch-result__bar" aria-hidden="true">
      <span :style="{ width: `${total ? (succeeded / total) * 100 : 0}%` }" />
    </div>
    <p v-if="!failures.length" class="batch-result__success">所有项目均已成功处理。</p>
    <template v-else>
      <ul>
        <li v-for="failure in failures" :key="failure.key">
          <div>
            <strong>{{ failure.label }}</strong>
            <span>{{ failure.message }}</span>
            <code>{{ failure.code }}</code>
          </div>
          <span>{{ failure.retryable ? '可重试' : '需人工处理' }}</span>
        </li>
      </ul>
      <button
        type="button"
        :disabled="retrying || !failures.some((item) => item.retryable)"
        @click="
          $emit(
            'retry',
            failures.filter((item) => item.retryable).map((item) => item.key),
          )
        "
      >
        {{ retrying ? '正在重试…' : '重试可恢复项目' }}
      </button>
    </template>
  </section>
</template>

<style scoped>
.batch-result {
  display: grid;
  gap: var(--space-4);
  padding: var(--space-5);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
header p,
header h2 {
  margin: 0;
}
header p {
  margin-bottom: var(--space-1);
  color: var(--color-text-muted);
}
header > strong {
  color: var(--color-primary);
  font-size: 1.75rem;
}
.batch-result__bar {
  height: 8px;
  overflow: hidden;
  background: var(--color-border);
  border-radius: 999px;
}
.batch-result__bar span {
  display: block;
  height: 100%;
  background: var(--color-primary);
}
.batch-result__success {
  color: var(--color-success);
}
ul {
  display: grid;
  gap: var(--space-2);
  padding: 0;
  margin: 0;
  list-style: none;
}
li {
  display: flex;
  gap: var(--space-3);
  align-items: center;
  justify-content: space-between;
  padding: var(--space-3);
  background: var(--color-background);
  border-radius: var(--radius-control);
}
li div {
  display: grid;
  gap: var(--space-1);
}
li code,
li > span {
  color: var(--color-text-muted);
  font-size: 0.8rem;
}
button {
  justify-self: start;
}
</style>
