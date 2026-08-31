<script setup lang="ts">
import axios from 'axios'
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'
import { bookingApi, schedulesApi, type BookingAvailability, type CourseBooking, type CourseSchedule } from '@/api/modules/courses'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import StudentPageScaffold from '@/components/student/StudentPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'
import { isPositiveRouteId, parseBooking, parseSchedule, safeBookingError, safeBrowseError } from './studentBookingFlow'
import { STUDENT_CANCELLATION_REASON, canCancelBooking, cancellationConfirmation, cancellationError, parseCancellationTransition, parseOwnBookingList, sameCancellationPreflight } from './studentCancellationFlow'

const route=useRoute(),router=useRouter(),auth=useAuthStore(),isStudent=computed(()=>auth.user?.role==='student'),id=computed(()=>String(route.params.id??''))
const item=ref<CourseSchedule|null>(null),viewerBooking=ref<CourseBooking|null>(null),successBooking=ref<CourseBooking|null>(null)
const loading=ref(false),saving=ref(false),error=ref(''),writeError=ref(''),cancelError=ref(''),cancelNotice=ref(''),activeCancelId=ref(''),cancelSyncRequired=ref(false),syncingCancellation=ref(false)
const availabilityText:Record<BookingAvailability,string>={open:'可预约',already_booked:'已预约',full:'已满员',deadline_passed:'已截止',started:'已开始',not_published:'不可预约'}
let loadGeneration=0,writeGeneration=0,cancelGeneration=0

function holdText(value:CourseBooking){if(value.hold_status==='released')return'权益预占已释放';if(value.hold_status==='none')return'本次无需预占';if(value.hold_status==='held')return value.hold_type==='count'?`已预占 ${value.hold_value} 次（尚未消费）`:`已预占 ${value.hold_value} 分（尚未消费）`;return'权益已按出勤核销'}
function reset(){loadGeneration++;writeGeneration++;cancelGeneration++;item.value=null;viewerBooking.value=null;successBooking.value=null;error.value='';writeError.value='';cancelError.value='';cancelNotice.value='';activeCancelId.value='';cancelSyncRequired.value=false;syncingCancellation.value=false;loading.value=false;saving.value=false}

async function loadViewerBooking(schedule:CourseSchedule,generation:number){
  viewerBooking.value=null
  if(!auth.user||!schedule.viewer_booking_id||!schedule.viewer_booking_status)return true
  try{
    const parsed=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user)
    if(generation!==loadGeneration||schedule.id!==id.value)return false
    const matched=parsed.items.find(value=>value.id===schedule.viewer_booking_id&&value.schedule.id===schedule.id&&value.status===schedule.viewer_booking_status)
    if(!matched){cancelError.value='本人预约事实暂时无法确认，请重试。';return false}
    viewerBooking.value=matched
    if(matched.status==='cancelled')cancelNotice.value=`你已取消本人预约。${holdText(matched)}`
    return true
  }catch{if(generation===loadGeneration&&schedule.id===id.value)cancelError.value='本人预约事实暂时无法确认，请重试。';return false}
}

async function load(){
  if(!isStudent.value||!auth.user)return false
  const requested=id.value
  if(!isPositiveRouteId(requested)){error.value='场次编号无效，请返回课程列表重新选择。';return false}
  cancelGeneration++;activeCancelId.value='';syncingCancellation.value=false
  const current=++loadGeneration;loading.value=true;error.value='';cancelError.value='';cancelNotice.value='';cancelSyncRequired.value=false;viewerBooking.value=null
  try{
    const parsed=parseSchedule(await schedulesApi.getDetail(requested),auth.user,requested)
    if(!parsed)throw new Error('invalid-schedule')
    if(current!==loadGeneration)return false
    item.value=parsed
    await loadViewerBooking(parsed,current)
    return true
  }catch(caught){if(current===loadGeneration){item.value=null;viewerBooking.value=null;error.value=safeBrowseError(caught,'场次数据暂时无法确认，请重试。')}return false}
  finally{if(current===loadGeneration)loading.value=false}
}

function currentWrite(token:number,requested:string,routeGeneration:number){return token===writeGeneration&&requested===id.value&&routeGeneration===loadGeneration&&isStudent.value}
async function rereadAfterConflict(message:string,requested:string,token:number,routeGeneration:number){if(!auth.user||!currentWrite(token,requested,routeGeneration))return false;try{const raw=await schedulesApi.getDetail(requested);if(!currentWrite(token,requested,routeGeneration))return false;const parsed=parseSchedule(raw,auth.user,requested);if(!parsed)throw new Error('invalid-schedule');if(!currentWrite(token,requested,routeGeneration))return false;item.value=parsed;writeError.value=`${message} 已同步最新场次状态。`;return true}catch(caught){if(!currentWrite(token,requested,routeGeneration))return false;if(axios.isAxiosError(caught)&&caught.response?.status===404)item.value=null;writeError.value=`${message} 最新场次状态暂时无法确认，请重试。`;return false}}
async function book(){if(!isStudent.value||!auth.user||saving.value||!item.value||!isPositiveRouteId(id.value)||item.value.id!==id.value||!item.value.can_book||item.value.booking_availability!=='open')return;const requested=id.value,routeGeneration=loadGeneration,token=++writeGeneration;saving.value=true;writeError.value='';successBooking.value=null;try{const rawLatest=await schedulesApi.getDetail(requested);if(!currentWrite(token,requested,routeGeneration))return;const latest=parseSchedule(rawLatest,auth.user,requested);if(!latest)throw new Error('invalid-schedule');if(!currentWrite(token,requested,routeGeneration))return;item.value=latest;if(!latest.can_book||latest.booking_availability!=='open'){writeError.value='场次预约状态已变化，请按最新状态处理。';return}const expectedRestoredId=latest.viewer_booking_status==='cancelled'?latest.viewer_booking_id??undefined:undefined;if(!currentWrite(token,requested,routeGeneration))return;const rawResult=await bookingApi.book(requested);if(!currentWrite(token,requested,routeGeneration))return;const result=parseBooking(rawResult,auth.user,requested,expectedRestoredId);if(!result){writeError.value='预约结果暂时无法确认，请刷新日程后核对。';return}if(!currentWrite(token,requested,routeGeneration))return;successBooking.value=result;showToast('预约成功');await router.push({path:'/student/bookings',query:{booked:result.id}})}catch(caught){if(!currentWrite(token,requested,routeGeneration))return;const message=safeBookingError(caught);writeError.value=message;if(axios.isAxiosError(caught)&&[404,409].includes(caught.response?.status??0))await rereadAfterConflict(message,requested,token,routeGeneration)}finally{if(token===writeGeneration)saving.value=false}}

function currentCancel(token:number,bookingId:string,requested:string,routeGeneration:number){return token===cancelGeneration&&activeCancelId.value===bookingId&&requested===id.value&&routeGeneration===loadGeneration&&isStudent.value}
function releaseCancel(token:number,bookingId:string,requested:string,routeGeneration:number){if(currentCancel(token,bookingId,requested,routeGeneration))activeCancelId.value=''}
async function refreshCancellation(value:CourseBooking,token:number,requested:string,routeGeneration:number){if(!auth.user||!currentCancel(token,value.id,requested,routeGeneration))return false;try{const parsed=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user);if(!currentCancel(token,value.id,requested,routeGeneration))return false;const confirmed=parsed.items.find(entry=>entry.id===value.id&&entry.status==='cancelled'&&entry.schedule.id===requested);if(!confirmed)throw new Error('cancelled-booking-missing');viewerBooking.value=confirmed;item.value=confirmed.schedule;cancelSyncRequired.value=false;return true}catch{if(currentCancel(token,value.id,requested,routeGeneration)){cancelError.value='取消已确认，最新预约刷新失败，请重试同步。';cancelSyncRequired.value=true}return false}}
async function reconcileCancellation(before:CourseBooking,token:number,requested:string,routeGeneration:number,message:string){if(!auth.user||!currentCancel(token,before.id,requested,routeGeneration))return false;try{const parsed=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user);if(!currentCancel(token,before.id,requested,routeGeneration))return false;const latest=parsed.items.find(entry=>entry.id===before.id&&entry.schedule.id===requested);if(!latest&&parsed.invalidCount){cancelError.value=`${message} 最新预约状态暂时无法确认，请重试。`;return false}if(!latest){viewerBooking.value=null;cancelError.value=`${message} 该预约已不在本人列表中。`;return true}viewerBooking.value=latest;item.value=latest.schedule;if(latest.status==='cancelled'){cancelNotice.value=`你已取消本人预约。${holdText(latest)}`;cancelError.value=''}else cancelError.value=`${message} 已同步最新预约状态。`;return true}catch{if(currentCancel(token,before.id,requested,routeGeneration))cancelError.value=`${message} 最新预约状态暂时无法确认，请重试。`;return false}}
async function syncCancelledBooking(){
  if(!isStudent.value||!auth.user||syncingCancellation.value||activeCancelId.value||!cancelSyncRequired.value||viewerBooking.value?.status!=='cancelled')return false
  const requested=id.value,expectedId=viewerBooking.value.id,generation=loadGeneration
  syncingCancellation.value=true
  try{
    const parsed=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user)
    if(generation!==loadGeneration||requested!==id.value)return false
    const latest=parsed.items.find(entry=>entry.id===expectedId&&entry.schedule.id===requested&&entry.status==='cancelled')
    if(!latest){cancelError.value=parsed.invalidCount?'取消已确认，但最新预约状态仍无法确认，请稍后重试同步。':'取消已确认，但取消记录暂时未返回，请稍后重试同步。';return false}
    viewerBooking.value=latest;item.value=latest.schedule;cancelNotice.value=`你已取消本人预约。${holdText(latest)}`;cancelError.value='';cancelSyncRequired.value=false;return true
  }catch{if(generation===loadGeneration&&requested===id.value)cancelError.value='取消已确认，最新预约刷新失败，请重试同步。';return false}
  finally{if(generation===loadGeneration&&requested===id.value)syncingCancellation.value=false}
}
async function cancelCurrentBooking(){
  if(!isStudent.value||!auth.user||activeCancelId.value||!viewerBooking.value||!item.value)return
  const before=viewerBooking.value
  if(before.id!==item.value.viewer_booking_id||before.schedule.id!==id.value||!canCancelBooking(before))return
  const bookingId=before.id,requested=id.value,routeGeneration=loadGeneration,token=++cancelGeneration
  const previousCancelError=cancelError.value,previousSyncRequired=cancelSyncRequired.value
  activeCancelId.value=bookingId;cancelError.value='';cancelSyncRequired.value=false
  try{await showConfirmDialog(cancellationConfirmation(before))}catch{if(currentCancel(token,bookingId,requested,routeGeneration)){cancelError.value=previousCancelError;cancelSyncRequired.value=previousSyncRequired}releaseCancel(token,bookingId,requested,routeGeneration);return}
  if(!currentCancel(token,bookingId,requested,routeGeneration))return
  try{
    const preflight=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user)
    if(!currentCancel(token,bookingId,requested,routeGeneration))return
    const latest=preflight.items.find(entry=>entry.id===bookingId&&entry.schedule.id===requested)
    if(!latest&&preflight.invalidCount){cancelError.value='最新预约状态暂时无法确认，原预约事实已保留，请重试。';return}
    if(!latest){cancelError.value='该预约不存在或当前不可见。';return}
    if(latest.status==='cancelled'){viewerBooking.value=latest;item.value=latest.schedule;cancelNotice.value=`你已取消本人预约。${holdText(latest)}`;return}
    if(!sameCancellationPreflight(before,latest)){viewerBooking.value=latest;item.value=latest.schedule;cancelError.value='预约事实已变化，已同步最新状态，请重新确认。';return}
    const rawResult=await bookingApi.cancel(bookingId,STUDENT_CANCELLATION_REASON)
    if(!currentCancel(token,bookingId,requested,routeGeneration))return
    const result=parseCancellationTransition(rawResult,auth.user,latest)
    if(!result){cancelError.value='取消结果暂时无法确认，原预约状态已保留，请重试。';return}
    viewerBooking.value=result;item.value=result.schedule;cancelNotice.value=`你已取消本人预约。${holdText(result)}`;showToast('预约已取消')
    await refreshCancellation(result,token,requested,routeGeneration)
  }catch(caught){if(!currentCancel(token,bookingId,requested,routeGeneration))return;const message=cancellationError(caught);cancelError.value=message;if(axios.isAxiosError(caught)&&[404,409].includes(caught.response?.status??0))await reconcileCancellation(before,token,requested,routeGeneration,message)}
  finally{releaseCancel(token,bookingId,requested,routeGeneration)}
}
watch(id,()=>{reset();void load()},{immediate:true})
</script>

<template><StudentPageScaffold page-id="S03" available title="课程详情" kicker="场次信息" description="查看课程、时间、地点、训练师、容量及系统确认的预约状态。" back-to="/student/courses"><p v-if="!isStudent" class="pending-note">仅学员账号可查看此页面。</p><template v-else><LoadingSpinner :show="loading"/><p v-if="error" class="pending-note" role="alert">{{error}} <button type="button" :disabled="loading" @click="load">重试</button></p><p v-if="writeError" class="pending-note" role="alert">{{writeError}} <button v-if="item" type="button" :disabled="saving" @click="book">重试预约</button></p><p v-if="cancelError" class="pending-note" role="alert">{{cancelError}} <button v-if="cancelSyncRequired" type="button" :disabled="syncingCancellation||Boolean(activeCancelId)" @click="syncCancelledBooking">{{syncingCancellation?'同步中…':'重试同步预约'}}</button><button v-else-if="viewerBooking&&canCancelBooking(viewerBooking)" type="button" :disabled="Boolean(activeCancelId)" @click="cancelCurrentBooking">重试取消</button></p><p v-if="cancelNotice" class="pending-note" role="status">{{cancelNotice}}；整个场次保持不变。</p><template v-if="item"><section class="panel" style="background:linear-gradient(145deg,#fff6f2,#fff)"><div class="course-card" style="border:0;background:transparent;padding:0"><PrivateMediaImage v-if="item.course_cover" class="thumb" :reference="item.course_cover" :alt="`${item.course_name}封面`"/><div v-else class="thumb" aria-label="暂无课程封面"></div><div><strong>{{item.course_name}}</strong><small>{{item.course_difficulty==='beginner'?'入门':item.course_difficulty==='intermediate'?'进阶':'高级'}} · {{item.category==='private'?'私教':item.category==='small_group'?'小团课':'团课'}}</small></div><span class="status-chip">{{availabilityText[item.booking_availability]}}</span></div></section><div class="split" style="margin-top:12px"><section class="stack"><article class="panel"><h2>场次信息</h2><div class="list"><div class="row"><span>日期与时间</span><b>{{new Date(item.starts_at).toLocaleString('zh-CN')}} 至 {{new Date(item.ends_at).toLocaleTimeString('zh-CN')}}</b></div><div class="row"><span>门店与教室</span><b>{{item.store_name}} · {{item.room_name}}</b></div><div class="row"><span>授课训练师</span><b>{{item.trainer_name}}</b></div><div class="row"><span>预约截止</span><b>{{item.booking_deadline?new Date(item.booking_deadline).toLocaleString('zh-CN'):'开课前'}}</b></div></div></article><article class="panel"><h2>课程说明</h2><p>{{item.course_description||'暂无课程说明'}}</p></article></section><aside class="stack"><section class="panel"><h2>预约容量</h2><div class="metric-grid" style="grid-template-columns:1fr 1fr"><div class="metric">已预约<strong>{{item.bookings_count}}</strong></div><div class="metric">总容量<strong>{{item.capacity}}</strong></div></div><button v-if="item.can_book&&item.booking_availability==='open'" type="button" style="width:100%;margin-top:12px" :disabled="saving||Boolean(activeCancelId)" @click="book">{{saving?'预约中…':'预约课程'}}</button><p v-else>当前状态：{{availabilityText[item.booking_availability]}}</p><button v-if="viewerBooking&&canCancelBooking(viewerBooking)" type="button" style="width:100%;margin-top:12px" :disabled="Boolean(activeCancelId)" @click="cancelCurrentBooking">{{activeCancelId?'取消中…':'取消本人预约'}}</button></section><p class="pending-note">预约只预占本人权益，预占不等于消费。</p></aside></div></template><div v-else-if="!loading&&!error" class="empty"><p>暂无可确认的场次信息。</p></div></template></StudentPageScaffold></template>
