<script setup lang="ts">
import { PhCalendarBlank, PhChartBar, PhClipboardText, PhHouse, PhNotebook, PhUser, PhUsersThree } from '@phosphor-icons/vue';
import { computed, type Component } from 'vue';
export interface MobileNavItem { key: string; label: string }
const props = defineProps<{ items: MobileNavItem[]; active: string }>();
const emit = defineEmits<{ select: [key: string] }>();
const icons: Record<string, Component> = { home: PhHouse, courses: PhCalendarBlank, schedule: PhNotebook, members: PhUsersThree, records: PhClipboardText, data: PhChartBar, plan: PhNotebook, profile: PhUser };
const resolvedItems = computed(() => props.items.map((item) => ({ ...item, icon: icons[item.key] ?? PhNotebook })));
</script>

<template>
  <nav class="bottom-nav" aria-label="移动端主导航" :style="{ '--nav-count': resolvedItems.length }">
    <button v-for="item in resolvedItems" :key="item.key" type="button" :class="{ 'is-active': active === item.key }" :aria-current="active === item.key ? 'page' : undefined" @click="emit('select', item.key)">
      <component :is="item.icon" :size="21" :weight="active === item.key ? 'fill' : 'regular'" />
      <span>{{ item.label }}</span>
    </button>
  </nav>
</template>
