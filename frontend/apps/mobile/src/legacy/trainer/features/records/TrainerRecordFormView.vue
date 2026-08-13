<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import MediaFilePicker, { type MediaFileItem } from '@mobile-ui/MediaFilePicker.vue';
import { findOrFirst } from '@mobile-ui/collection';
import type { TrainerRecord } from '../../model';

const props = defineProps<{
  recordId: number;
  records: TrainerRecord[];
  media: MediaFileItem[];
  saveState: 'idle' | 'saving' | 'saved' | 'error';
}>();
const emit = defineEmits<{
  back: [];
  save: [record: TrainerRecord, media: MediaFileItem[]];
  'update:media': [media: MediaFileItem[]];
}>();
const record = computed(() =>
  findOrFirst(props.records, (item) => item.id === props.recordId, 'CLASS_RECORD'),
);
const theme = ref('');
const completionRating = ref<number | null>(4);
const performance = ref('学员整体状态良好，课程目标基本完成。');
const suggestion = ref('建议学员保持日常练习，下节课继续观察动作控制。');
const homework = ref('');
const dietGuidance = ref('');
const improvementTags = ref('');

watch(
  record,
  (value) => {
    theme.value = value.theme ?? value.name.split(' · ')[0] ?? '';
    completionRating.value = value.completionRating ?? 4;
    performance.value = value.performance ?? '学员整体状态良好，课程目标基本完成。';
    suggestion.value =
      value.nextFocus ?? value.suggestion ?? '建议学员保持日常练习，下节课继续观察动作控制。';
    homework.value = value.homework ?? '';
    dietGuidance.value = value.dietGuidance ?? '';
    improvementTags.value = (value.improvementTags ?? []).join('、');
  },
  { immediate: true },
);

function save() {
  const next: TrainerRecord = {
    ...record.value,
    theme: theme.value.trim(),
    completionRating: completionRating.value,
    performance: performance.value,
    suggestion: suggestion.value,
    nextFocus: suggestion.value,
    homework: homework.value,
    dietGuidance: dietGuidance.value,
    improvementTags: improvementTags.value
      .split(/[、,，]/)
      .map((item) => item.trim())
      .filter(Boolean),
    status: '已完成',
    tone: 'done',
  };
  emit('save', next, props.media);
}
</script>

<template>
  <MobileTopBar title="填写教学记录" @back="emit('back')" />
  <div class="app-scroll form-scroll">
    <section class="form-course-summary">
      <small>{{ record.date }} {{ record.time }} · {{ record.room }}</small>
      <strong>{{ record.name }}</strong
      ><span>{{ record.students }} 位学员</span>
    </section>
    <label class="mobile-field">
      <span>课程主题</span>
      <input v-model="theme" maxlength="200" />
    </label>
    <label class="mobile-field">
      <span>完成评分</span>
      <select v-model="completionRating">
        <option :value="null">暂不评分</option>
        <option v-for="score in [1, 2, 3, 4, 5]" :key="score" :value="score">
          {{ score }} / 5
        </option>
      </select>
    </label>
    <label class="mobile-field"><span>课堂表现</span><textarea v-model="performance" /></label>
    <label class="mobile-field"><span>后续建议</span><textarea v-model="suggestion" /></label>
    <label class="mobile-field"><span>课后练习</span><textarea v-model="homework" /></label>
    <label class="mobile-field"><span>饮食建议</span><textarea v-model="dietGuidance" /></label>
    <label class="mobile-field">
      <span>改进标签</span>
      <input v-model="improvementTags" placeholder="多个标签使用顿号分隔" />
    </label>
    <MediaFilePicker
      :model-value="media"
      description="用于保存课堂状态、动作示范和教学复盘"
      @update:model-value="emit('update:media', $event)"
    />
    <div v-if="saveState !== 'idle'" class="save-success">
      {{
        saveState === 'saving'
          ? '正在保存教学记录…'
          : saveState === 'error'
            ? '保存失败，请检查内容或网络后重试。'
            : '教学记录已保存并完成。'
      }}
    </div>
  </div>
  <div class="single-sticky-action">
    <button type="button" :disabled="saveState === 'saving'" @click="save">
      {{ saveState === 'saved' ? '已保存' : '保存教学记录' }}
    </button>
  </div>
</template>
