<script setup lang="ts">
import { computed, ref } from 'vue';
import type {
  StudentClassRecordDetail,
  StudentFeedback,
  StudentFeedbackCreate,
  StudentFeedbackFeeling,
} from '@api-adapter';
import ClassRecordDetailContent, {
  type ClassRecordDetailPresentation,
} from './ClassRecordDetailContent.vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';

const props = defineProps<{
  record: StudentClassRecordDetail | null;
  loading: boolean;
  error: string;
  feedback: StudentFeedback | null;
  feedbackLoading: boolean;
  feedbackError: string;
}>();
const emit = defineEmits<{
  back: [];
  submitFeedback: [input: StudentFeedbackCreate];
}>();
const feeling = ref<StudentFeedbackFeeling>('moderate');
const improvementNote = ref('');
const comment = ref('');
const feedbackOpen = ref(false);

const normalized = computed<ClassRecordDetailPresentation | null>(() => {
  if (!props.record) return null;
  return {
    title: props.record.theme,
    date: props.record.classDate,
    trainerName: props.record.trainerName,
    sessionLabel: `第 ${props.record.sessionNumber} 次课`,
    ratingLabel:
      props.record.completionRating === null ? '暂未评分' : `${props.record.completionRating} / 5`,
    notes: props.record.trainerNotes,
    nextFocus: props.record.nextFocus,
    homework: props.record.homework,
    media: props.record.media.map((item) => ({
      src: item.url,
      kind: item.type,
      alt: item.caption || `${props.record?.theme}课堂媒体`,
      caption: item.caption,
    })),
  };
});

const feelingLabel: Record<StudentFeedbackFeeling, string> = {
  easy: '轻松',
  moderate: '适中',
  hard: '吃力',
};

function submitFeedback() {
  if (!props.record || props.feedbackLoading) return;
  emit('submitFeedback', {
    classRecordId: props.record.id,
    feeling: feeling.value,
    improvementNote: improvementNote.value.trim(),
    comment: comment.value.trim(),
  });
}
</script>

<template>
  <MobileTopBar title="课堂训练记录" @back="emit('back')" />
  <div class="app-scroll record-detail-scroll">
    <p v-if="loading" class="pending-inline-note">正在加载课堂记录…</p>
    <p v-else-if="error" class="form-error" role="alert">{{ error }}</p>
    <template v-else-if="normalized">
      <ClassRecordDetailContent :record="normalized" />
      <section class="official-feedback-panel">
        <template v-if="feedback">
          <small>我的课后反馈</small>
          <strong>{{ feelingLabel[feedback.feeling] }}</strong>
          <p v-if="feedback.improvementNote">{{ feedback.improvementNote }}</p>
          <p>{{ feedback.comment || '未填写补充说明。' }}</p>
          <span>反馈已提交，依据当前正式契约不可修改。</span>
        </template>
        <div v-else-if="!feedbackOpen" class="feedback-entry">
          <div>
            <strong>训练反馈</strong>
            <span>选填，记录本节课的感受</span>
          </div>
          <button type="button" :disabled="feedbackLoading" @click="feedbackOpen = true">
            {{ feedbackLoading ? '读取中' : '进入' }}
          </button>
        </div>
        <form v-else @submit.prevent="submitFeedback">
          <small>我的课后反馈</small>
          <fieldset>
            <legend>本节课体感</legend>
            <label v-for="(label, value) in feelingLabel" :key="value">
              <input v-model="feeling" type="radio" name="feeling" :value="value" />
              {{ label }}
            </label>
          </fieldset>
          <label>
            改善感受
            <textarea
              v-model="improvementNote"
              maxlength="1000"
              rows="3"
              placeholder="例如：肩颈活动度比课前更顺畅"
            />
          </label>
          <label>
            补充反馈
            <textarea
              v-model="comment"
              maxlength="2000"
              rows="4"
              placeholder="记录本节课的感受或需要教练关注的问题"
            />
          </label>
          <p v-if="feedbackError" class="form-error" role="alert">{{ feedbackError }}</p>
          <p class="feedback-contract-note">当前后端仅支持文字反馈，图片和视频接口尚未交付。</p>
          <div class="feedback-actions">
            <button type="button" class="feedback-cancel-button" @click="feedbackOpen = false">
              暂不填写
            </button>
            <button class="primary-button" type="submit" :disabled="feedbackLoading">
              {{ feedbackLoading ? '提交中…' : '提交课后反馈' }}
            </button>
          </div>
        </form>
      </section>
    </template>
  </div>
</template>
