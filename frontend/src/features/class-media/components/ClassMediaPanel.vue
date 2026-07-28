<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { AppFileDropzone, AppUploadQueue, confirmAction } from '@/app/components';
import { getErrorMessage } from '@/shared/api';
import {
  attachClassMedia,
  deleteClassMedia,
  fetchClassMedia,
  updateClassMedia,
  uploadClassMedia,
} from '@/features/class-media/api';
import ClassMediaGallery from './ClassMediaGallery.vue';
import {
  CLASS_MEDIA_ACCEPT,
  formatMediaFileSize,
  validateClassMediaFile,
  type ClassMedia,
  type ClassMediaUpdateInput,
  type MediaUploadQueueItem,
} from '@/features/class-media/model';

const props = defineProps<{ recordId: number; readonly?: boolean }>();
const items = ref<ClassMedia[]>([]);
const queue = ref<MediaUploadQueueItem[]>([]);
const error = ref('');
const busy = ref(false);
const caption = ref('');

async function load() {
  error.value = '';
  try {
    items.value = await fetchClassMedia(props.recordId);
  } catch (cause) {
    error.value = getErrorMessage(cause, '课堂媒体加载失败');
  }
}

function createQueueItem(file: globalThis.File, kind: 'image' | 'video'): MediaUploadQueueItem {
  return {
    id: `${Date.now()}-${globalThis.crypto.randomUUID()}`,
    file,
    kind,
    previewUrl: globalThis.URL.createObjectURL(file),
    status: 'queued',
    error: '',
  };
}

async function select(files: globalThis.File[]) {
  const accepted: MediaUploadQueueItem[] = [];
  const rejected: string[] = [];

  for (const file of files) {
    const validation = validateClassMediaFile(file);
    if (!validation.valid || !validation.kind) {
      rejected.push(validation.message ?? `${file.name} 无法上传`);
      continue;
    }
    accepted.push(createQueueItem(file, validation.kind));
  }

  queue.value.push(...accepted);
  error.value = rejected.join('；');
  if (accepted.length) await uploadQueued(accepted.map((item) => item.id));
}

async function uploadQueued(ids: string[]) {
  busy.value = true;
  try {
    for (const id of ids) {
      const queued = queue.value.find((item) => item.id === id);
      if (!queued) continue;
      queued.status = 'uploading';
      queued.error = '';
      try {
        const uploaded = await uploadClassMedia(queued.file, queued.kind);
        await attachClassMedia(props.recordId, {
          mediaType: queued.kind,
          fileUrl: uploaded.fileUrl,
          thumbnailUrl: uploaded.thumbnailUrl,
          caption: caption.value.trim(),
          sortOrder: items.value.length,
        });
        queued.status = 'attached';
      } catch (cause) {
        queued.status = 'failed';
        queued.error = getErrorMessage(cause, '上传失败，请重试');
      }
    }
    caption.value = '';
    await load();
    globalThis.setTimeout(() => {
      for (const queued of queue.value.filter((item) => item.status === 'attached')) {
        globalThis.URL.revokeObjectURL(queued.previewUrl);
      }
      queue.value = queue.value.filter((item) => item.status !== 'attached');
    }, 1200);
  } finally {
    busy.value = false;
  }
}

async function retry(id: string) {
  await uploadQueued([id]);
}

function removeFromQueue(id: string) {
  const queued = queue.value.find((item) => item.id === id);
  if (queued) globalThis.URL.revokeObjectURL(queued.previewUrl);
  queue.value = queue.value.filter((item) => item.id !== id);
}

async function save(id: number, value: ClassMediaUpdateInput) {
  busy.value = true;
  error.value = '';
  try {
    await updateClassMedia(props.recordId, id, value);
    await load();
  } catch (cause) {
    error.value = getErrorMessage(cause, '媒体信息保存失败');
  } finally {
    busy.value = false;
  }
}

async function remove(id: number) {
  if (
    !(await confirmAction({
      title: '移除课堂媒体',
      message: '移除后该媒体将不再显示在课堂记录中。已上传文件的存储清理由服务端策略处理。',
      confirmText: '确认移除',
      danger: true,
    }))
  )
    return;

  busy.value = true;
  error.value = '';
  try {
    await deleteClassMedia(props.recordId, id);
    await load();
  } catch (cause) {
    error.value = getErrorMessage(cause, '媒体移除失败');
  } finally {
    busy.value = false;
  }
}

onMounted(load);
onBeforeUnmount(() => {
  for (const item of queue.value) globalThis.URL.revokeObjectURL(item.previewUrl);
});
</script>

<template>
  <section class="class-media">
    <header class="class-media__header">
      <div>
        <p class="class-media__eyebrow">CLASS MEDIA</p>
        <h2>课堂图片与视频</h2>
        <p>记录体式、动作细节和训练过程，帮助学员进行课后复盘。</p>
      </div>
      <span>{{ items.length }} 项媒体</span>
    </header>

    <p v-if="error" class="class-media__error" role="alert">{{ error }}</p>

    <div v-if="!readonly" class="class-media__upload">
      <label>
        本次上传说明（选填）
        <input
          v-model="caption"
          maxlength="255"
          placeholder="例如：战士二式髋部调整"
          :disabled="busy"
        />
      </label>
      <AppFileDropzone
        :accept="CLASS_MEDIA_ACCEPT"
        title="添加图片或视频"
        :disabled="busy"
        @select="select"
      >
        <template #rules>JPG、PNG、WebP、MP4、WebM，单个文件不超过 10MB</template>
      </AppFileDropzone>
      <AppUploadQueue
        :items="queue"
        :format-size="formatMediaFileSize"
        @retry="retry"
        @remove="removeFromQueue"
      />
    </div>

    <ClassMediaGallery
      :items="items"
      :readonly="readonly"
      :busy="busy"
      @save="save"
      @remove="remove"
    />
  </section>
</template>

<style scoped>
.class-media {
  display: grid;
  gap: var(--space-5);
  margin-top: var(--space-6);
  padding-top: var(--space-6);
  border-top: 1px solid var(--color-border);
}
.class-media__header {
  display: flex;
  gap: var(--space-4);
  align-items: flex-start;
  justify-content: space-between;
}
.class-media__header h2,
.class-media__header p {
  margin: 0;
}
.class-media__header h2 {
  margin-bottom: var(--space-2);
}
.class-media__header > span {
  flex: 0 0 auto;
  padding: var(--space-2) var(--space-3);
  color: var(--color-primary);
  background: color-mix(in srgb, var(--color-primary) 8%, white);
  border-radius: 999px;
}
.class-media__eyebrow {
  margin-bottom: var(--space-2) !important;
  color: var(--color-primary);
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.12em;
}
.class-media__upload {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-4);
  background: color-mix(in srgb, var(--color-border) 16%, transparent);
  border-radius: var(--radius-card);
}
.class-media__upload > label {
  display: grid;
  max-width: 560px;
  gap: var(--space-2);
}
.class-media__upload input {
  padding: var(--space-3);
}
.class-media__error {
  margin: 0;
  padding: var(--space-3);
  color: var(--color-danger);
  background: color-mix(in srgb, var(--color-danger) 8%, white);
  border-radius: var(--radius-control);
}
@media (max-width: 640px) {
  .class-media__header {
    display: grid;
  }
}
</style>
