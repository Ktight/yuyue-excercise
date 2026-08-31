<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showToast } from 'vant'

import { attendanceApi, type Attendance, type AttendanceStatus } from '@/api/modules/attendance'
import { bookingApi, schedulesApi, type CourseBooking, type CourseSchedule } from '@/api/modules/courses'
import { classRecordsApi, type ClassRecord } from '@/api/modules/training'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import { useAuthStore } from '@/stores/auth'

const route=useRoute(),router=useRouter(),auth=useAuthStore()
const scheduleId=String(route.params.scheduleId??route.params.id)
const scheduleLoading=ref(true),scheduleRefreshing=ref(false),scheduleError=ref('')
const bookingsLoading=ref(true),bookingsError=ref(''),attendanceLoading=ref(true),attendanceError=ref('')
const bookingsReady=ref(false),attendanceReady=ref(false)
const recordsLoading=ref(true),recordsError=ref(''),attendanceWriting=ref(false)
const operationSuccess=ref(''),operationError=ref('')
const schedule=ref<CourseSchedule|null>(null),bookings=ref<CourseBooking[]>([]),attendances=ref<Attendance[]>([]),records=ref<ClassRecord[]>([])
const choices=ref<Record<string,AttendanceStatus>>({})
const correction=ref<{attendance:Attendance;nextStatus:AttendanceStatus;reason:string}|null>(null)
let scheduleGeneration=0,bookingsGeneration=0,attendanceGeneration=0,recordsGeneration=0

const statusLabels:Record<AttendanceStatus,string>={present:'出勤',late:'迟到',absent:'缺席',leave:'请假'}
const validStatuses=new Set<AttendanceStatus>(['present','late','absent','leave'])
const attendanceByBooking=computed(()=>new Map(attendances.value.map(item=>[item.booking_id,item])))
const recordByAttendance=computed(()=>new Map(records.value.map(item=>[item.attendance_id,item])))
const activeBookings=computed(()=>bookings.value.filter(item=>item.status==='booked'))
const registeredCount=computed(()=>activeBookings.value.filter(item=>attendanceByBooking.value.has(item.id)).length)
const presentLateCount=computed(()=>activeBookings.value.filter(item=>['present','late'].includes(attendanceByBooking.value.get(item.id)?.status??'')).length)
const progress=computed(()=>activeBookings.value.length?Math.round(registeredCount.value/activeBookings.value.length*100):0)
const newEntryCount=computed(()=>activeBookings.value.filter(item=>!attendanceByBooking.value.has(item.id)).length)
const factsAvailable=computed(()=>Boolean(schedule.value&&bookingsReady.value&&attendanceReady.value))
const factsReady=computed(()=>Boolean(factsAvailable.value&&!scheduleLoading.value&&!scheduleRefreshing.value&&!scheduleError.value&&!bookingsLoading.value&&!attendanceLoading.value&&!bookingsError.value&&!attendanceError.value))
const canOperate=computed(()=>Boolean(auth.user?.role==='trainer'&&schedule.value?.status==='published'&&String(schedule.value.trainer_id)===String(auth.user.id)&&Date.now()>=new Date(schedule.value.starts_at).getTime()))
const scheduleEnded=()=>Boolean(schedule.value&&Date.now()>=new Date(schedule.value.ends_at).getTime())
const isAbsence=(status:string)=>status==='absent'||status==='leave'
const readOnlyReason=computed(()=>{if(scheduleLoading.value)return'';if(!schedule.value)return'场次事实尚未成功读取，不能点名。';if(auth.user?.role!=='trainer')return'仅授课训练师可在开课后点名。';if(String(schedule.value.trainer_id)!==String(auth.user.id))return'仅当前场次的授课训练师可点名。';if(schedule.value.status!=='published')return'当前场次不是可点名状态。';if(Date.now()<new Date(schedule.value.starts_at).getTime())return'课程尚未开始，暂不能点名。';return''})

const errorMessages:Record<string,string>={manual_attendance_too_early:'课程尚未开始，暂不能签到',booking_not_active:'已取消预约不能签到',schedule_not_attendable:'当前场次不能登记签到',student_account_disabled:'学员账号已停用',student_disabled:'学员档案已停用',attendance_requires_correction:'已有签到；不同状态必须填写原因更正',membership_balance_changed:'会员余额已经变化，整批未写入',schedule_cancelled:'已取消场次不能更正签到',attendance_has_class_record:'已有课时档案，不能更正为缺席或请假',membership_balance_insufficient:'会员次数或储值余额不足，整批未写入',permission_denied:'只能操作本人授课场次'}
function envelope(error:unknown){if(!axios.isAxiosError(error))return{} as {status?:number;code?:string};return{status:error.response?.status,code:error.response?.data?.error?.code}}
function businessError(error:unknown,fallback:string){const value=envelope(error);if(value.code&&errorMessages[value.code])return errorMessages[value.code];const fixed:Record<number,string>={400:'请求内容不正确，请检查后重试',401:'会话已失效，请重新登录',403:'当前范围无权执行此操作',404:'场次或签到记录不存在，或已不可见',409:'签到事实已变化，请刷新后重试',500:'服务暂时不可用，请稍后重试'};return fixed[value.status??0]??(value.status?'服务暂时不可用，请稍后重试':fallback)}
function scheduleReadError(error:unknown){const value=envelope(error),fixed:Record<number,string>={401:'会话已失效，请重新登录。',403:'当前范围无权查看该场次。',404:'场次不存在或已不在当前范围。'};return fixed[value.status??0]??(value.status?'场次服务暂时不可用，请稍后重试。':'网络连接失败，暂时无法读取场次。')}
function deductionText(item?:Attendance){if(!item||!item.deduction_type||!item.deducted_at)return'未扣减';if(item.deduction_type==='stored_value')return`已扣 ¥${(item.deduction_value/100).toFixed(2)}`;if(item.deduction_type==='count')return`已扣 ${item.deduction_value} 次`;return'权益扣减状态暂时无法识别'}
function holdText(item:CourseBooking){const labels={none:'无需预占',held:'已预占，尚未扣减',released:'预占已释放',consumed:'预占已核销'} as const;return labels[item.hold_status]??'权益状态暂时无法识别'}
function resetChoices(){const existing=new Map(attendances.value.map(item=>[item.booking_id,item.status]));const next={...choices.value};for(const item of activeBookings.value)next[item.id]=existing.get(item.id)??(validStatuses.has(next[item.id])?next[item.id]:'present');choices.value=next}
function upsertAttendances(items:Attendance[]){const map=new Map(attendances.value.map(item=>[item.id,item]));for(const item of items)map.set(item.id,item);attendances.value=[...map.values()];resetChoices()}

async function loadSchedule(background=false){const generation=++scheduleGeneration;if(background)scheduleRefreshing.value=true;else scheduleLoading.value=true;scheduleError.value='';try{const item=await schedulesApi.getDetail(scheduleId);if(generation===scheduleGeneration)schedule.value=item;return generation===scheduleGeneration}catch(error){if(generation===scheduleGeneration)scheduleError.value=scheduleReadError(error);return false}finally{if(generation===scheduleGeneration){scheduleLoading.value=false;scheduleRefreshing.value=false}}}
async function loadBookings(){const generation=++bookingsGeneration;bookingsLoading.value=true;bookingsError.value='';try{const items=await bookingApi.getScheduleBookings(scheduleId);if(generation===bookingsGeneration){bookings.value=items;bookingsReady.value=true;resetChoices()}return generation===bookingsGeneration}catch{if(generation===bookingsGeneration)bookingsError.value='预约名单暂时无法读取，可重试名单。';return false}finally{if(generation===bookingsGeneration)bookingsLoading.value=false}}
async function loadAttendances(){const generation=++attendanceGeneration;attendanceLoading.value=true;attendanceError.value='';try{const items=await attendanceApi.getScheduleAttendances(scheduleId);if(generation===attendanceGeneration){attendances.value=items;attendanceReady.value=true;resetChoices()}return generation===attendanceGeneration}catch{if(generation===attendanceGeneration)attendanceError.value='签到事实暂时无法读取，可重试签到事实。';return false}finally{if(generation===attendanceGeneration)attendanceLoading.value=false}}
async function loadRecords(){const generation=++recordsGeneration;recordsLoading.value=true;recordsError.value='';try{const items=await classRecordsApi.list({schedule_id:Number(scheduleId)});if(generation===recordsGeneration)records.value=items;return generation===recordsGeneration}catch{if(generation===recordsGeneration)recordsError.value='课时档案关联暂时无法读取；危险更正前请重试档案事实。';return false}finally{if(generation===recordsGeneration)recordsLoading.value=false}}
async function refreshAttendanceFacts(){const [scheduleOk,bookingsOk,attendanceOk,recordsOk]=await Promise.all([loadSchedule(true),loadBookings(),loadAttendances(),loadRecords()]);return scheduleOk&&bookingsOk&&attendanceOk&&recordsOk}
async function rereadAfterConflict(draft:Record<string,AttendanceStatus>){const [scheduleOk,bookingsOk,attendanceOk,recordsOk]=await Promise.all([loadSchedule(true),loadBookings(),loadAttendances(),loadRecords()]);for(const item of activeBookings.value){if(!attendanceByBooking.value.has(item.id)&&validStatuses.has(draft[item.id]))choices.value[item.id]=draft[item.id]}return scheduleOk&&bookingsOk&&attendanceOk&&recordsOk}

function changeStatus(bookingItem:CourseBooking,event:Event){if(attendanceWriting.value||!canOperate.value||!factsReady.value)return;const nextStatus=(event.target as HTMLSelectElement).value as AttendanceStatus;const existing=attendanceByBooking.value.get(bookingItem.id);if(!validStatuses.has(nextStatus)||isAbsence(nextStatus)&&!scheduleEnded()){choices.value[bookingItem.id]=existing?.status??'present';operationError.value=isAbsence(nextStatus)?'课程结束后才能登记缺席或请假。':'';return}choices.value[bookingItem.id]=nextStatus;if(!existing||existing.status===nextStatus){if(correction.value?.attendance.id===existing?.id)correction.value=null;return}if(['present','late'].includes(existing.status)&&isAbsence(nextStatus)&&(recordsLoading.value||Boolean(recordsError.value))){choices.value[bookingItem.id]=existing.status;operationError.value='档案事实尚未确认，危险更正前请重试档案事实。';return}if(['present','late'].includes(existing.status)&&isAbsence(nextStatus)&&recordByAttendance.value.has(existing.id)){choices.value[bookingItem.id]=existing.status;operationError.value='已有课时档案，不能更正为缺席或请假。';showToast(operationError.value);return}correction.value={attendance:existing,nextStatus,reason:''}}
function cancelCorrection(){if(attendanceWriting.value)return;if(correction.value)choices.value[correction.value.attendance.booking_id]=correction.value.attendance.status;correction.value=null}

async function batchCheckIn(){if(attendanceWriting.value||!canOperate.value||!factsReady.value)return;const draft={...choices.value};const entries=activeBookings.value.filter(item=>!attendanceByBooking.value.has(item.id)).map(item=>({booking_id:Number(item.id),status:choices.value[item.id]}));if(!entries.length){showToast('当前没有待登记的预约');return}if(entries.some(item=>isAbsence(item.status))&&!scheduleEnded()){operationError.value='课程结束后才能登记缺席或请假。';return}if(entries.some(item=>!Number.isInteger(item.booking_id)||item.booking_id<1||!validStatuses.has(item.status))||new Set(entries.map(item=>item.booking_id)).size!==entries.length){showToast('签到选择无效，请刷新后重试');return}attendanceWriting.value=true;operationError.value='';operationSuccess.value='';try{const results=await attendanceApi.batchCheckIn(scheduleId,entries);upsertAttendances(results);operationSuccess.value=`已整批登记 ${results.length} 人。`;showToast(`已整批登记 ${results.length} 人`);if(!await refreshAttendanceFacts())operationSuccess.value='整批登记已成功，权益或名单刷新失败，可重试。'}catch(error){const value=envelope(error);operationError.value=businessError(error,'批量签到失败，整批未写入');showToast(operationError.value);if([404,409].includes(value.status??0)&&!await rereadAfterConflict(draft))operationError.value=`${operationError.value}；最新签到事实暂时无法确认，请重试。`}finally{attendanceWriting.value=false}}
async function submitCorrection(){const current=correction.value;if(attendanceWriting.value||!current||!canOperate.value||!factsReady.value)return;if(current.attendance.status===current.nextStatus){correction.value=null;return}const reason=current.reason.trim();if(!reason){showToast('更正为不同状态必须填写原因');return}if(isAbsence(current.nextStatus)&&!scheduleEnded()){operationError.value='课程结束后才能登记缺席或请假。';return}if(['present','late'].includes(current.attendance.status)&&isAbsence(current.nextStatus)&&(recordsLoading.value||Boolean(recordsError.value))){operationError.value='档案事实尚未确认，危险更正前请重试档案事实。';return}if(['present','late'].includes(current.attendance.status)&&isAbsence(current.nextStatus)&&recordByAttendance.value.has(current.attendance.id)){operationError.value='已有课时档案，不能更正为缺席或请假。';showToast(operationError.value);return}const draft={...choices.value};attendanceWriting.value=true;operationError.value='';operationSuccess.value='';try{const result=await attendanceApi.correct(current.attendance.id,current.nextStatus,reason);upsertAttendances([result]);correction.value=null;operationSuccess.value=`签到已更正为${statusLabels[result.status]}。`;showToast(operationSuccess.value);if(!await refreshAttendanceFacts())operationSuccess.value=`签到已更正为${statusLabels[result.status]}，权益或名单刷新失败，可重试。`}catch(error){const value=envelope(error);operationError.value=businessError(error,'签到更正失败');showToast(operationError.value);if([404,409].includes(value.status??0)&&!await rereadAfterConflict(draft))operationError.value=`${operationError.value}；最新签到事实暂时无法确认，请重试。`}finally{attendanceWriting.value=false}}

onMounted(()=>{void loadSchedule();void loadBookings();void loadAttendances();void loadRecords()})
defineExpose({loadSchedule,loadBookings,loadAttendances,loadRecords,batchCheckIn,submitCorrection,correction,choices})
</script>

<template>
  <section class="checkin-page">
    <header><div><h1>{{schedule?.course_name??'课程签到'}}</h1><p>{{schedule?`${schedule.store_name} / ${schedule.room_name}`:''}}</p></div><strong>已登记 {{registeredCount}}/{{activeBookings.length}} 人 · 出勤或迟到 {{presentLateCount}} 人</strong></header>
    <p class="contract-note">预约仅预占权益；登记出勤或迟到时才实际扣减，缺席或请假会释放预占。</p>
    <van-progress :percentage="progress" color="#38845a"/>
    <LoadingSpinner :show="scheduleLoading"/>
    <p v-if="scheduleError" class="state-error" role="alert">{{scheduleError}} <button type="button" :disabled="scheduleRefreshing" @click="loadSchedule(true)">重试场次</button></p>
    <p v-if="readOnlyReason" class="state-error" role="alert">{{readOnlyReason}} <button type="button" @click="router.push(`/trainer/schedule/${scheduleId}`)">返回场次详情</button></p>
    <p v-if="bookingsError" class="state-error" role="alert">{{bookingsError}} <button type="button" :disabled="bookingsLoading||attendanceWriting" @click="loadBookings">重试名单</button></p>
    <p v-if="attendanceError" class="state-error" role="alert">{{attendanceError}} <button type="button" :disabled="attendanceLoading||attendanceWriting" @click="loadAttendances">重试签到事实</button></p>
    <p v-if="recordsError" class="state-warning" role="status">{{recordsError}} <button type="button" :disabled="recordsLoading" @click="loadRecords">重试档案关联</button></p>
    <p v-if="operationSuccess" class="state-success" role="status">{{operationSuccess}}</p><p v-if="operationError" class="state-error" role="alert">{{operationError}}</p>
    <EmptyState v-if="factsAvailable&&!activeBookings.length" title="本场暂无有效预约"/>
    <div v-if="factsAvailable" class="roster">
      <div v-for="bookingItem in activeBookings" :key="bookingItem.id" class="student-row">
        <strong>{{bookingItem.student.name}}</strong>
        <select :value="choices[bookingItem.id]" :disabled="!canOperate||!factsReady||attendanceWriting" :aria-label="`${bookingItem.student.name}签到状态`" @change="changeStatus(bookingItem,$event)"><option v-for="(text,value) in statusLabels" :key="value" :value="value" :disabled="isAbsence(value)&&!scheduleEnded()">{{text}}</option></select>
        <span :class="attendanceByBooking.get(bookingItem.id)?.status??'pending'">{{attendanceByBooking.has(bookingItem.id)?statusLabels[attendanceByBooking.get(bookingItem.id)!.status]:'待登记'}}</span>
        <small>{{deductionText(attendanceByBooking.get(bookingItem.id))}} · {{holdText(bookingItem)}}<template v-if="attendanceByBooking.get(bookingItem.id)?.checked_in_at"> · {{new Date(attendanceByBooking.get(bookingItem.id)!.checked_in_at!).toLocaleString('zh-CN')}}</template></small>
        <button v-if="!recordsError&&attendanceByBooking.get(bookingItem.id)&&['present','late'].includes(attendanceByBooking.get(bookingItem.id)!.status)" type="button" :disabled="recordsLoading||attendanceWriting" @click="router.push(recordByAttendance.get(attendanceByBooking.get(bookingItem.id)!.id)?`/trainer/records/${recordByAttendance.get(attendanceByBooking.get(bookingItem.id)!.id)!.id}`:`/trainer/records/create?attendance_id=${attendanceByBooking.get(bookingItem.id)!.id}&schedule_id=${scheduleId}`)">{{recordByAttendance.has(attendanceByBooking.get(bookingItem.id)!.id)?'查看档案':'记录课时'}}</button>
      </div>
    </div>
    <form v-if="correction&&canOperate&&factsReady" class="correction-panel" @submit.prevent="submitCorrection"><h2>更正 {{correction.attendance.student_name}} 的签到</h2><p>{{statusLabels[correction.attendance.status]}} → {{statusLabels[correction.nextStatus]}}</p><textarea v-model="correction.reason" :disabled="attendanceWriting" required aria-label="签到更正原因" placeholder="填写非空更正原因；系统将保留前后快照"></textarea><div><van-button type="primary" native-type="submit" :loading="attendanceWriting" :disabled="attendanceWriting">确认更正</van-button><van-button plain type="default" :disabled="attendanceWriting" @click="cancelCorrection">取消</van-button></div></form>
    <div v-if="canOperate&&factsReady" class="sticky-action"><span>待登记 {{newEntryCount}} 人；所有选择将整批成功或整批回滚</span><div><van-button v-if="presentLateCount" plain type="primary" :disabled="attendanceWriting" @click="router.push(`/trainer/batch-record/${scheduleId}`)">批量建档</van-button><van-button type="primary" :loading="attendanceWriting" :disabled="attendanceWriting||!newEntryCount" @click="batchCheckIn">整批提交</van-button></div></div>
  </section>
</template>

<style scoped>
.checkin-page { padding: 28px 24px calc(96px + env(safe-area-inset-bottom)); max-width: 980px; margin: auto; overflow-x:hidden; color:#111; font-family:Inter,"Microsoft YaHei",sans-serif; }.checkin-page header { display: flex; justify-content: space-between; align-items: center; gap:16px; padding-bottom:20px; border-bottom:1px solid #e5e7eb; }.checkin-page header h1{font-size:36px;font-weight:600;letter-spacing:-.04em}.checkin-page header p,.contract-note { color: #6b7280; }.contract-note { background:#f8f9fa; border:1px solid #e5e7eb; border-radius:8px; padding:10px 12px; }
.roster { margin: 20px 0; background: white; border:1px solid #e5e7eb; border-radius: 12px; }.student-row { display: grid; grid-template-columns: minmax(120px,1fr) 110px 70px 110px 90px; align-items: center; gap: 10px; padding: 14px 16px; border-bottom: 1px solid #e5e7eb; }.student-row select { min-height:40px; border:1px solid #d1d5db; border-radius:8px; background:white; padding:0 8px; }.student-row small { color:#6b7280; }.present,.late { color: #166534; }.pending { color: #9ca3af; }.leave,.absent { color: #6b7280; }
.correction-panel { display:grid; gap:10px; padding:16px; margin:16px 0 90px; background:#fff8e8; border:1px solid #f2d28a; border-radius:14px; }.correction-panel h2,.correction-panel p { margin:0; }.correction-panel textarea { min-height:86px; resize:vertical; border:1px solid #d8c58f; border-radius:8px; padding:10px; }.correction-panel div { display:flex; gap:8px; }
.sticky-action { position: sticky; bottom: calc(62px + env(safe-area-inset-bottom)); display: flex; justify-content: space-between; align-items: center; gap:12px; padding: 12px 16px; background: white; border: 1px solid #e5e7eb; border-radius: 12px; box-shadow: 0 4px 12px #00000014; }.sticky-action :deep(.van-button--primary){border-color:#111;background:#111}
@media (max-width: 560px) { .checkin-page { padding:16px 14px calc(96px + env(safe-area-inset-bottom)); }.checkin-page header { align-items:flex-start; }.checkin-page header h1{font-size:30px}.student-row { grid-template-columns: 1fr 105px; }.student-row select{min-height:44px}.sticky-action { align-items:flex-start; flex-direction:column; }.sticky-action button { width:100%; } }
</style>
