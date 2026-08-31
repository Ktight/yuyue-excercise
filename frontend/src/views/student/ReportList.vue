<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { stageReportsApi, type StageReport } from '@/api/modules/reports'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import StudentPageScaffold from '@/components/student/StudentPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'
import { isStudent, realMonth, reportListFact, safeReadError } from './studentGrowthFlow'
const auth=useAuthStore(),reports=ref<StageReport[]>([]),loading=ref(false),refreshing=ref(false),error=ref(''),warning=ref(''),month=ref(''),monthError=ref(''),trainerId=ref('')
let generation=0,pending:Promise<void>|null=null
const allowed=computed(()=>isStudent(auth.user)),trainers=computed(()=>Array.from(new Map(reports.value.map(item=>[item.generated_by_id,item.generated_by.name])).entries()))
const visible=computed(()=>reports.value.filter(item=>(!month.value||(realMonth(month.value)&&item.published_at!.slice(0,7)===month.value))&&(!trainerId.value||item.generated_by_id===trainerId.value)))
function validateMonth(){monthError.value=month.value&&!realMonth(month.value)?'请选择有效的发布月份。':''}
async function load(){
  if(!allowed.value)return
  if(pending)return pending
  const request=++generation,had=reports.value.length>0;loading.value=!had;refreshing.value=had;error.value='';warning.value=''
  pending=(async()=>{try{
    const raw=await stageReportsApi.list({status:'published'});if(request!==generation||!allowed.value)return
    const seen=new Set<string>(),valid:StageReport[]=[];let invalid=0
    for(const candidate of raw){const item=reportListFact(candidate,auth.user!.company_id!);if(!item||seen.has(item.id)){invalid++;continue}seen.add(item.id);valid.push(item)}
    if(new Set(valid.map(item=>item.student_id)).size>1){invalid+=valid.length;valid.length=0}
    valid.sort((a,b)=>Date.parse(b.published_at!)-Date.parse(a.published_at!)||b.version-a.version||Number(b.id)-Number(a.id))
    if(raw.length&&valid.length===0){error.value='报告数据无法确认，请重试。';return}
    reports.value=valid;warning.value=invalid?'部分报告无法确认，已安全隐藏。':''
    if(trainerId.value&&!valid.some(item=>item.generated_by_id===trainerId.value))trainerId.value=''
  }catch(caught){if(request===generation)error.value=safeReadError(caught,'阶段报告')}
  finally{if(request===generation){loading.value=false;refreshing.value=false}pending=null}})();return pending
}
onMounted(load)
</script>
<template><StudentPageScaffold page-id="S10" available title="阶段报告" kicker="成长记录" description="按发布时间查看训练师已发布给本人的不可覆盖报告版本。"><p v-if="!allowed" class="pending-note" role="alert">仅学员账号可查看阶段报告。</p><section v-else class="panel"><div class="toolbar"><label>发布月份<input v-model="month" type="month" @change="validateMonth"></label><label>发布人<select v-model="trainerId"><option value="">全部发布人</option><option v-for="([id,name]) in trainers" :key="id" :value="id">{{name}}</option></select></label><button type="button" :disabled="loading||refreshing" @click="load">{{refreshing?'刷新中…':'刷新'}}</button></div><p v-if="monthError" class="pending-note" role="alert">{{monthError}}</p><LoadingSpinner :show="loading"/><p v-if="refreshing" role="status">正在刷新报告，当前合法版本暂时保留。</p><p v-if="error" class="pending-note" role="alert">{{error}} <button type="button" :disabled="loading||refreshing" @click="load">重试</button></p><p v-if="warning" class="pending-note" role="status">{{warning}}</p><div v-if="!loading&&visible.length" class="list" style="margin-top:14px"><router-link v-for="item in visible" :key="item.id" class="row" :to="`/student/reports/${item.id}`"><div><strong>{{item.start_date}} 至 {{item.end_date}}</strong><small>{{item.generated_by.name}} · {{new Date(item.published_at!).toLocaleString('zh-CN')}}</small><small>冻结课次 {{item.snapshot.total_sessions}}</small></div><span class="status-chip">版本 {{item.version}}</span></router-link></div><div v-else-if="!loading&&!error&&!warning" class="empty" style="margin-top:14px"><div><i></i><strong>{{month||trainerId?'当前筛选暂无已发布报告':'暂无已发布报告'}}</strong><p>训练师发布后会按版本保留在这里。</p></div></div></section><p v-if="allowed" class="pending-note">已发布报告不可撤回；新报告不会覆盖旧报告。</p></StudentPageScaffold></template>
