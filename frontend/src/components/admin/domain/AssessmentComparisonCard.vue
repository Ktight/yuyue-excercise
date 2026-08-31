<script setup lang="ts">
import { computed } from 'vue'
import type { Assessment } from '@/api/modules/members'
const props=defineProps<{items:Assessment[]}>()
const ordered=computed(()=>[...props.items].sort((a,b)=>a.assess_date.localeCompare(b.assess_date))),initial=computed(()=>ordered.value[0]),latest=computed(()=>ordered.value.at(-1))
function value(field:'height'|'weight'|'flexibility_score'|'core_strength_score'){const first=initial.value?.[field],last=latest.value?.[field];return first==null||last==null?'数据不足':`${first} → ${last}`}
</script>
<template><section class="assessment-comparison"><header><strong>初始与最新评估对比</strong><small v-if="initial&&latest">{{initial.assess_date}} → {{latest.assess_date}}</small></header><div><span>身高 <b>{{value('height')}}</b></span><span>体重 <b>{{value('weight')}}</b></span><span>柔韧 <b>{{value('flexibility_score')}}</b></span><span>核心力量 <b>{{value('core_strength_score')}}</b></span></div><p>仅比较真实存在的同口径数值，不生成医学或健康结论。</p></section></template>
<style scoped>.assessment-comparison{padding:18px;border:1px solid #dce8ff;border-radius:16px;background:#f7faff}.assessment-comparison header{display:flex;justify-content:space-between;gap:12px}.assessment-comparison div{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:12px}.assessment-comparison span{display:grid;gap:3px;padding:10px;border-radius:10px;background:#fff;color:#737b89;font-size:12px}.assessment-comparison b{color:#1a1d23;font-size:15px}.assessment-comparison p{margin:10px 0 0;color:#737b89;font-size:12px}@media(max-width:680px){.assessment-comparison div{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
