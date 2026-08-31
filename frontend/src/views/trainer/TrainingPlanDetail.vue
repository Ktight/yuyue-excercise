<script setup lang="ts">
import axios from 'axios'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'

import { studentsApi, type StudentProfile } from '@/api/modules/members'
import { trainingPlansApi, type TrainingPlan, type TrainingPlanStatus } from '@/api/modules/trainingPlans'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import TrainerPageScaffold from '@/components/trainer/TrainerPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'

const route=useRoute(),router=useRouter(),auth=useAuthStore()
const studentId=computed(()=>String(route.params.id??'')),isTrainer=computed(()=>auth.user?.role==='trainer')
const student=ref<StudentProfile>(),studentLoading=ref(false),studentRefreshing=ref(false),studentError=ref('')
const rawPlans=ref<TrainingPlan[]>([]),listLoading=ref(false),listRefreshing=ref(false),listError=ref(''),statusFilter=ref<''|TrainingPlanStatus>('')
const selectedId=ref(''),detail=ref<TrainingPlan>(),detailPlanId=ref(''),detailLoading=ref(false),detailRefreshing=ref(false),detailError=ref(''),linkedError=ref('')
const actionBusy=ref(false),actionFeedback=ref('')
let studentGeneration=0,listGeneration=0,detailGeneration=0
const linkedLimit=20

const currentWriter=computed(()=>isTrainer.value&&String(student.value?.id)===studentId.value&&student.value?.status==='active'&&student.value.account.status==='active'&&String(student.value.primary_trainer?.id)===String(auth.user?.id))
const plans=computed(()=>rawPlans.value.filter(item=>String(item.student_id)===studentId.value&&(String(item.trainer_id)===String(auth.user?.id)||currentWriter.value)))
const selectedSummary=computed(()=>plans.value.find(item=>item.id===selectedId.value)??null)
const selected=computed(()=>detailPlanId.value===selectedId.value&&detail.value?detail.value:selectedSummary.value)
const canMaintainSelected=computed(()=>Boolean(selected.value&&currentWriter.value&&String(selected.value.trainer_id)===String(auth.user?.id)&&selected.value.status!=='completed'))
const linked=computed(()=>detailPlanId.value===selectedId.value?detail.value?.linked_records:undefined)
const currentPlans=computed(()=>plans.value.filter(item=>item.status==='active'))
const historicalPlans=computed(()=>plans.value.filter(item=>item.status!=='active'))
const statusText=(status:unknown)=>({active:'进行中',paused:'已暂停',completed:'已完成'} as Record<string,string>)[String(status)]??'状态待确认'

function safeCode(error:unknown){return axios.isAxiosError(error)&&typeof error.response?.data?.error?.code==='string'?error.response.data.error.code:''}
function safeReadError(error:unknown,noun:string){if(axios.isAxiosError(error)&&!error.response)return `无法连接服务器，${noun}暂时无法读取。`;const status=axios.isAxiosError(error)?error.response?.status:0;if(status===403)return `当前账号无权读取${noun}。`;if(status===404)return `${noun}不存在或已不可访问。`;return `${noun}暂时无法读取，请稍后重试。`}
function actionError(error:unknown){const known:Record<string,string>={active_training_plan_exists:'该学员已有另一份进行中的训练规划，已刷新当前事实。',training_plan_completed:'该规划已完成，只能查看历史。',training_plan_not_pausable:'规划当前不能暂停，已刷新状态。',training_plan_not_resumable:'规划当前不能恢复，已刷新状态。',training_plan_not_completable:'规划当前不能完成，已刷新状态。',student_disabled:'学员或账号已停用，规划已转为只读。'};const code=safeCode(error);if(known[code])return known[code];if(axios.isAxiosError(error)&&!error.response)return '无法连接服务器，本次操作未完成。';const status=axios.isAxiosError(error)?error.response?.status:0;if(status===403)return '负责关系或权限已变化，本次操作未完成。';if(status===404)return '规划不存在或已不可访问，已尝试刷新。';if(status===409)return '规划状态已变化，本次操作未完成并已尝试刷新。';return '训练规划操作失败，请稍后重试。'}

async function loadStudent(background=false){const requested=studentId.value,generation=++studentGeneration;if(background)studentRefreshing.value=true;else studentLoading.value=true;studentError.value='';try{const value=await studentsApi.getDetail(requested);if(generation!==studentGeneration||requested!==studentId.value)return false;student.value=value;return true}catch(error){if(generation===studentGeneration)studentError.value=safeReadError(error,'学员资料');return false}finally{if(generation===studentGeneration){studentLoading.value=false;studentRefreshing.value=false}}}
async function loadList(background=false){const requested=studentId.value,generation=++listGeneration;if(background)listRefreshing.value=true;else listLoading.value=true;listError.value='';try{const params:{student_id:number;status?:TrainingPlanStatus}={student_id:Number(requested)};if(statusFilter.value)params.status=statusFilter.value;const value=await trainingPlansApi.list(params);if(generation!==listGeneration||requested!==studentId.value)return false;rawPlans.value=value.filter(item=>String(item.student_id)===requested);return true}catch(error){if(generation===listGeneration)listError.value=safeReadError(error,'训练规划列表');return false}finally{if(generation===listGeneration){listLoading.value=false;listRefreshing.value=false}}}
async function loadDetail(id=selectedId.value,offset=0,background=false){if(!id||!plans.value.some(item=>item.id===id))return false;const requestedStudent=studentId.value,generation=++detailGeneration;if(id!==detailPlanId.value){detail.value=undefined;detailPlanId.value=''}if(background&&detail.value)detailRefreshing.value=true;else detailLoading.value=true;detailError.value='';linkedError.value='';try{const value=await trainingPlansApi.get(id,{linked_records_limit:linkedLimit,linked_records_offset:offset});if(generation!==detailGeneration||requestedStudent!==studentId.value||id!==selectedId.value)return false;if(String(value.student_id)!==requestedStudent){detailError.value='训练规划归属异常，已阻止显示。';return false}detail.value=value;detailPlanId.value=id;if(!value.linked_records)linkedError.value='关联课时尚未同步，请重试。';return true}catch(error){if(generation===detailGeneration){detailError.value=safeReadError(error,'训练规划详情');linkedError.value='关联课时暂时无法读取，请重试。'}return false}finally{if(generation===detailGeneration){detailLoading.value=false;detailRefreshing.value=false}}}
async function choose(id:string){if(actionBusy.value||id===selectedId.value)return;selectedId.value=id;await loadDetail(id,0)}
async function initialize(){studentGeneration++;listGeneration++;detailGeneration++;student.value=undefined;rawPlans.value=[];selectedId.value='';detail.value=undefined;detailPlanId.value='';studentError.value='';listError.value='';detailError.value='';linkedError.value='';actionFeedback.value='';if(!isTrainer.value)return;await Promise.all([loadStudent(),loadList()]);const first=plans.value.find(item=>item.status==='active')??plans.value[0];if(first){selectedId.value=first.id;await loadDetail(first.id,0)}}
async function refreshList(){if(actionBusy.value)return;const previous=selectedId.value;const ok=await loadList(true);if(!ok)return;const next=plans.value.find(item=>item.id===previous)??plans.value.find(item=>item.status==='active')??plans.value[0];selectedId.value=next?.id??'';if(next)await loadDetail(next.id,next.id===previous?(linked.value?.offset??0):0,true);else{detail.value=undefined;detailPlanId.value=''}}
async function changeStatusFilter(){selectedId.value='';detail.value=undefined;detailPlanId.value='';await loadList();const first=plans.value[0];if(first){selectedId.value=first.id;await loadDetail(first.id,0)}}
async function pageLinked(direction:-1|1){const page=linked.value;if(!page||detailLoading.value||detailRefreshing.value)return;const next=page.offset+direction*page.limit;if(next<0||next>=page.total)return;await loadDetail(selectedId.value,next,true)}

function sourceStatusAllowed(kind:'pause'|'resume'|'complete',status:TrainingPlanStatus){return kind==='pause'?status==='active':kind==='resume'?status==='paused':status==='active'||status==='paused'}
async function reconcileAfterAction(targetId:string){await Promise.all([loadStudent(true),loadList(true)]);const target=plans.value.find(item=>item.id===targetId);const next=target??plans.value.find(item=>item.status==='active')??plans.value[0];selectedId.value=next?.id??'';if(next)await loadDetail(next.id,0,true)}
async function transition(kind:'pause'|'resume'|'complete'){
  const before=selected.value;if(actionBusy.value||!before||!canMaintainSelected.value||!sourceStatusAllowed(kind,before.status))return
  actionBusy.value=true;actionFeedback.value=''
  try{await showConfirmDialog({title:kind==='pause'?'确认暂停训练规划':kind==='resume'?'确认恢复训练规划':'确认完成训练规划',message:kind==='complete'?'完成后不可恢复或继续编辑。':'请确认按最新训练事实变更规划状态。'})}catch{actionBusy.value=false;return}
  try{
    const [freshStudent,freshPlan]=await Promise.all([studentsApi.getDetail(studentId.value),trainingPlansApi.get(before.id,{linked_records_limit:linkedLimit,linked_records_offset:0})])
    student.value=freshStudent;detail.value=freshPlan;detailPlanId.value=freshPlan.id
    if(!currentWriter.value||String(freshPlan.student_id)!==studentId.value||String(freshPlan.trainer_id)!==String(auth.user?.id)||!sourceStatusAllowed(kind,freshPlan.status)){actionFeedback.value='规划状态、学员状态或负责关系已变化，当前操作已取消。';return}
    const updated=await trainingPlansApi[kind](freshPlan.id);rawPlans.value=rawPlans.value.map(item=>item.id===updated.id?updated:item);detail.value={...updated,linked_records:freshPlan.linked_records};detailPlanId.value=updated.id;showToast('规划状态已更新');await reconcileAfterAction(updated.id)
  }catch(error){actionFeedback.value=actionError(error);if(axios.isAxiosError(error)&&[403,404,409].includes(error.response?.status??0))await reconcileAfterAction(before.id)}finally{actionBusy.value=false}
}

watch(studentId,initialize,{immediate:true})
</script>

<template>
  <TrainerPageScaffold page-id="T09" available title="训练规划详情" kicker="负责学员" description="查看当前与历史规划、真实进度和已关联课时。" back-to="/trainer/students">
    <p v-if="!isTrainer" class="pending-note">仅训练师可查看训练规划。</p>
    <template v-else>
      <section class="panel stack" data-testid="plan-list-section">
        <div class="toolbar"><label>规划状态<select v-model="statusFilter" data-testid="plan-status-filter" @change="changeStatusFilter"><option value="">全部状态</option><option value="active">进行中</option><option value="paused">已暂停</option><option value="completed">已完成</option></select></label><button type="button" :disabled="listLoading||listRefreshing||actionBusy" @click="refreshList">刷新列表</button><router-link v-if="currentWriter&&currentPlans.length===0&&!listLoading" data-testid="plan-create" :to="`/trainer/students/${studentId}/training-plans/edit`">新建规划</router-link></div>
        <LoadingSpinner :show="listLoading" text="加载训练规划…"/><p v-if="listRefreshing">正在刷新训练规划列表…</p><p v-if="listError" class="pending-note" role="alert">{{listError}} <button type="button" @click="refreshList">重试列表</button></p>
        <p v-if="studentLoading">正在核对负责关系…</p><p v-if="studentRefreshing">正在刷新负责关系…</p><p v-if="studentError" class="pending-note">{{studentError}} <button type="button" @click="loadStudent(true)">重试学员资料</button></p>
        <div v-if="!listLoading&&!plans.length&&!listError" class="empty"><div><strong>该学员暂无训练规划</strong><p v-if="currentWriter">当前主要训练师可以创建第一份规划。</p></div></div>
        <template v-else><div v-if="currentPlans.length" class="list"><h2>当前规划</h2><button v-for="item in currentPlans" :key="item.id" :data-testid="`plan-select-${item.id}`" type="button" :disabled="item.id===selectedId||actionBusy" @click="choose(item.id)">{{item.title}} · {{statusText(item.status)}}</button></div><div v-if="historicalPlans.length" class="list"><h2>历史规划</h2><button v-for="item in historicalPlans" :key="item.id" :data-testid="`plan-select-${item.id}`" type="button" :disabled="item.id===selectedId||actionBusy" @click="choose(item.id)">{{item.title}} · {{statusText(item.status)}}</button></div></template>
      </section>

      <div v-if="selected" class="split">
        <section class="stack">
          <article class="panel"><p v-if="detailLoading">正在读取规划详情…</p><p v-if="detailRefreshing">正在刷新规划详情…</p><p v-if="detailError" class="pending-note" role="alert">{{detailError}} <button type="button" @click="loadDetail(selectedId,linked?.offset??0,true)">重试详情</button></p><div class="toolbar" style="justify-content:space-between"><div><h2>{{selected.title}}</h2><small>{{selected.student_name}} · {{selected.trainer_name}}</small></div><span class="status-chip">{{statusText(selected.status)}}</span></div><p>{{selected.goal_description}}</p><div class="toolbar"><span v-for="tag in selected.focus_tags" :key="tag" class="status-chip">{{tag}}</span></div><p v-if="!canMaintainSelected" class="hint">历史规划只读；只有当前主要训练师可维护。</p></article>
          <article class="panel" data-testid="linked-records-section"><h2>已关联课时<span v-if="linked">（{{linked.total}}）</span></h2><p v-if="detailLoading">正在读取关联课时…</p><p v-if="linkedError" class="pending-note">{{linkedError}} <button type="button" @click="loadDetail(selectedId,linked?.offset??0,true)">重试关联课时</button></p><div v-if="linked?.results.length" class="list"><router-link v-for="record in linked.results" :key="record.id" class="row" :to="`/trainer/records/${record.id}`"><div><strong>第 {{record.session_number}} 次 · {{record.theme}}</strong><small>{{record.class_date}}</small></div><b>{{record.completion_rating??'未评分'}}</b></router-link></div><div v-else-if="linked&&!linkedError" class="empty"><p>暂无已关联课时</p></div><div v-if="linked" class="toolbar"><button type="button" :disabled="linked.offset<=0||detailRefreshing" @click="pageLinked(-1)">上一页</button><span>{{linked.offset+1}}–{{Math.min(linked.offset+linked.limit,linked.total)}} / {{linked.total}}</span><button data-testid="linked-next" type="button" :disabled="linked.offset+linked.limit>=linked.total||detailRefreshing" @click="pageLinked(1)">下一页</button></div></article>
        </section>
        <aside class="stack"><section class="panel"><h2>规划摘要</h2><div class="list"><div class="row"><span>有效周期</span><b>{{selected.start_date}} 至 {{selected.end_date}}</b></div><div class="row"><span>每周目标</span><b>{{selected.target_frequency_per_week}} 次</b></div><div class="row"><span>下一课次序号</span><b>{{selected.next_session_number}}</b></div><div class="row"><span>完成进度</span><b>{{selected.progress.completed_sessions}}/{{selected.progress.target_sessions}}（{{selected.progress.progress_percentage}}%）</b></div><div class="row"><span>平均评分</span><b>{{selected.progress.average_rating??'暂无评分'}}</b></div></div><h3>评分周趋势</h3><div v-if="selected.progress.rating_trend.length" class="list"><div v-for="point in selected.progress.rating_trend" :key="point.week_start" class="row"><span>{{point.week_start}}</span><b>完成 {{point.completed_sessions}} 次 · 平均评分 {{point.average_rating??'暂无'}}</b></div></div><p v-else>暂无评分趋势</p></section>
          <section class="panel"><h2>可用动作</h2><p v-if="actionFeedback" class="pending-note" role="status">{{actionFeedback}}</p><div v-if="canMaintainSelected" class="stack"><button data-testid="plan-edit" type="button" :disabled="actionBusy" @click="router.push(`/trainer/students/${studentId}/training-plans/${selected.id}/edit`)">编辑规划</button><button v-if="selected.status==='active'" data-testid="plan-pause" type="button" :disabled="actionBusy" @click="transition('pause')">暂停规划</button><button v-if="selected.status==='paused'" data-testid="plan-resume" type="button" :disabled="actionBusy" @click="transition('resume')">恢复规划</button><button v-if="selected.status==='active'||selected.status==='paused'" data-testid="plan-complete" type="button" :disabled="actionBusy" @click="transition('complete')">完成规划</button></div><p v-else-if="selected.status==='completed'">已完成是不可逆终态，仅可查看历史事实。</p></section>
        </aside>
      </div>
    </template>
  </TrainerPageScaffold>
</template>
