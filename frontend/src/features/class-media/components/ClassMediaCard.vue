<script setup lang="ts">
import { ref, watch } from 'vue';
import type { ClassMedia, ClassMediaUpdateInput } from '@/features/class-media/model';

const props = withDefaults(
  defineProps<{ item: ClassMedia; readonly?: boolean; busy?: boolean }>(),
  {
    readonly: false,
    busy: false,
  },
);
const emit = defineEmits<{ save: [number, ClassMediaUpdateInput]; remove: [number] }>();
const editing = ref(false);
const caption = ref(props.item.caption);
const sortOrder = ref(props.item.sortOrder);

watch(
  () => props.item,
  (item) => {
    caption.value = item.caption;
    sortOrder.value = item.sortOrder;
  },
);

function cancel() {
  caption.value = props.item.caption;
  sortOrder.value = props.item.sortOrder;
  editing.value = false;
}

function save() {
  emit('save', props.item.id, {
    caption: caption.value.trim(),
    sortOrder: Math.max(0, sortOrder.value),
  });
  editing.value = false;
}
</script>

<template>
  <article class="media-card">
    <div class="media-card__preview">
      <img
        v-if="item.mediaType === 'image'"
        :src="item.thumbnailUrl || item.fileUrl"
        :alt="item.caption || '课堂图片'"
      />
      <video
        v-else
        :src="item.fileUrl"
        :poster="item.thumbnailUrl || undefined"
        controls
        preload="metadata"
      >
        当前浏览器不支持视频播放。
      </video>
      <span>{{ item.mediaType === 'image' ? '图片' : '视频' }}</span>
    </div>
    <form v-if="editing" @submit.prevent="save">
      <label>说明<input v-model="caption" maxlength="255" /></label>
      <label>展示顺序<input v-model.number="sortOrder" type="number" min="0" /></label>
      <div class="media-card__actions">
        <button type="submit" :disabled="busy">保存</button>
        <button type="button" :disabled="busy" @click="cancel">取消</button>
      </div>
    </form>
    <template v-else>
      <div class="media-card__content">
        <strong>{{ item.caption || '未填写说明' }}</strong>
        <small>展示顺序 {{ item.sortOrder }}</small>
      </div>
      <div v-if="!readonly" class="media-card__actions">
        <button type="button" :disabled="busy" @click="editing = true">编辑</button>
        <button
          type="button"
          class="media-card__danger"
          :disabled="busy"
          @click="emit('remove', item.id)"
        >
          移除
        </button>
      </div>
    </template>
  </article>
</template>

<style scoped>
.media-card {
  overflow: hidden;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
.media-card__preview {
  position: relative;
  aspect-ratio: 16/10;
  background: #171717;
}
.media-card__preview img,
.media-card__preview video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.media-card__preview span {
  position: absolute;
  top: var(--space-2);
  left: var(--space-2);
  padding: 3px 8px;
  color: white;
  background: rgb(0 0 0 / 62%);
  border-radius: 999px;
  font-size: 0.75rem;
}
.media-card__content,
form {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-3);
}
.media-card__content small {
  color: var(--color-text-muted);
}
label {
  display: grid;
  gap: var(--space-1);
}
input {
  padding: var(--space-2);
}
.media-card__actions {
  display: flex;
  gap: var(--space-2);
  padding: 0 var(--space-3) var(--space-3);
}
form .media-card__actions {
  padding: 0;
}
.media-card__danger {
  color: var(--color-danger);
}
</style>
