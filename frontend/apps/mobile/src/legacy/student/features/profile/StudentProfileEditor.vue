<script setup lang="ts">
import { PhArrowLeft, PhCamera, PhCaretRight } from '@phosphor-icons/vue';
import { reactive, ref } from 'vue';
import type { StudentProfileCard } from './profile.types';

const props = defineProps<{ card: StudentProfileCard; saving: boolean }>();
const emit = defineEmits<{ back: []; save: [card: StudentProfileCard] }>();
const draft = reactive<StudentProfileCard>({ ...props.card });
const avatarInput = ref<InstanceType<typeof globalThis.HTMLInputElement> | null>(null);
const coverInput = ref<InstanceType<typeof globalThis.HTMLInputElement> | null>(null);
const error = ref('');

function selectFile(event: globalThis.Event, target: 'avatarUrl' | 'coverUrl') {
  const input = event.target as InstanceType<typeof globalThis.HTMLInputElement>;
  const file = input.files?.[0];
  error.value = '';
  if (!file) return;
  if (!file.type.startsWith('image/')) {
    error.value = '请选择图片文件';
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    error.value = '图片不能超过 5MB';
    return;
  }
  const reader = new globalThis.FileReader();
  reader.onload = () => {
    if (typeof reader.result === 'string') draft[target] = reader.result;
  };
  reader.readAsDataURL(file);
}

function submit() {
  if (!draft.nickname.trim()) {
    error.value = '昵称不能为空';
    return;
  }
  if (draft.bio.length > 80) {
    error.value = '简介不能超过 80 个字';
    return;
  }
  emit('save', {
    ...draft,
    nickname: draft.nickname.trim(),
    city: draft.city.trim() || '未设置城市',
  });
}
</script>

<template>
  <section class="student-profile-editor">
    <header class="student-profile-page-header">
      <button type="button" aria-label="返回" @click="emit('back')">
        <PhArrowLeft :size="24" />
      </button>
      <h1>编辑主页</h1>
      <button class="student-profile-save-link" type="button" :disabled="saving" @click="submit">
        {{ saving ? '保存中' : '保存' }}
      </button>
    </header>

    <p class="student-profile-section-label">基本信息</p>
    <div class="student-profile-editor-list">
      <button type="button" @click="avatarInput?.click()">
        <span>更换头像</span>
        <img :src="draft.avatarUrl" alt="" /><PhCaretRight :size="19" />
      </button>
      <label
        ><span>昵称</span><input v-model="draft.nickname" maxlength="24" /><PhCaretRight :size="19"
      /></label>
      <label class="is-textarea"
        ><span>简介</span><textarea v-model="draft.bio" maxlength="80" /><small
          >{{ draft.bio.length }}/80</small
        ></label
      >
      <label
        ><span>所在城市</span><input v-model="draft.city" maxlength="30" /><PhCaretRight :size="19"
      /></label>
    </div>

    <p class="student-profile-section-label">主页个性化</p>
    <div class="student-profile-editor-list">
      <button type="button" @click="coverInput?.click()">
        <span>背景图</span>
        <img class="is-cover" :src="draft.coverUrl" alt="" /><PhCaretRight :size="19" />
      </button>
      <label class="is-switch"
        ><span>展示成就</span><input v-model="draft.showAchievements" type="checkbox"
      /></label>
      <label class="is-switch"
        ><span>展示运动数据</span><input v-model="draft.showData" type="checkbox"
      /></label>
    </div>

    <input
      ref="avatarInput"
      class="student-profile-file-input"
      type="file"
      accept="image/*"
      @change="selectFile($event, 'avatarUrl')"
    />
    <input
      ref="coverInput"
      class="student-profile-file-input"
      type="file"
      accept="image/*"
      @change="selectFile($event, 'coverUrl')"
    />
    <p v-if="error" class="student-profile-error" role="alert">{{ error }}</p>
    <p class="student-profile-local-note">
      <PhCamera :size="16" />
      昵称会同步到账号；简介、城市、头像预览和主页装饰保存在当前设备。头像文件上传接口交付后再同步头像。
    </p>
  </section>
</template>
