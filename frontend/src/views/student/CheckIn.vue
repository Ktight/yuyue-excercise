<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { showToast } from 'vant'
import { bookingApi, type Attendance, type CourseBooking } from '@/api/modules/courses'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import StudentPageScaffold from '@/components/student/StudentPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'
import { isPositiveRouteId, parseBooking } from './studentBookingFlow'
import { attendanceLabel, checkInError, deductionLabel, parseSelfCheckInAttendance, parseSelfCheckInList, sameSelfCheckInFacts, selfCheckInWindowState } from './studentSelfCheckInFlow'

type RetryMode='load'|'checkin'|'sync'|''
const auth=useAuthStore(),route=useRoute() as ReturnType<typeof useRoute>|undefined
const id=computed(()=>typeof route?.params.id==='string'?route.params.id:''),isStudent=computed(()=>auth.user?.role==='student')
const booking=ref<CourseBooking|null>(null),attendance=ref<Attendance|null>(null),loading=ref(false),refreshing=ref(false),saving=ref(false),error=ref(''),notice=ref(''),retryMode=ref<RetryMode>('')
const now=ref(Date.now())
let loadGeneration=0,writeGeneration=0,clock:number|undefined
const windowState=computed(()=>booking.value?selfCheckInWindowState({...booking.value,attendance:attendance.value?{...attendance.value,class_record_id:null,feedback_id:null}:null},now.value):'unavailable')
const scheduleText:Record<string,string>={draft:'草稿',published:'已发布',cancelled:'已取消',completed:'已完成'}
function currentWrite(token:number,target:string){return token===writeGeneration&&id.value===target&&isStudent.value}
function findTarget(raw:unknown,target:string){const actor=auth.user;if(!actor)return{value:null as CourseBooking|null,invalidCount:1,changed:false};const parsed=parseSelfCheckInList(raw,actor),general=Array.isArray(raw)?raw.map(item=>parseBooking(item,actor,undefined,target)).find(Boolean):null;return{value:parsed.items.find(item=>item.id===target)??null,invalidCount:parsed.invalidCount,changed:Boolean(general)}}
function apply(value:CourseBooking){booking.value=value;attendance.value=value.attendance}
function windowMessage(state=windowState.value){return state==='too_early'?'签到尚未开放。':state==='ended'?'签到时间已结束。':state==='unavailable'?'当前预约或场次不能自助签到。':''}

async function load(preserve=false){
  if(!isStudent.value||!auth.user){error.value='仅学员账号可使用自助签到。';retryMode.value='';return false}
  const target=id.value;if(!isPositiveRouteId(target)){error.value='预约编号无效。';retryMode.value='';return false}
  const token=++loadGeneration;if(preserve&&booking.value)refreshing.value=true;else loading.value=true
  error.value='';retryMode.value=''
  try{const result=findTarget(await bookingApi.getMyBookings(),target);if(token!==loadGeneration||id.value!==target)return false
    if(!result.value){error.value=result.invalidCount?'预约数据异常，当前事实暂时无法确认。':'预约不存在或不属于当前账号。';retryMode.value='load';return false}
    apply(result.value);if(result.value.attendance)notice.value='已同步已有签到事实。';return true
  }catch{if(token===loadGeneration&&id.value===target){error.value='预约信息加载失败，请稍后重试。';retryMode.value='load'}return false}
  finally{if(token===loadGeneration){loading.value=false;refreshing.value=false}}
}

async function reread(target:string,token:number){const result=findTarget(await bookingApi.getMyBookings(),target);if(!currentWrite(token,target))return null;return result}
async function synchronize(before:CourseBooking,verified:Attendance,token:number){
  if(!isStudent.value||!auth.user||!currentWrite(token,before.id))return false
  try{const result=await reread(before.id,token);if(!result)return false
    const nested=result.value?.attendance
    if(!result.value||!nested||nested.id!==verified.id||nested.booking_id!==verified.booking_id||nested.schedule_id!==verified.schedule_id||nested.student_id!==verified.student_id||nested.status!==verified.status||nested.checked_in_at!==verified.checked_in_at||nested.operated_by_id!==verified.operated_by_id||nested.deduction_type!==verified.deduction_type||nested.deduction_value!==verified.deduction_value||nested.deducted_at!==verified.deducted_at){error.value='签到已确认，预约与权益同步失败，请重试同步。';retryMode.value='sync';return false}
    apply(result.value);error.value='';retryMode.value='';return true
  }catch{if(currentWrite(token,before.id)){error.value='签到已确认，预约与权益同步失败，请重试同步。';retryMode.value='sync';attendance.value=verified}return false}
}
async function reconcileFailure(before:CourseBooking,token:number,message:string){
  try{const result=await reread(before.id,token);if(!result)return
    if(result.value?.attendance){apply(result.value);notice.value='已同步签到事实。';error.value='';retryMode.value='';return}
    if(result.value)apply(result.value)
    if(result.changed){error.value=`${message} 预约事实已变化，当前不能自助签到。`;retryMode.value='';return}
    error.value=result.invalidCount&&!result.value?'签到结果无法确认，请稍后重试。':message;retryMode.value='checkin'
  }catch{if(currentWrite(token,before.id)){error.value=`${message} 最新签到事实暂时无法确认，请重试。`;retryMode.value='checkin'}}
}
async function checkIn(){
  if(!isStudent.value||!auth.user){error.value='仅学员账号可使用自助签到。';return}
  const target=id.value,shown=booking.value;if(!isPositiveRouteId(target)||!shown||shown.id!==target||saving.value)return
  if(attendance.value){notice.value='已同步已有签到事实。';return}
  if(windowState.value!=='available'){error.value=windowMessage();return}
  const token=++writeGeneration;saving.value=true;error.value='';retryMode.value=''
  try{
    const preflight=await reread(target,token);if(!preflight)return
    if(!preflight.value){error.value=preflight.changed?'预约事实已变化，当前状态不能自助签到。':preflight.invalidCount?'最新预约事实暂时无法确认。':'预约不存在或当前不可见。';retryMode.value=preflight.changed?'':'checkin';return}
    if(preflight.value.attendance){apply(preflight.value);notice.value='已同步已有签到事实。';return}
    if(!sameSelfCheckInFacts(shown,preflight.value)){apply(preflight.value);error.value='预约事实已变化，已同步最新状态。';return}
    apply(preflight.value);const state=selfCheckInWindowState(preflight.value);if(state!=='available'){error.value=windowMessage(state);return}
    const raw=await bookingApi.checkIn(target);if(!currentWrite(token,target))return
    const verified=parseSelfCheckInAttendance(raw,auth.user,preflight.value)
    if(!verified){error.value='签到结果暂时无法确认，请稍后重试。';retryMode.value='checkin';return}
    attendance.value=verified;notice.value=`签到已确认：${attendanceLabel(verified)}。`;showToast('签到成功')
    await synchronize(preflight.value,verified,token)
  }catch(caught){if(currentWrite(token,target))await reconcileFailure(shown,token,checkInError(caught))}
  finally{if(currentWrite(token,target))saving.value=false}
}
async function retry(){if(!isStudent.value||!auth.user){error.value='仅学员账号可使用自助签到。';return}if(retryMode.value==='sync'&&booking.value&&attendance.value){const target=booking.value.id,token=++writeGeneration;saving.value=true;await synchronize(booking.value,attendance.value,token);if(currentWrite(token,target))saving.value=false;return}if(retryMode.value==='checkin'){await checkIn();return}await load(Boolean(booking.value))}
watch(id,()=>{loadGeneration++;writeGeneration++;booking.value=null;attendance.value=null;error.value='';notice.value='';retryMode.value='';saving.value=false;void load()},{immediate:true})
onMounted(()=>{now.value=Date.now();clock=window.setInterval(()=>{now.value=Date.now()},30_000)})
onUnmounted(()=>{if(clock!==undefined)window.clearInterval(clock)})
defineExpose({load,checkIn,retry})
</script>

<template><StudentPageScaffold page-id="S05" available title="自助签到" kicker="到店履约" description="提交本人有效预约，由系统依据签到时间窗判定出勤状态。" back-to="/student/bookings">
  <p v-if="!isStudent" class="pending-note">仅学员账号可使用自助签到。</p><template v-else><LoadingSpinner :show="loading"/><p v-if="refreshing" role="status">正在同步最新签到事实，已确认结果会继续保留。</p><p v-if="notice" class="pending-note" role="status">{{notice}}</p><p v-if="error" class="pending-note" role="alert">{{error}} <button v-if="retryMode" type="button" :disabled="loading||refreshing||saving" @click="retry">{{retryMode==='sync'?'重试同步':retryMode==='checkin'?'重试签到':'重试加载'}}</button></p>
  <div v-if="booking" class="split"><section class="panel" style="text-align:center"><div style="width:92px;height:92px;margin:8px auto 16px;border:10px solid #ffe4dc;border-radius:50%;display:grid;place-items:center;color:#ff7b5c;font-weight:800">{{attendance?attendanceLabel(attendance):'待签到'}}</div><h2>{{booking.schedule.course_name}}</h2><p>{{new Date(booking.schedule.starts_at).toLocaleString('zh-CN')}} · {{booking.schedule.store_name}} / {{booking.schedule.room_name}}</p><p v-if="attendance">签到时间：{{new Date(attendance.checked_in_at!).toLocaleString('zh-CN')}}</p><p v-else-if="windowState!=='available'" class="pending-note">{{windowMessage()}}</p><button v-if="!attendance&&windowState==='available'" type="button" style="width:100%" :disabled="saving||loading||refreshing" @click="checkIn">{{saving?'签到中…':'确认签到'}}</button><p v-else-if="attendance" class="status-chip">已完成签到</p></section><aside class="stack"><section class="panel"><h2>签到事实</h2><div class="list"><div class="row"><span>本人预约</span><b>{{booking.status==='booked'?'有效':'不可用'}}</b></div><div class="row"><span>场次状态</span><b>{{scheduleText[booking.schedule.status]??'状态待确认'}}</b></div><div class="row"><span>判定结果</span><b>{{attendance?attendanceLabel(attendance):'提交后由系统判定'}}</b></div></div></section><section class="panel"><h2>权益处理</h2><p v-if="attendance">{{deductionLabel(attendance)}}</p><p v-else>预约阶段只预占；系统确认出勤或迟到后才扣减。</p><p class="pending-note">学员不能选择迟到、缺席或请假，也不能自行更正签到。</p></section></aside></div><div v-else-if="!loading&&!error" class="empty"><p>缺少有效预约编号。</p></div></template>
</StudentPageScaffold></template>
