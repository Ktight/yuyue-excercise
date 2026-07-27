<script setup lang="ts">
import { ref } from 'vue';
import { AppError, AppLoading, AppPage } from '@/app/components';
import { previewStageReport } from '../api';
import { ReportDeliveryPanel, ReportPreview, ReportRangeForm } from '../components';
import { printStageReport } from '../services/report-exporter';
import type { ReportRequest, StageReport } from '../model';
const report = ref<StageReport | null>(null),
  loading = ref(false),
  error = ref('');
async function generate(input: ReportRequest) {
  loading.value = true;
  error.value = '';
  try {
    report.value = await previewStageReport(input);
  } catch {
    error.value = '报告生成失败';
  } finally {
    loading.value = false;
  }
}
</script>
<template>
  <AppPage title="阶段报告">
    <ReportRangeForm :on-submit="generate" />
    <AppLoading v-if="loading" />
    <AppError v-else-if="error" :message="error" />
    <template v-else-if="report">
      <ReportPreview :report="report" />
      <ReportDeliveryPanel @print="printStageReport" />
    </template>
  </AppPage>
</template>
