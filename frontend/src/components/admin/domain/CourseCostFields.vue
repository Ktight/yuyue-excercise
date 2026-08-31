<script setup lang="ts">
defineProps<{ countCost:number; storedValueCost:number; disabled?:boolean }>()
defineEmits<{ 'update:countCost':[value:number];'update:storedValueCost':[value:number] }>()
</script>
<template><div class="course-cost-fields"><label>次卡扣次<input :value="countCost" type="number" min="1" step="1" :disabled="disabled" required @input="$emit('update:countCost',Number(($event.target as HTMLInputElement).value))"><small>至少 1 次</small></label><label>储值扣费（人民币分）<input :value="storedValueCost" type="number" min="1" step="1" :disabled="disabled" required @input="$emit('update:storedValueCost',Number(($event.target as HTMLInputElement).value))"><small>至少 1 分，不接受小数元</small></label></div></template>
<style scoped>.course-cost-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.course-cost-fields label{display:grid;gap:6px}.course-cost-fields small{color:#737b89}@media(max-width:520px){.course-cost-fields{grid-template-columns:1fr}}</style>
