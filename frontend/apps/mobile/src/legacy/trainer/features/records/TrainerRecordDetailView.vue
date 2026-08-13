<script setup lang="ts">
import { computed } from 'vue';
import ClassRecordDetailContent, {
  type ClassRecordDetailPresentation,
} from './ClassRecordDetailContent.vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { MediaFileItem } from '@mobile-ui/MediaFilePicker.vue';
import { findOrFirst } from '@mobile-ui/collection';
import type { TrainerRecord } from '../../model';

const props = defineProps<{
  recordId: number;
  records: TrainerRecord[];
  savedRecord: TrainerRecord | null;
  media: MediaFileItem[];
  editable: boolean;
}>();
const emit = defineEmits<{
  back: [];
  edit: [];
}>();
const record = computed(() => {
  if (props.savedRecord?.id === props.recordId) return props.savedRecord;
  return findOrFirst(props.records, (item) => item.id === props.recordId, 'CLASS_RECORD');
});
const normalized = computed<ClassRecordDetailPresentation>(() => ({
  title: record.value.theme ?? record.value.name,
  date: `${record.value.date} ${record.value.time}`.trim(),
  trainerName: '当前授课教练',
  durationLabel: `${record.value.room} · ${record.value.students} 位学员`,
  ratingLabel:
    record.value.completionRating === undefined || record.value.completionRating === null
      ? '暂未评分'
      : `${record.value.completionRating} / 5`,
  notes: record.value.performance ?? '',
  nextFocus: record.value.nextFocus ?? record.value.suggestion ?? '',
  homework: record.value.homework ?? '',
  media: props.media.map((item) => ({
    src: item.src,
    alt: item.name,
    kind: item.kind,
    caption: item.kind === 'video' ? '课堂视频记录' : '课堂图片记录',
  })),
}));
</script>

<template>
  <MobileTopBar
    title="教学记录详情"
    :action="editable ? '编辑' : undefined"
    @back="emit('back')"
    @action="editable && emit('edit')"
  />
  <div class="app-scroll trainer-record-detail-scroll">
    <ClassRecordDetailContent :record="normalized" />
  </div>
</template>
