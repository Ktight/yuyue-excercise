<script setup lang="ts">
import { PhClock, PhPlus } from '@phosphor-icons/vue'
defineProps<{ title: string; subtitle: string; createLabel?: string }>()
defineEmits<{ create: [] }>()
const today = new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric', weekday: 'short' }).format(new Date())
</script>

<template>
  <header class="workspace-header">
    <Transition name="header-copy" mode="out-in">
      <div :key="`${title}:${subtitle}`"><p class="eyebrow">NEWYOGA · 管理后台</p><h1>{{ title }}</h1><p class="page-subtitle">{{ subtitle }}</p></div>
    </Transition>
    <div class="header-actions">
      <span class="today-chip"><PhClock :size="16" />{{ today }}</span>
      <button v-if="createLabel" class="primary-button" @click="$emit('create')"><PhPlus :size="17" weight="bold" />{{ createLabel }}</button>
    </div>
  </header>
</template>
