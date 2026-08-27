<script setup lang="ts">
import { PhCaretLeft, PhDotsThree } from '@phosphor-icons/vue';
import { ref } from 'vue';

defineProps<{
  title: string;
  action?: string;
}>();

const emit = defineEmits<{
  back: [];
  action: [];
}>();

const menuOpen = ref(false);
const feedback = ref('');

function toggleMenu() {
  feedback.value = '';
  menuOpen.value = !menuOpen.value;
}

function back() {
  menuOpen.value = false;
  emit('back');
}

async function copyLink() {
  try {
    await globalThis.navigator.clipboard.writeText(globalThis.location.href);
    feedback.value = '页面链接已复制';
  } catch {
    feedback.value = '浏览器未允许复制，请使用系统分享';
  }
}

function scrollToTop() {
  document.querySelector<HTMLElement>('.app-scroll')?.scrollTo({ top: 0, behavior: 'smooth' });
  feedback.value = '已回到页面顶部';
}
</script>

<template>
  <header class="top-bar">
    <button class="icon-button" type="button" aria-label="返回" @click="back">
      <PhCaretLeft :size="22" />
    </button>
    <strong>{{ title }}</strong>
    <div class="top-bar-actions">
      <button v-if="action" class="text-action" type="button" @click="emit('action')">
        {{ action }}
      </button>
      <button
        class="icon-button"
        type="button"
        aria-label="更多页面操作"
        :aria-expanded="menuOpen"
        @click="toggleMenu"
      >
        <PhDotsThree :size="21" weight="bold" />
      </button>
    </div>
    <div v-if="menuOpen" class="top-bar-menu" role="menu">
      <button type="button" role="menuitem" @click="back">返回上一页</button>
      <button type="button" role="menuitem" @click="copyLink">复制页面链接</button>
      <button type="button" role="menuitem" @click="scrollToTop">回到页面顶部</button>
      <small v-if="feedback" role="status">{{ feedback }}</small>
    </div>
  </header>
</template>
