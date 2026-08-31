<script setup lang="ts">
defineProps<{ modelValue: number; disabled?: boolean; conflict?: string; readonly?: boolean }>()
defineEmits<{ 'update:modelValue':[value:number] }>()
</script>
<template><label class="capacity-field"><span>教室容量</span><input :value="modelValue" type="number" min="1" step="1" :disabled="disabled||readonly" required @input="$emit('update:modelValue', Number(($event.target as HTMLInputElement).value))"><small>正整数；不得低于该教室已有未结束场次容量。</small><strong v-if="conflict" role="alert">{{conflict}}</strong></label></template>
<style scoped>.capacity-field{display:grid;gap:6px}.capacity-field small{color:#737b89}.capacity-field strong{padding:8px;border-radius:8px;color:#9c4938;background:#fff0ec;font-weight:500}</style>
