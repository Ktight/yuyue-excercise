<script setup lang="ts">
import { computed } from 'vue'
import type { UserRole } from '@/api/modules/auth'
import { useAuthStore } from '@/stores/auth'

const props = withDefaults(defineProps<{ roles: UserRole[]; allowed?: boolean; disabledReason?: string }>(), { allowed: true, disabledReason: '' })
const auth = useAuthStore()
const visible = computed(() => Boolean(auth.user && props.roles.includes(auth.user.role)))
</script>

<template>
  <span v-if="visible" class="role-action" :title="!allowed ? disabledReason : undefined">
    <slot :disabled="!allowed" />
    <small v-if="!allowed && disabledReason">{{ disabledReason }}</small>
  </span>
</template>

<style scoped>
.role-action { display:inline-grid; gap:4px; }
small { color:var(--color-text-secondary); font-size:12px; }
</style>
