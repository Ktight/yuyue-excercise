<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { trainingPlansApi, type LinkedClassRecordSummary, type TrainingPlan } from '@/api/modules/trainingPlans'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import StudentPageScaffold from '@/components/student/StudentPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'
import { isStudent, linkedFact, planFact, safeReadError, samePlanScope } from './studentGrowthFlow'
const auth=useAuthStore(),plans=ref<TrainingPlan[]>([]),selectedId=ref(''),loading=ref(false),refreshing=ref(false),detailLoading=ref(false),error=ref(''),detailError=ref(''),listWarning=ref(''),detailWarning=ref(''),listUnconfirmed=ref(false)
let listGeneration=0,detailGeneration=0,listPromise:Promise<void>|null=null
const allowed=computed(()=>isStudent(auth.user)),selected=computed(()=>plans.value.find(item=>item.id===selectedId.value)??null)
const statusText=(status:TrainingPlan['status'])=>({active:'进行中',paused:'已暂停',completed:'已完成'}[status])
async function choose(rawId:string){
  if(!allowed.value||!/^[1-9]\d*$/.test(rawId))return
  const request=++detailGeneration;selectedId.value=rawId;detailLoading.value=true;detailError.value='';detailWarning.value=''
  try{
    const firstRaw=await trainingPlansApi.get(rawId,{linked_records_limit:100,linked_records_offset:0})
    if(request!==detailGeneration||selectedId.value!==rawId||!allowed.value)return
    const first=planFact(firstRaw,auth.user!.company_id!)
    const listFact=plans.value.find(item=>item.id===rawId)
    if(!first||!first.linked_records||!listFact||!samePlanScope(listFact,first)){detailError.value='规划详情数据无法确认，请重试。';return}
    const records:LinkedClassRecordSummary[]=[],seen=new Set<string>();let invalid=0,offset=0,page=first
    while(true){
      const linked=page.linked_records
      if(!linked||!Number.isInteger(linked.total)||linked.total<0||!Number.isInteger(linked.limit)||linked.limit<1||linked.limit>100||linked.offset!==offset||!Array.isArray(linked.results)||linked.results.length>linked.limit||linked.offset+linked.results.length>linked.total){detailError.value='规划详情分页无法确认，请重试。';return}
      for(const raw of linked.results){const item=linkedFact(raw);if(!item||seen.has(item.id)){invalid++;continue}seen.add(item.id);records.push(item)}
      offset+=linked.results.length
      if(offset>=linked.total)break
      if(linked.results.length===0){detailError.value='规划详情分页无法确认，请重试。';return}
      const nextRaw=await trainingPlansApi.get(rawId,{linked_records_limit:linked.limit,linked_records_offset:offset})
      if(request!==detailGeneration||selectedId.value!==rawId||!allowed.value)return
      const next=planFact(nextRaw,auth.user!.company_id!)
      if(!next||!next.linked_records||!samePlanScope(first,next)||next.linked_records.total!==first.linked_records.total||next.linked_records.limit!==linked.limit){detailError.value='规划详情分页无法确认，请重试。';return}
      page=next
    }
    records.sort((a,b)=>a.class_date.localeCompare(b.class_date)||a.session_number-b.session_number||Number(a.id)-Number(b.id))
    const complete={...first,linked_records:{...first.linked_records,total:records.length,offset:0,results:records}}
    plans.value=plans.value.some(item=>item.id===rawId)?plans.value.map(item=>item.id===rawId?complete:item):plans.value
    detailWarning.value=invalid?'部分关联课时无法确认，已安全隐藏。':''
  }catch(caught){if(request===detailGeneration)detailError.value=safeReadError(caught,'训练规划详情')}
  finally{if(request===detailGeneration)detailLoading.value=false}
}
async function load(){
  if(!allowed.value)return
  if(listPromise)return listPromise
  const request=++listGeneration,had=plans.value.length>0;loading.value=!had;refreshing.value=had;error.value='';listWarning.value='';listUnconfirmed.value=false
  listPromise=(async()=>{try{
    const raw=await trainingPlansApi.list();if(request!==listGeneration||!allowed.value)return
    const seen=new Set<string>(),valid:TrainingPlan[]=[];let invalid=0
    for(const candidate of raw){const item=planFact(candidate,auth.user!.company_id!);if(!item||seen.has(item.id)){invalid++;continue}seen.add(item.id);valid.push(item)}
    if(new Set(valid.map(item=>item.student_id)).size>1){invalid+=valid.length;valid.length=0}
    if(raw.length&&valid.length===0){listWarning.value='规划数据无法确认，请重试。';listUnconfirmed.value=true;return}
    plans.value=valid
    const target=valid.find(item=>item.id===selectedId.value)??valid.find(item=>item.status==='active')??valid[0]
    if(!target){selectedId.value='';detailGeneration++;detailLoading.value=false;detailError.value='';detailWarning.value='';return}
    selectedId.value=target.id;listWarning.value=invalid?'部分规划无法确认，已安全隐藏。':'';await choose(target.id)
  }catch(caught){if(request===listGeneration)error.value=safeReadError(caught,'训练规划')}
  finally{if(request===listGeneration){loading.value=false;refreshing.value=false}listPromise=null}})()
  return listPromise
}
onMounted(load)
</script>
<template><StudentPageScaffold page-id="S08" available title="我的训练规划" kicker="阶段路线" description="只读查看本人当前与历史规划、真实进度和已完成关联课时。"><p v-if="!allowed" class="pending-note" role="alert">仅学员账号可查看训练规划。</p><template v-else><LoadingSpinner :show="loading"/><p v-if="refreshing" role="status">正在刷新规划列表，当前内容暂时保留。</p><p v-if="error" class="pending-note" role="alert">{{ error }} <button type="button" :disabled="loading||refreshing" @click="load">重试</button></p><p v-if="listWarning" class="pending-note" role="status">{{listWarning}} <button v-if="listUnconfirmed" type="button" :disabled="loading||refreshing" @click="load">重试</button></p><div v-if="!loading&&!plans.length&&!error&&!listWarning" class="empty"><div><strong>暂无训练规划</strong><p>主要训练师创建规划后会显示在这里。</p></div></div><template v-else-if="selected"><header class="panel row"><div><strong>{{ selected.title }}</strong><small>{{ selected.start_date }} 至 {{ selected.end_date }} · {{ selected.trainer_name }}</small></div><span class="status-chip">{{ statusText(selected.status) }}</span></header><p v-if="detailLoading" role="status">正在读取所选规划详情…</p><p v-if="detailError" class="pending-note" role="alert">{{detailError}} <button type="button" :disabled="detailLoading" @click="choose(selected.id)">重试详情</button></p><p v-if="detailWarning" class="pending-note" role="status">{{detailWarning}}</p><div class="split" style="margin-top:12px"><section class="stack"><article class="panel"><h2>总体目标</h2><p>{{ selected.goal_description }}</p><div class="toolbar"><span v-for="tag in selected.focus_tags" :key="tag" class="status-chip">{{ tag }}</span></div></article><article class="panel"><h2>已完成关联课时</h2><div v-if="selected.linked_records?.results.length" class="list"><router-link v-for="record in selected.linked_records.results" :key="record.id" class="row" :to="`/student/records/${record.id}`"><div><strong>第 {{ record.session_number }} 次 · {{ record.theme }}</strong><small>{{ record.class_date }}</small></div><b>{{ record.completion_rating ?? '未评分' }}</b></router-link></div><div v-else-if="!detailLoading&&!detailError" class="empty"><p>暂无已完成关联课时</p></div></article></section><aside class="stack"><section class="panel"><h2>规划进度</h2><div class="metric-grid" style="grid-template-columns:1fr 1fr"><div class="metric">每周目标<strong>{{ selected.target_frequency_per_week }}</strong></div><div class="metric">完成进度<strong>{{ selected.progress.progress_percentage }}%</strong></div></div><p>{{ selected.progress.completed_sessions }}/{{ selected.progress.target_sessions }} 次 · 平均评分 {{ selected.progress.average_rating??'暂无评分' }}</p><h3>每周趋势</h3><div v-if="selected.progress.rating_trend.length" class="list"><div v-for="point in selected.progress.rating_trend" :key="point.week_start" class="row"><span>{{point.week_start}}</span><b>{{point.completed_sessions}} 次 · {{point.average_rating??'暂无评分'}}</b></div></div><p v-else>暂无每周趋势</p></section><section v-if="plans.length>1" class="panel"><h2>历史规划</h2><div class="list"><button v-for="plan in plans" :key="plan.id" type="button" :disabled="detailLoading||plan.id===selected.id" @click="choose(plan.id)">{{ plan.title }} · {{ statusText(plan.status) }}</button></div></section></aside></div></template></template></StudentPageScaffold></template>
