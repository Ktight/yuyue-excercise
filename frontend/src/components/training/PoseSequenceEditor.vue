<script setup lang="ts">
import { computed, inject, ref, type Ref } from 'vue'
import type { PoseSequence } from '@/api/modules/training'

const model = defineModel<PoseSequence>({ required:true })
const props = withDefaults(defineProps<{ disabled?:boolean }>(), { disabled:false })
const inheritedDisabled = inject<Ref<boolean>>('pose-editor-disabled',ref(false))
const disabled = computed(()=>props.disabled||inheritedDisabled.value)
const groups = [['warmup','热身'],['main','主体'],['cooldown','放松']] as const
function add(group:keyof PoseSequence) { if(!disabled.value)model.value[group].push({name:'',duration:5,notes:'',variations:'',assists:''}) }
function remove(group:keyof PoseSequence,index:number) { if(!disabled.value)model.value[group].splice(index,1) }
</script>

<template><div class="pose-editor">
  <section v-for="([key,label]) in groups" :key="key" class="pose-group">
    <header><strong>{{ label }}</strong><button type="button" :data-testid="`add-${key}`" :disabled="disabled" @click="add(key)">添加体式</button></header>
    <p v-if="!model[key].length" class="muted">暂无体式</p>
    <div v-for="(pose,index) in model[key]" :key="index" class="pose-row">
      <label>名称<input v-model="pose.name" :disabled="disabled" required></label><label>分钟<input v-model.number="pose.duration" type="number" min="0.1" step="0.5" :disabled="disabled" required></label>
      <label>备注<input v-model="pose.notes" :disabled="disabled"></label><label>变体<input v-model="pose.variations" :disabled="disabled"></label><label>辅具<input v-model="pose.assists" :disabled="disabled"></label>
      <button type="button" class="danger" :disabled="disabled" @click="remove(key,index)">移除</button>
    </div>
  </section>
</div></template>

<style scoped>.pose-editor,.pose-group{display:grid;gap:10px}.pose-group{padding:12px;border:1px solid #e2e9e4;border-radius:12px}.pose-group header{display:flex;justify-content:space-between;align-items:center}.pose-row{display:grid;grid-template-columns:1.2fr .6fr 1fr 1fr 1fr auto;gap:8px;align-items:end}.pose-row label{display:grid;gap:4px;font-size:12px}.pose-row input{min-height:38px;border:1px solid #d8e0da;border-radius:8px;padding:0 8px}.muted{color:#7b8880}.danger{color:#a53e3e}@media(max-width:700px){.pose-row{grid-template-columns:1fr 90px}.pose-row label:nth-of-type(n+3){grid-column:1/-1}}</style>
