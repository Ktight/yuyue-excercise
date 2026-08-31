<script setup lang="ts">
import { computed,onMounted,reactive,ref } from 'vue'
import { Icon } from 'vant'
import { dashboardApi } from '@/api/modules/dashboard'
import FactChart from '@/components/common/FactChart.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import { useAlertsStore } from '@/stores/alerts'
import { useAuthStore } from '@/stores/auth'
import { expectedManagementPeriod,isActiveManager,parseManagementDashboard,safeManagementDashboardError,shanghaiToday,validateManagementRange,type ManagementDashboardView } from '@/views/admin/managementDashboardFlow'
const auth=useAuthStore(),alerts=useAlertsStore(),allowed=computed(()=>isActiveManager(auth.user)),today=shanghaiToday()
const data=ref<ManagementDashboardView|null>(null),loading=ref(true),error=ref(''),start=ref(''),end=ref('')
const refreshing=ref(false),localError=ref(''),fieldErrors=reactive<{start_date?:string;end_date?:string}>({})
const flights=new Map<string,Promise<unknown>>();let generation=0,lastAttempt:{start_date:string;end_date:string}|undefined
const percent=(value:number|null,empty:string)=>value===null?empty:`${value}%`
const scopeLabel=computed(()=>auth.user?.role==='super_admin'?'平台全部公司':auth.user?.role==='company_admin'?'当前公司全部门店':'所属主门店')
const chartStores=computed(()=>data.value?.stores.filter(item=>item.utilization_rate!==null)??[]),storeLabels=computed(()=>chartStores.value.map(item=>item.name)),storeValues=computed(()=>chartStores.value.map(item=>item.utilization_rate!))
const trainerLabels=computed(()=>data.value?.trainer_ranking.map(item=>item.name)??[]),trainerValues=computed(()=>data.value?.trainer_ranking.map(item=>item.course_count)??[])
function actorIdentity(){const value=auth.user;return value?`${value.id}|${value.role}|${value.company_id??''}|${value.primary_store_id??''}|${value.status}`:''}
function preserveInvalidPartitions(next:ManagementDashboardView){const previous=data.value;if(!previous)return next;return{...next,new_students_by_month:next.month_status==='invalid'?previous.new_students_by_month:next.new_students_by_month,stores:next.store_status==='invalid'?previous.stores:next.stores,trainer_ranking:next.trainer_status==='invalid'?previous.trainer_ranking:next.trainer_ranking}}
function load(params?:{start_date:string;end_date:string}){
  if(!allowed.value||!auth.user)return Promise.resolve(false)
  if(params&&(Object.keys(params).length!==2||!Object.prototype.hasOwnProperty.call(params,'start_date')||!Object.prototype.hasOwnProperty.call(params,'end_date')||Object.keys(validateManagementRange(params.start_date,params.end_date,today)).length))return Promise.resolve(false)
  const attempt=params?{start_date:params.start_date,end_date:params.end_date}:undefined,key=params?`${params.start_date}:${params.end_date}`:'default'
  const requestGeneration=++generation,identity=actorIdentity(),actor=auth.user,hadData=Boolean(data.value);lastAttempt=attempt;loading.value=!hadData;refreshing.value=hadData;error.value=''
  let network=flights.get(key)
  if(!network){network=(async()=>{try{return attempt?await dashboardApi.get(attempt):await dashboardApi.get()}finally{if(flights.get(key)===network)flights.delete(key)}})();flights.set(key,network)}
  return(async()=>{try{const raw=await network;if(requestGeneration!==generation||actorIdentity()!==identity)return false;const parsed=parseManagementDashboard(raw,actor,expectedManagementPeriod(attempt,today));if(!parsed){error.value='经营看板返回异常，请重试。';return false}data.value=preserveInvalidPartitions(parsed);return true}catch(caught){if(requestGeneration===generation&&actorIdentity()===identity)error.value=safeManagementDashboardError(caught);return false}finally{if(requestGeneration===generation&&actorIdentity()===identity){loading.value=false;refreshing.value=false}}})()
}
function clearFields(){delete fieldErrors.start_date;delete fieldErrors.end_date}
async function applyRange(){if(!allowed.value)return false;clearFields();if(!start.value&&!end.value){localError.value='';return load()}const validation=validateManagementRange(start.value,end.value,today);Object.assign(fieldErrors,validation);if(Object.keys(validation).length){error.value='';localError.value='请先修正日期范围。';return false}localError.value='';return load({start_date:start.value,end_date:end.value})}
function retry(){if(localError.value)return false;return load(lastAttempt)}
onMounted(()=>{if(allowed.value)void load();else loading.value=false})
</script>
<template>
  <section class="management-dashboard">
    <p v-if="!allowed" role="alert">仅正常状态的管理账号可查看经营看板。</p>
    <template v-else>
      <div class="dashboard-grid">
        <section class="overview-panel">
          <h2 class="section-title">经营总览</h2>
          <form class="period" data-testid="management-period-form" @submit.prevent="applyRange">
            <label>开始日期<input v-model="start" data-testid="management-start" type="date" :max="today" :disabled="loading||refreshing"><small v-if="fieldErrors.start_date">{{fieldErrors.start_date}}</small></label>
            <label>结束日期<input v-model="end" data-testid="management-end" type="date" :max="today" :disabled="loading||refreshing"><small v-if="fieldErrors.end_date">{{fieldErrors.end_date}}</small></label>
            <button :disabled="loading||refreshing">应用区间</button>
          </form>
          <p class="scope-note">统计范围完全由登录角色决定，页面不提交公司或门店覆盖参数。</p>
          <p v-if="localError" class="dashboard-error" role="alert">{{localError}}</p><LoadingSpinner :show="loading"/>
          <p v-if="refreshing" class="dashboard-status" role="status">正在刷新经营看板，当前已确认内容继续保留。</p>
          <p v-if="error" class="dashboard-error" role="alert">{{error}} <button data-testid="retry-management-dashboard" type="button" :disabled="loading||refreshing" @click="retry">重试当前区间</button></p>
          <template v-if="data">
            <p class="confirmed-period" data-testid="management-confirmed-period">统计区间：{{data.period.start_date}} 至 {{data.period.end_date}}</p>
            <div class="metrics" data-testid="management-metrics">
              <article><span>学员总数</span><strong>{{data.summary.student_total}}</strong></article><article><span>活跃学员</span><strong>{{data.summary.active_student_count}}</strong></article><article><span>新增学员</span><strong>{{data.summary.new_student_count}}</strong></article><article><span>课程量</span><strong>{{data.summary.course_count}}</strong></article><article><span>预约数</span><strong>{{data.summary.booking_count}}</strong></article><article><span>正式出勤率</span><strong>{{percent(data.summary.attendance.attendance_rate,'暂无正式出勤')}}</strong></article>
            </div>
            <p v-for="warning in data.warnings" :key="warning" class="partition-warning" role="status">{{warning}}</p>
            <section class="month-section"><h2>新增学员趋势</h2><p v-if="data.month_status==='invalid'" role="alert">新增学员趋势数据无法确认。</p><p v-else-if="data.month_status==='empty'">当前区间暂无新增学员</p><ul v-else><li v-for="item in data.new_students_by_month" :key="item.month">{{item.month}}新增 {{item.count}} 人</li></ul></section>
          </template>
        </section>

        <aside class="dashboard-side">
          <section class="management-alerts"><h2>待处理事项</h2><p v-if="alerts.loading">正在确认提醒状态…</p><p v-else-if="alerts.unreadCount>0">{{alerts.unreadCount}} 条提醒待查看</p><p v-else>进入提醒中心确认最新状态</p><router-link data-testid="management-alert-entry" to="/admin/alerts">进入提醒中心</router-link></section>
          <section class="scope-card"><h2>当前数据范围</h2><div><Icon name="shield-o" aria-hidden="true"/><p><strong>{{scopeLabel}}</strong><span>系统会按登录身份核验可见范围</span></p></div></section>
        </aside>
      </div>

      <template v-if="data">
        <section class="fact-section store-facts"><h2 class="section-title">门店经营事实</h2><p v-if="data.store_status==='invalid'" role="alert">门店统计数据无法确认。</p><div class="fact-table store-table" role="table"><div class="fact-head" role="row"><span>门店名称</span><span>课程量</span><span>预约数</span><span>正式出勤率</span><span>场地利用率</span></div><div v-for="store in data.stores" :key="store.store_id" class="fact-row" role="row"><strong>{{store.name}}</strong><span>{{store.course_count}}</span><span>{{store.booking_count}}</span><span>{{percent(store.attendance_rate,'暂无正式出勤')}}</span><span>{{percent(store.utilization_rate,'暂无可用场地时段')}}</span></div><p v-if="data.store_status==='empty'">当前范围暂无门店统计</p></div></section>
        <section class="fact-section trainer-facts"><h2 class="section-title">训练师授课量</h2><p v-if="data.trainer_status==='invalid'" role="alert">训练师授课量数据无法确认。</p><div class="fact-table trainer-table" role="table"><div class="fact-head" role="row"><span>训练师姓名</span><span>课程量</span><span>服务学员</span><span>平均评分</span></div><div v-for="trainer in data.trainer_ranking" :key="trainer.trainer_id" class="fact-row" role="row"><strong>{{trainer.name}}</strong><span>{{trainer.course_count}}</span><span>{{trainer.service_student_count}}</span><span>{{trainer.average_rating??'暂无评分'}}</span></div><p v-if="data.trainer_status==='empty'">暂无训练师统计</p></div></section>
        <section class="fact-section membership-facts"><h2 class="section-title">会员净消耗</h2><p class="membership-summary">会员净消耗：{{data.membership_consumption.count_units}} 次 · ¥{{(data.membership_consumption.stored_value_cents/100).toFixed(2)}}</p><div class="fact-table membership-table" role="table"><div class="fact-head" role="row"><span>净消耗课次</span><span>净消耗储值</span></div><div class="fact-row" role="row"><strong>{{data.membership_consumption.count_units}} 次</strong><span>¥{{(data.membership_consumption.stored_value_cents/100).toFixed(2)}}</span></div></div></section>
        <details class="visual-insights"><summary>查看图表分析</summary><div class="chart-columns"><section><h2>门店场地利用率柱状图</h2><FactChart data-testid="store-utilization-chart" type="bar" label="场地利用率（%）" :labels="storeLabels" :values="storeValues"/></section><section><h2>训练师授课量排名</h2><FactChart type="bar" label="授课场次" :labels="trainerLabels" :values="trainerValues"/></section></div></details>
      </template>
    </template>
  </section>
</template>
<style scoped>
.management-dashboard{display:grid;gap:14px;padding:20px 22px 28px;background:#f8f9fb;color:#17191d}.dashboard-grid{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:14px}.overview-panel,.dashboard-side>section,.fact-section,.visual-insights{border:1px solid #e5e7eb;border-radius:12px;background:#fff}.overview-panel{min-width:0;padding:20px}.section-title{position:relative;margin:0 0 14px;padding-left:14px;font-size:17px;font-weight:600;letter-spacing:-.02em}.section-title::before,.scope-card h2::before{position:absolute;left:0;top:.2em;width:3px;height:1.1em;border-radius:2px;background:#3b82f6;content:""}.period{display:flex;align-items:end;gap:12px;flex-wrap:wrap}.period label{display:grid;gap:6px;color:#343841;font-size:13px}.period input,.period button{min-height:40px;padding:8px 12px;border:1px solid #d9dde4;border-radius:8px;background:#fff}.period input{width:150px}.period button{margin-left:auto;padding-inline:24px;border-color:#111;background:#111;color:#fff;font-weight:600}.period small{max-width:150px;color:#b23c3c}.scope-note{margin:16px 0 12px;padding:11px 13px;border:1px solid #edf0f4;border-radius:8px;background:#f8f9fa;color:#69717f;font-size:13px}.dashboard-error,.dashboard-status,.partition-warning{padding:10px 12px;border-radius:8px;background:#fff3f3;color:#9b3232}.dashboard-status,.partition-warning{background:#fff9e8;color:#795d16}.confirmed-period{margin:12px 0;color:#323741;font-size:13px}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.metrics article{display:grid;gap:6px;min-height:84px;padding:13px 14px;border:1px solid #e5e7eb;border-radius:9px;background:#fff}.metrics span{font-size:13px}.metrics strong{color:#3b82f6;font-size:24px;font-weight:600;line-height:1.2}.month-section{margin-top:16px}.month-section h2{position:relative;margin:0 0 8px;padding-left:14px;font-size:16px}.month-section h2::before{position:absolute;left:0;top:.2em;width:3px;height:1.1em;border-radius:2px;background:#3b82f6;content:""}.month-section p,.month-section ul{margin:0;color:#4c535f;font-size:13px}.month-section ul{padding-left:18px}.dashboard-side{display:grid;grid-template-rows:auto 1fr;gap:14px}.dashboard-side>section{padding:20px}.dashboard-side h2{margin:0 0 14px;font-size:17px}.management-alerts{min-height:150px}.management-alerts p{margin:0 0 12px;color:#69717f;font-size:14px}.management-alerts a{font-size:13px;font-weight:600}.scope-card h2{position:relative;padding-left:14px}.scope-card>div{display:flex;gap:14px;align-items:flex-start}.scope-card .van-icon{display:grid;place-items:center;flex:0 0 40px;width:40px;height:40px;border:1px solid #dce6f7;border-radius:50%;color:#3b82f6;background:#f7faff;font-size:20px}.scope-card p{display:grid;gap:2px;margin:0}.scope-card strong{font-size:14px}.scope-card span{color:#717885;font-size:13px}.fact-section{padding:16px 20px}.fact-table{overflow:hidden;border:1px solid #e5e7eb;border-radius:8px}.fact-head,.fact-row{display:grid;align-items:center;min-height:42px}.store-table .fact-head,.store-table .fact-row{grid-template-columns:1.1fr repeat(4,1fr)}.trainer-table .fact-head,.trainer-table .fact-row{grid-template-columns:1.2fr repeat(3,1fr)}.membership-table .fact-head,.membership-table .fact-row{grid-template-columns:1fr 1fr}.fact-head{background:#f8f9fa;color:#3e444d;font-size:13px;font-weight:600}.fact-row{border-top:1px solid #eceef1;color:#59616d;font-size:13px}.fact-head span,.fact-row span,.fact-row strong{padding:9px 14px;border-right:1px solid #eceef1;text-align:center}.fact-head span:first-child,.fact-row strong{text-align:left}.fact-head span:last-child,.fact-row span:last-child{border-right:0}.fact-table>p{margin:0;padding:16px;text-align:center;color:#7b828d;font-size:13px}.membership-summary{position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap}.visual-insights{padding:14px 18px}.visual-insights summary{cursor:pointer;font-size:14px;font-weight:600}.chart-columns{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}.chart-columns>section{padding:16px;border:1px solid #e5e7eb;border-radius:10px}.chart-columns h2{font-size:16px}@media(max-width:1040px){.dashboard-grid{grid-template-columns:1fr}.dashboard-side{grid-template-columns:1fr 1fr;grid-template-rows:auto}.period button{margin-left:0}}@media(max-width:720px){.management-dashboard{padding:14px}.dashboard-side,.metrics,.chart-columns{grid-template-columns:1fr 1fr}.fact-table{overflow-x:auto}.fact-head,.fact-row{min-width:680px}.membership-table .fact-head,.membership-table .fact-row{min-width:0}}@media(max-width:520px){.overview-panel,.dashboard-side>section,.fact-section{padding:16px}.period{display:grid;grid-template-columns:1fr 1fr}.period label,.period input{width:100%}.period button{grid-column:1/-1}.metrics,.dashboard-side,.chart-columns{grid-template-columns:1fr}.metrics article{min-height:74px}.section-title{font-size:16px}}
</style>
