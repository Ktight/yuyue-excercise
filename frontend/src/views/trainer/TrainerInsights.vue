<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { dashboardApi, type DashboardParams } from '@/api/modules/dashboard'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import TrainerPageScaffold from '@/components/trainer/TrainerPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'

import { expectedDashboardPeriod, parseTrainerDashboard, safeDashboardError, shanghaiToday, validateDashboardRange, type TrainerDashboardView } from './trainerDashboardFlow'

const auth=useAuthStore(),isTrainer=computed(()=>auth.user?.role==='trainer')
const data=ref<TrainerDashboardView|null>(null),loading=ref(false),refreshing=ref(false),error=ref(''),localError=ref(''),start=ref(''),end=ref(''),mode=ref<'default'|'filtered'>('default')
const fieldErrors=reactive<{start_date?:string;end_date?:string}>({}),today=shanghaiToday(),empty=computed(()=>Boolean(data.value&&!data.value.warnings.length&&data.value.summary.course_count===0&&data.value.summary.service_student_count===0&&data.value.summary.responsible_student_count===0&&data.value.summary.average_rating===null&&!data.value.rating_trend.length&&!data.value.student_attendance.length))
const inFlight=new Set<string>();let generation=0,lastAttempt:DashboardParams|undefined
function clearFields(){delete fieldErrors.start_date;delete fieldErrors.end_date}
function validParams(params:DashboardParams){const keys=Object.keys(params);if(keys.length!==2||!keys.includes('start_date')||!keys.includes('end_date')||typeof params.start_date!=='string'||typeof params.end_date!=='string')return false;const values=validateDashboardRange(params.start_date,params.end_date,today);return !Object.keys(values).length}
async function load(params?:DashboardParams){
  if(!isTrainer.value||!auth.user){loading.value=false;refreshing.value=false;return false}
  if(params&&!validParams(params))return false
  const key=params?`${params.start_date}:${params.end_date}`:'default';if(inFlight.has(key))return false
  localError.value='';inFlight.add(key);const requestGeneration=++generation;lastAttempt=params?{start_date:params.start_date,end_date:params.end_date}:undefined;const hadData=Boolean(data.value);loading.value=!hadData;refreshing.value=hadData;error.value=''
  try{
    const value=params?await dashboardApi.get(params):await dashboardApi.get()
    if(requestGeneration!==generation)return false
    if(!isTrainer.value||!auth.user)return false
    const parsed=parseTrainerDashboard(value,auth.user,expectedDashboardPeriod(params,today))
    if(!parsed){error.value='教学数据返回异常，请重试。';return false}
    data.value=parsed;mode.value=params?'filtered':'default';return true
  }catch(caught){if(requestGeneration===generation)error.value=safeDashboardError(caught);return false}
  finally{inFlight.delete(key);if(requestGeneration===generation){loading.value=false;refreshing.value=false}}
}
async function applyRange(){clearFields();if(!start.value&&!end.value){localError.value='';return load()}const validation=validateDashboardRange(start.value,end.value,today);Object.assign(fieldErrors,validation);if(Object.keys(validation).length){error.value='';localError.value='请先修正日期范围。';return false}localError.value='';return load({start_date:start.value,end_date:end.value})}
function retry(){if(localError.value)return false;return load(lastAttempt)}
onMounted(()=>{if(isTrainer.value)void load();else loading.value=false})
</script>

<template>
  <TrainerPageScaffold page-id="T20" available title="个人教学数据" kicker="教学数据" description="统一展示本人授课、服务学员、正式出勤与评分，不作为绩效排名。">
    <p v-if="!isTrainer" class="pending-note" role="alert">仅训练师可查看个人教学数据。</p>
    <template v-else>
      <form class="toolbar" data-testid="insights-filter" @submit.prevent="applyRange"><label>开始日期<input v-model="start" data-testid="insights-start" aria-label="开始日期" type="date" :max="today" :disabled="loading||refreshing"><small v-if="fieldErrors.start_date">{{fieldErrors.start_date}}</small></label><span>至</span><label>结束日期<input v-model="end" data-testid="insights-end" aria-label="结束日期" type="date" :max="today" :disabled="loading||refreshing"><small v-if="fieldErrors.end_date">{{fieldErrors.end_date}}</small></label><button type="submit" :disabled="loading||refreshing">{{loading||refreshing?'读取中…':'应用区间'}}</button></form>
      <LoadingSpinner :show="loading"/>
      <p v-if="refreshing" role="status">正在刷新当前区间，已保留上次成功数据…</p>
      <p v-if="localError" class="pending-note" role="alert">{{localError}}</p>
      <p v-if="error" class="pending-note" role="alert">{{error}}<template v-if="data"> 已保留上次成功数据。</template> <button type="button" :disabled="loading||refreshing" @click="retry">重试当前区间</button></p>
      <template v-if="data">
        <p class="period-note">统计区间：{{data.period.start_date}} 至 {{data.period.end_date}}</p>
        <p v-for="warning in data.warnings" :key="warning" class="pending-note" role="status">{{warning}}</p>
        <p v-if="empty" class="empty" role="status">{{mode==='default'?'本月暂无教学数据':'所选区间暂无教学数据'}}</p>
        <div class="metric-grid" style="margin-top:12px"><article class="metric">区间授课<strong>{{data.summary.course_count}}</strong></article><article class="metric">服务学员<strong>{{data.summary.service_student_count}}</strong></article><article class="metric">负责学员<strong>{{data.summary.responsible_student_count}}</strong></article><article class="metric">平均评分<strong>{{data.summary.average_rating===null?'暂无口径数据':data.summary.average_rating}}</strong></article></div>
        <div class="split" style="margin-top:12px"><section class="panel"><h2>评分周趋势</h2><div v-if="data.rating_trend.length" class="list"><div v-for="point in data.rating_trend" :key="point.week_start" class="row"><span>{{point.week_start}}</span><b>{{point.average_rating}}</b></div></div><div v-else-if="data.rating_trend_status==='invalid'" class="empty"><p>评分趋势数据无法确认，异常项已隐藏。</p></div><div v-else class="empty"><p>该区间暂无评分</p></div></section><aside class="panel"><h2>负责学员正式出勤</h2><div v-if="data.student_attendance.length" class="list"><div v-for="student in data.student_attendance" :key="student.student_id" class="row"><div><strong>{{student.name}}</strong><small>{{student.attendance_total}} 次正式考勤</small></div><b>{{student.attendance_rate===null?'暂无口径数据':`${student.attendance_rate}%`}}</b></div></div><div v-else-if="data.student_attendance_status==='invalid'" class="empty"><p>学员出勤数据无法确认，异常项已隐藏。</p></div><div v-else class="empty"><p>暂无正式出勤统计</p></div></aside></div>
      </template>
    </template>
  </TrainerPageScaffold>
</template>
