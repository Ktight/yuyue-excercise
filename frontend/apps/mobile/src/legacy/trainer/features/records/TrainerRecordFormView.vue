<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import MediaFilePicker, { type MediaFileItem } from '@mobile-ui/MediaFilePicker.vue';
import { findOrFirst } from '@mobile-ui/collection';
import type { TrainerRecord } from '../../model';
import { buildTrainingRecordPayload } from '../../recordWorkflow';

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
const actionTeaching = ref('');
const exerciseRationale = ref('');
const dietGuidance = ref('');
const completionNotes = ref('');
const followUpAdvice = ref('');
const validationMessage = ref('');

watch(
  record,
  (value) => {
    actionTeaching.value = value.theme ?? '';
    exerciseRationale.value = value.homework ?? '';
    dietGuidance.value = value.dietGuidance ?? '';
    completionNotes.value = value.performance ?? '';
    followUpAdvice.value = value.nextFocus ?? value.suggestion ?? '';
    validationMessage.value = '';
  },
  { immediate: true },
);

function save() {
  let payload;
  try {
    payload = buildTrainingRecordPayload({
      actionTeaching: actionTeaching.value,
      exerciseRationale: exerciseRationale.value,
      dietGuidance: dietGuidance.value,
      completionNotes: completionNotes.value,
      followUpAdvice: followUpAdvice.value,
    });
    validationMessage.value = '';
  } catch (error) {
    validationMessage.value = error instanceof Error ? error.message : '请检查教学记录内容';
    return;
  }
  const next: TrainerRecord = {
    ...record.value,
    theme: payload.action_teaching,
    homework: payload.exercise_rationale,
    dietGuidance: payload.diet_guidance,
    performance: payload.completion_notes,
    suggestion: payload.follow_up_advice,
    nextFocus: payload.follow_up_advice,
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
      <span>动作教学</span>
      <textarea
        v-model="actionTeaching"
        maxlength="2000"
        placeholder="记录本节课教授的动作、顺序和要点"
      />
    </label>
    <label class="mobile-field"
      ><span>练习原理</span
      ><textarea
        v-model="exerciseRationale"
        maxlength="2000"
        placeholder="说明动作目的、发力方式与练习依据"
      />
    </label>
    <label class="mobile-field"
      ><span>饮食指导</span
      ><textarea v-model="dietGuidance" maxlength="2000" placeholder="可选填写饮食建议" />
    </label>
    <label class="mobile-field"
      ><span>完成情况</span
      ><textarea
        v-model="completionNotes"
        maxlength="2000"
        placeholder="记录课程完成情况和课堂观察"
      />
    </label>
    <label class="mobile-field"
      ><span>后续建议</span
      ><textarea
        v-model="followUpAdvice"
        maxlength="2000"
        placeholder="记录下节课重点和课后注意事项"
      />
    </label>
    <p class="pending-inline-note">动作教学、练习原理、饮食指导至少填写一项。</p>
    <p v-if="validationMessage" class="save-success is-error">{{ validationMessage }}</p>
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
