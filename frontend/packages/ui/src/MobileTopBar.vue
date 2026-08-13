<script setup lang="ts">
import { PhCaretLeft, PhDotsThree } from '@phosphor-icons/vue';
import { ref } from 'vue';
defineProps<{ title: string; action?: string; canGoBack?: boolean }>();
const emit = defineEmits<{ back: []; action: [] }>();
const menuOpen = ref(false);
function scrollToTop() {
  globalThis.document.querySelector<HTMLElement>('.app-scroll')?.scrollTo({ top: 0, behavior: 'smooth' });
  menuOpen.value = false;
}
</script>

<template>
  <header class="top-bar">
    <button v-if="canGoBack !== false" class="icon-button" type="button" aria-label="返回" @click="emit('back')">
      <PhCaretLeft :size="22" />
    </button>
    <span v-else class="top-bar-spacer" />
    <strong>{{ title }}</strong>
    <div class="top-bar-actions">
      <button v-if="action" class="text-action" type="button" @click="emit('action')">{{ action }}</button>
      <button class="icon-button" type="button" aria-label="更多页面操作" :aria-expanded="menuOpen" @click="menuOpen = !menuOpen">
        <PhDotsThree :size="21" weight="bold" />
      </button>
    </div>
    <div v-if="menuOpen" class="top-bar-menu" role="menu">
      <button type="button" role="menuitem" @click="emit('back'); menuOpen = false">返回上一页</button>
      <button type="button" role="menuitem" @click="scrollToTop">回到顶部</button>
    </div>
  </header>
</template>
