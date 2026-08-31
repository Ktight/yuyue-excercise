<script setup lang="ts">
import { reactive, ref, watch } from 'vue'

import type { Weekday, WeeklyBusinessHours } from '@/api/modules/companies'

const props = defineProps<{ modelValue: WeeklyBusinessHours; externalError?: string }>()
const emit = defineEmits<{
  'update:modelValue': [value: WeeklyBusinessHours]
  'validity-change': [valid: boolean]
  edit: []
}>()

const days: { key: Weekday; label: string }[] = [
  { key: 'mon', label: '周一' }, { key: 'tue', label: '周二' }, { key: 'wed', label: '周三' },
  { key: 'thu', label: '周四' }, { key: 'fri', label: '周五' }, { key: 'sat', label: '周六' },
  { key: 'sun', label: '周日' },
]
const draft = reactive<WeeklyBusinessHours>({ mon: [], tue: [], wed: [], thu: [], fri: [], sat: [], sun: [] })
const errors = reactive<Partial<Record<Weekday, string>>>({})
const valid = ref(true)
let syncing = false

function clone(value: WeeklyBusinessHours): WeeklyBusinessHours {
  return Object.fromEntries(days.map(({ key }) => [key, (value[key] ?? []).map(item => ({ start:item.start, end:item.end }))])) as WeeklyBusinessHours
}

function validateDay(day: Weekday) {
  const intervals = draft[day]
  const timePattern = /^(?:[01]\d|2[0-3]):[0-5]\d$/
  if (intervals.some(item => !item.start || !item.end)) return '请完整填写开始和结束时间'
  if (intervals.some(item => !timePattern.test(item.start) || !timePattern.test(item.end))) return '请选择有效的 24 小时时间'
  if (intervals.some(item => item.start >= item.end)) return '结束时间必须晚于开始时间，不能跨日'
  for (let index=1; index<intervals.length; index += 1) {
    if (intervals[index - 1].start > intervals[index].start) return '时间段必须按开始时间排序'
    if (intervals[index - 1].end > intervals[index].start) return '同一天的营业时段不能重叠'
  }
  return ''
}

function validate(shouldEmit = true) {
  for (const { key } of days) {
    const message = validateDay(key)
    if (message) errors[key] = message
    else delete errors[key]
  }
  valid.value = Object.keys(errors).length === 0
  emit('validity-change', valid.value)
  if (valid.value && shouldEmit) emit('update:modelValue', clone(draft))
  return valid.value
}

function changed() {
  if (syncing) return
  emit('edit')
  validate()
}

function addInterval(day: Weekday) { draft[day].push({ start:'', end:'' }); changed() }
function removeInterval(day: Weekday, index: number) { draft[day].splice(index, 1); changed() }

watch(() => props.modelValue, (value) => {
  syncing = true
  const next = clone(value)
  for (const { key } of days) draft[key].splice(0, draft[key].length, ...next[key])
  validate(false)
  syncing = false
}, { immediate:true, deep:true })

defineExpose({ isValid: () => validate(false) })
</script>

<template>
  <fieldset class="weekly-hours" :aria-invalid="!valid || Boolean(externalError)">
    <legend>每周营业时间</legend>
    <p class="hint">休息日不添加时段；每段都在同一天内，按开始时间排列。</p>
    <section v-for="day in days" :key="day.key" class="day-row" :data-day="day.key">
      <header><strong>{{day.label}}</strong><button type="button" class="secondary add-interval" @click="addInterval(day.key)">添加时段</button></header>
      <p v-if="!draft[day.key].length" class="closed">休息</p>
      <div v-for="(interval,index) in draft[day.key]" :key="index" class="interval-row">
        <label><span>开始</span><input v-model="interval.start" type="time" required @input="changed"></label>
        <span aria-hidden="true">至</span>
        <label><span>结束</span><input v-model="interval.end" type="time" required @input="changed"></label>
        <button type="button" class="secondary remove-interval" :aria-label="`删除${day.label}第${index+1}个时段`" @click="removeInterval(day.key,index)">删除</button>
      </div>
      <small v-if="errors[day.key]" class="error" role="alert">{{errors[day.key]}}</small>
    </section>
    <strong v-if="externalError" class="external-error" role="alert">{{externalError}}</strong>
  </fieldset>
</template>

<style scoped>
.weekly-hours{display:grid;gap:12px;min-width:18rem}.hint,.closed{margin:0;color:#667085;font-size:.8rem}.day-row{display:grid;gap:8px;padding:12px;border:1px solid #e5eaf2;border-radius:12px}.day-row header,.interval-row{display:flex;align-items:center;gap:10px}.day-row header{justify-content:space-between}.interval-row label{display:flex;align-items:center;gap:6px}.interval-row input{min-width:7.5rem}.error,.external-error{color:#9c4938}.external-error{padding:10px;border-radius:9px;background:#fff0ec;font-size:13px}@media(max-width:620px){.interval-row{align-items:stretch;flex-direction:column}.interval-row>span{display:none}.interval-row label{justify-content:space-between}.interval-row input{flex:1}}
</style>
