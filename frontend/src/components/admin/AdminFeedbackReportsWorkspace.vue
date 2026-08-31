<script setup lang="ts">
import axios from 'axios'
import { computed,onMounted,reactive,ref,watch } from 'vue'
import { useRoute } from 'vue-router'
import { usersApi,type AuthenticatedUser } from '@/api/modules/auth'
import { studentFeedbacksApi,type FeedbackFeeling,type StudentFeedback } from '@/api/modules/feedback'
import { studentsApi,type StudentProfile } from '@/api/modules/members'
import { stageReportsApi,type ReportAssessmentSnapshot,type StageReport } from '@/api/modules/reports'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import { useAuthStore } from '@/stores/auth'

const props=defineProps<{mode:'feedback-list'|'feedback-detail'|'report-list'|'report-detail'}>()
const route=useRoute(),auth=useAuthStore(),id=computed(()=>String(route.params.id??''))
const canRead=computed(()=>['super_admin','company_admin','store_manager'].includes(auth.user?.role??'')),isDetail=computed(()=>props.mode.endsWith('detail'))
const loading=ref(false),refreshing=ref(false),error=ref(''),referenceLoading=ref(false),referenceError=ref('')
const feedbacks=ref<StudentFeedback[]>([]),feedback=ref<StudentFeedback|null>(null),reports=ref<StageReport[]>([]),report=ref<StageReport|null>(null)
const students=ref<StudentProfile[]>([]),trainers=ref<AuthenticatedUser[]>([])
const feedbackFilters=reactive<{student_id:string;trainer_id:string;feeling:''|FeedbackFeeling;has_photos:''|'true'|'false'}>({student_id:'',trainer_id:'',feeling:'',has_photos:''})
const reportFilters=reactive<{student_id:string;trainer_id:string;status:''|'draft'|'published'}>({student_id:'',trainer_id:'',status:''})
let requestGeneration=0,referenceGeneration=0
const feelingText:Record<FeedbackFeeling,string>={easy:'轻松',moderate:'适中',hard:'吃力'}
function safeError(caught:unknown,subject:string){if(!axios.isAxiosError(caught)||!caught.response)return`无法连接服务器，${subject}暂时无法读取。`;const s=caught.response.status;if(s===401)return'登录状态已失效，请重新登录。';if(s===403)return`当前账号无权查看${subject}。`;if(s===404)return`${subject}不存在或已不在当前管理范围。`;if(s===409)return`${subject}状态已变化，请刷新后重试。`;return`${subject}暂时无法读取，请稍后重试。`}
function valid(id:string,items:Array<{id:string}>){return!id||items.some(item=>item.id===id)}
function feedbackParams(){return{...(feedbackFilters.student_id&&valid(feedbackFilters.student_id,students.value)?{student_id:Number(feedbackFilters.student_id)}:{}),...(feedbackFilters.trainer_id&&valid(feedbackFilters.trainer_id,trainers.value)?{trainer_id:Number(feedbackFilters.trainer_id)}:{}),...(feedbackFilters.feeling?{feeling:feedbackFilters.feeling}:{}),...(feedbackFilters.has_photos?{has_photos:feedbackFilters.has_photos==='true'}:{})}}
function reportParams(){return{...(reportFilters.student_id&&valid(reportFilters.student_id,students.value)?{student_id:Number(reportFilters.student_id)}:{}),...(reportFilters.trainer_id&&valid(reportFilters.trainer_id,trainers.value)?{trainer_id:Number(reportFilters.trainer_id)}:{}),...(reportFilters.status?{status:reportFilters.status}:{})}}
async function loadReferences(){if(!canRead.value||isDetail.value)return;const generation=++referenceGeneration;referenceLoading.value=true;referenceError.value='';const [studentResult,trainerResult]=await Promise.allSettled([studentsApi.getList(),usersApi.getList({role:'trainer'})]);if(generation!==referenceGeneration)return;if(studentResult.status==='fulfilled')students.value=studentResult.value;else referenceError.value='学员选项暂时无法读取；主列表不受影响。';if(trainerResult.status==='fulfilled')trainers.value=trainerResult.value.filter(item=>item.status==='active');else referenceError.value='训练师选项暂时无法读取；主列表不受影响。';const filters=props.mode==='feedback-list'?feedbackFilters:reportFilters;if(!valid(filters.student_id,students.value))filters.student_id='';if(!valid(filters.trainer_id,trainers.value))filters.trainer_id='';referenceLoading.value=false}
async function load(){
  if(!canRead.value)return
  const generation=++requestGeneration
  const hasFacts=Boolean(props.mode==='feedback-list'?feedbacks.value.length:props.mode==='report-list'?reports.value.length:props.mode==='feedback-detail'?feedback.value:report.value)
  loading.value=!hasFacts
  refreshing.value=hasFacts
  error.value=''
  try{
    if(props.mode==='feedback-list'){
      const result=await studentFeedbacksApi.list(feedbackParams())
      if(generation===requestGeneration)feedbacks.value=result
    }else if(props.mode==='feedback-detail'){
      if(!id.value)throw new Error('missing')
      const result=await studentFeedbacksApi.get(id.value)
      if(generation===requestGeneration)feedback.value=result
    }else if(props.mode==='report-list'){
      const result=await stageReportsApi.list(reportParams())
      if(generation===requestGeneration)reports.value=result
    }else{
      if(!id.value)throw new Error('missing')
      const result=await stageReportsApi.get(id.value)
      if(generation===requestGeneration)report.value=result
    }
  }catch(caught){
    if(generation===requestGeneration)error.value=caught instanceof Error&&caught.message==='missing'?`${props.mode.startsWith('feedback')?'反馈':'报告'}不存在或已不在当前管理范围。`:safeError(caught,props.mode.startsWith('feedback')?'反馈':'报告')
  }finally{
    if(generation===requestGeneration){loading.value=false;refreshing.value=false}
  }
}
function clearFilters(){if(props.mode==='feedback-list')Object.assign(feedbackFilters,{student_id:'',trainer_id:'',feeling:'',has_photos:''});else Object.assign(reportFilters,{student_id:'',trainer_id:'',status:''});void load()}
function assessmentTitle(item:ReportAssessmentSnapshot|null,label:string){return item?`${label}：${item.assess_date}`:`${label}：暂无`}
function printReport(){if(report.value?.status==='published')window.print()}
onMounted(()=>{if(canRead.value){void loadReferences();void load()}})
watch(id,()=>{if(canRead.value&&isDetail.value)void load()})
</script>

<template><section class="admin-outcome"><p v-if="!canRead" class="readonly" role="alert">当前角色不能查看管理端教学结果。</p><template v-else><p class="readonly">当前页面严格按登录账号的数据范围只读展示；反馈与阶段报告仅供查阅。</p>
  <form v-if="mode==='feedback-list'" class="outcome-filters" @submit.prevent="load"><label>学员<select v-model="feedbackFilters.student_id"><option value="">全部学员</option><option v-for="item in students" :key="item.id" :value="item.id">{{item.account.name}} · {{item.account.mobile}}</option></select></label><label>训练师<select v-model="feedbackFilters.trainer_id"><option value="">全部训练师</option><option v-for="item in trainers" :key="item.id" :value="item.id">{{item.name}} · {{item.mobile}}</option></select></label><label>训练感受<select v-model="feedbackFilters.feeling"><option value="">全部感受</option><option value="easy">轻松</option><option value="moderate">适中</option><option value="hard">吃力</option></select></label><label>照片<select v-model="feedbackFilters.has_photos"><option value="">全部</option><option value="true">有照片</option><option value="false">无照片</option></select></label><button :disabled="refreshing">查询</button><button type="button" :disabled="refreshing" @click="clearFilters">清空</button></form>
  <form v-if="mode==='report-list'" class="outcome-filters" @submit.prevent="load"><label>学员<select v-model="reportFilters.student_id"><option value="">全部学员</option><option v-for="item in students" :key="item.id" :value="item.id">{{item.account.name}} · {{item.account.mobile}}</option></select></label><label>训练师<select v-model="reportFilters.trainer_id"><option value="">全部训练师</option><option v-for="item in trainers" :key="item.id" :value="item.id">{{item.name}} · {{item.mobile}}</option></select></label><label>报告状态<select v-model="reportFilters.status"><option value="">全部状态</option><option value="draft">草稿</option><option value="published">已发布</option></select></label><button :disabled="refreshing">查询</button><button type="button" :disabled="refreshing" @click="clearFilters">清空</button></form>
  <p v-if="referenceError" role="alert">{{referenceError}} <button type="button" :disabled="referenceLoading" @click="loadReferences">重试选项</button></p><LoadingSpinner :show="loading"/><p v-if="refreshing">正在刷新，当前内容继续保留。</p><p v-if="error" role="alert">{{error}} <button type="button" @click="load">重试</button></p>
  <template v-if="mode==='feedback-list'"><div v-if="feedbacks.length" class="rows"><router-link v-for="item in feedbacks" :key="item.id" :to="`/admin/feedback/${item.id}`"><strong>{{item.student.name}} · {{item.class_record.theme}}</strong><span>{{item.class_record.class_date}} · {{item.class_record.trainer_name}} · {{feelingText[item.feeling]}}</span></router-link></div><p v-else-if="!loading&&!error">当前范围暂无反馈</p></template>
  <template v-else-if="mode==='feedback-detail'&&feedback"><h2>{{feedback.student.name}} · {{feedback.class_record.theme}}</h2><p>{{feedback.class_record.class_date}} · {{feedback.class_record.trainer_name}}</p><dl><div><dt>训练感受</dt><dd>{{feelingText[feedback.feeling]}}</dd></div><div><dt>改善感受</dt><dd>{{feedback.improvement_note||'未填写'}}</dd></div><div><dt>补充说明</dt><dd>{{feedback.comment||'未填写'}}</dd></div></dl><div v-if="feedback.photos.length" class="photos"><PrivateMediaImage v-for="photo in feedback.photos" :key="photo" :reference="photo" alt="学员反馈图片"/></div></template>
  <template v-else-if="mode==='report-list'"><div v-if="reports.length" class="rows"><router-link v-for="item in reports" :key="item.id" :to="`/admin/reports/${item.id}`"><strong>{{item.student.name}} · {{item.start_date}} 至 {{item.end_date}}</strong><span>版本 {{item.version}} · {{item.status==='published'?'已发布':'草稿'}}</span></router-link></div><p v-else-if="!loading&&!error">当前范围暂无报告</p></template>
  <template v-else-if="mode==='report-detail'&&report">
    <header><div><h2>{{report.student.name}} · 版本 {{report.version}}</h2><p>{{report.snapshot.period.start_date}} 至 {{report.snapshot.period.end_date}}</p><small>生成时间 {{new Date(report.snapshot.generated_at).toLocaleString('zh-CN')}}</small></div><span>{{report.status==='published'?'已发布':'草稿'}}</span></header>
    <div class="metrics"><div>总课次<strong>{{report.snapshot.total_sessions}}</strong></div><div>出勤率<strong>{{report.snapshot.attendance.attendance_rate===null?'—':`${report.snapshot.attendance.attendance_rate}%`}}</strong></div><div>评分记录<strong>{{report.snapshot.rating_trend.length}}</strong></div></div>
    <section><h3>出勤分布</h3><p>出勤 {{report.snapshot.attendance.present}} · 迟到 {{report.snapshot.attendance.late}} · 缺席 {{report.snapshot.attendance.absent}} · 请假 {{report.snapshot.attendance.leave}}</p></section>
    <section><h3>评分趋势</h3><p v-if="!report.snapshot.rating_trend.length">暂无评分</p><ul v-else><li v-for="item in report.snapshot.rating_trend" :key="item.date">{{item.date}} · {{item.rating}} 分</li></ul></section>
    <section><h3>体测前后对比</h3><div class="assessment-grid"><article v-for="item in [{label:'期初体测',value:report.snapshot.assessment_comparison.before},{label:'期末体测',value:report.snapshot.assessment_comparison.after}]" :key="item.label"><h4>{{assessmentTitle(item.value,item.label)}}</h4><template v-if="item.value"><p>身高 {{item.value.height??'—'}} cm · 体重 {{item.value.weight??'—'}} kg</p><p>脊柱 {{item.value.posture_spine||'未记录'}} · 骨盆 {{item.value.posture_pelvis||'未记录'}} · 肩部 {{item.value.posture_shoulder||'未记录'}}</p><p>柔韧 {{item.value.flexibility_score??'—'}} · 核心力量 {{item.value.core_strength_score??'—'}}</p><p>{{item.value.notes||'无备注'}}</p><div v-if="item.value.photos.length" class="photos"><PrivateMediaImage v-for="photo in item.value.photos" :key="photo" :reference="photo" :alt="`${item.label}照片`"/></div></template></article></div></section>
    <section><h3>反馈分布</h3><p>轻松 {{report.snapshot.feedback_distribution.easy}} · 适中 {{report.snapshot.feedback_distribution.moderate}} · 吃力 {{report.snapshot.feedback_distribution.hard}}</p></section>
    <section><h3>训练师评语摘要</h3><p v-if="!report.snapshot.trainer_comment_summary.length">暂无摘要</p><article v-for="item in report.snapshot.trainer_comment_summary" :key="`${item.date}-${item.trainer_name}`"><strong>{{item.date}} · {{item.trainer_name}}</strong><p>{{item.comment||'未填写'}}</p></article></section>
    <section><h3>学员反馈摘要</h3><p v-if="!report.snapshot.student_feedback_summary.length">暂无摘要</p><article v-for="item in report.snapshot.student_feedback_summary" :key="`${item.date}-${item.feeling}`"><strong>{{item.date}} · {{feelingText[item.feeling as FeedbackFeeling]||'未分类'}}</strong><p>{{item.improvement_note||'未填写改善感受'}} · {{item.comment||'未填写补充说明'}}</p></article></section>
    <section><h3>训练师总结</h3><p>{{report.trainer_comment||'暂无总结'}}</p><h3>下一阶段建议</h3><p>{{report.next_stage_advice||'暂无建议'}}</p></section><button v-if="report.status==='published'" type="button" @click="printReport">打印或保存 PDF</button>
  </template></template></section></template>

<style scoped>.admin-outcome{display:grid;gap:14px;min-width:0}.readonly{padding:10px;background:#f5f7f6}.outcome-filters{display:grid;grid-template-columns:repeat(4,minmax(0,1fr)) auto auto;gap:10px;align-items:end;padding:14px;border:1px solid #e6ebe8;border-radius:12px;background:#fff}.outcome-filters label{display:grid;gap:5px;min-width:0}.outcome-filters select{min-width:0}.rows{display:grid;gap:8px}.rows a{display:grid;gap:5px;padding:12px;border:1px solid #e6ebe8;border-radius:10px}.rows span{color:#6c7871}.photos{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:10px}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.metrics div,.admin-outcome section{padding:14px;background:#f6f8f7;border-radius:10px;min-width:0}.metrics strong{display:block;font-size:24px}.admin-outcome header{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}.admin-outcome header h2{margin:0}@media(max-width:760px){.outcome-filters{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:420px){.outcome-filters,.metrics{grid-template-columns:1fr}.admin-outcome header{flex-direction:column}.rows a{padding:11px}.admin-outcome{gap:11px}}@media print{button,.readonly,.outcome-filters{display:none!important}}</style>
