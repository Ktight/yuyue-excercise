<script setup lang="ts">
withDefaults(
  defineProps<{
    printAvailable?: boolean;
    exportAvailable?: boolean;
    shareAvailable?: boolean;
    busy?: boolean;
  }>(),
  {
    printAvailable: true,
    exportAvailable: false,
    shareAvailable: false,
    busy: false,
  },
);
defineEmits<{ print: []; export: []; share: [] }>();
</script>

<template>
  <section class="report-delivery" aria-label="报告交付">
    <div>
      <strong>打印或保存 PDF</strong>
      <small>使用浏览器打印能力保存当前报告。</small>
      <button type="button" :disabled="busy || !printAvailable" @click="$emit('print')">
        打印 / 保存 PDF
      </button>
    </div>
    <div :class="{ 'report-delivery__pending': !exportAvailable }">
      <strong>后台导出</strong>
      <small>{{ exportAvailable ? '生成可下载的报告文件。' : '等待正式导出任务契约。' }}</small>
      <button type="button" :disabled="busy || !exportAvailable" @click="$emit('export')">
        {{ exportAvailable ? '创建导出任务' : '尚未开放' }}
      </button>
    </div>
    <div :class="{ 'report-delivery__pending': !shareAvailable }">
      <strong>安全分享</strong>
      <small>{{
        shareAvailable ? '创建有期限的分享链接。' : '等待分享权限与链接生命周期契约。'
      }}</small>
      <button type="button" :disabled="busy || !shareAvailable" @click="$emit('share')">
        {{ shareAvailable ? '创建分享链接' : '尚未开放' }}
      </button>
    </div>
  </section>
</template>

<style scoped>
.report-delivery {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
  margin-top: var(--space-5);
}
.report-delivery > div {
  display: grid;
  gap: var(--space-2);
  align-content: start;
  padding: var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
.report-delivery small {
  min-height: 2.5em;
  color: var(--color-text-muted);
}
.report-delivery button {
  justify-self: start;
}
.report-delivery__pending {
  background: color-mix(in srgb, var(--color-border) 22%, white) !important;
}
@media (max-width: 760px) {
  .report-delivery {
    grid-template-columns: 1fr;
  }
  .report-delivery small {
    min-height: auto;
  }
}
</style>
