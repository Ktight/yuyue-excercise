<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { showConfirmDialog, showToast } from 'vant'
import { bookingApi, type CourseBooking } from '@/api/modules/courses'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import StudentPageScaffold from '@/components/student/StudentPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'
import { isPositiveRouteId, safeBrowseError } from './studentBookingFlow'
import { STUDENT_CANCELLATION_REASON, canCancelBooking, cancellationConfirmation, cancellationError, parseCancellationTransition, parseOwnBookingList, sameCancellationPreflight } from './studentCancellationFlow'
import { selfCheckInWindowState } from './studentSelfCheckInFlow'

type Tab='upcoming'|'history'|'cancelled'
const auth=useAuthStore(),route=useRoute() as ReturnType<typeof useRoute>|undefined,isStudent=computed(()=>auth.user?.role==='student')
const tab=ref<Tab>('upcoming'),items=ref<CourseBooking[]>([]),loading=ref(false),refreshing=ref(false),error=ref(''),warning=ref(''),successNotice=ref('')
const now=ref(Date.now())
const activeCancelId=ref(''),highlightCancelledId=ref(''),retryCancelId=ref('')
let listGeneration=0,cancelGeneration=0,clock:number|undefined
const requestedBookingId=computed(()=>typeof route?.query.booked==='string'&&isPositiveRouteId(route.query.booked)?route.query.booked:'')
const visible=computed(()=>items.value.filter(item=>tab.value==='cancelled'?item.status==='cancelled':tab.value==='upcoming'?item.status==='booked'&&!item.attendance&&Date.parse(item.schedule.ends_at)>now.value:item.status==='booked'&&(Boolean(item.attendance)||Date.parse(item.schedule.ends_at)<=now.value)))
const attendanceText:Record<string,string>={present:'已出勤',late:'迟到',absent:'缺席',leave:'请假'}
function holdText(item:CourseBooking){if(item.hold_status==='held')return item.hold_type==='count'?`已预占 ${item.hold_value} 次（尚未消费）`:`已预占 ${item.hold_value} 分（尚未消费）`;if(item.hold_status==='none')return'本次无需预占（尚未消费）';if(item.hold_status==='released')return'权益预占已释放';return'权益已按出勤核销'}
function applyItems(next:CourseBooking[],invalidCount=0){items.value=next;warning.value=invalidCount?(next.length?'部分预约数据异常或重复，已隐藏。':'预约数据暂时无法确认，异常项已隐藏。'):''}
function upsert(value:CourseBooking){const index=items.value.findIndex(item=>item.id===value.id);items.value=index<0?[...items.value,value]:items.value.map((item,position)=>position===index?value:item)}
function currentCancel(token:number,id:string){return token===cancelGeneration&&activeCancelId.value===id&&isStudent.value}
function releaseCancel(token:number,id:string){if(currentCancel(token,id))activeCancelId.value=''}

async function load(){
  if(!isStudent.value||loading.value||!auth.user)return false
  const current=++listGeneration,background=items.value.length>0
  if(background)refreshing.value=true;else loading.value=true
  error.value='';warning.value=''
  try{
    const parsed=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user)
    if(current!==listGeneration)return false
    applyItems(parsed.items,parsed.invalidCount)
    if(requestedBookingId.value){const matched=parsed.items.find(value=>value.id===requestedBookingId.value);if(!matched){error.value='预约已提交，但日程中的同一预约暂时无法确认，请重试。';return false}successNotice.value=`预约成功：${matched.schedule.course_name}。${holdText(matched)}`}
    return true
  }catch(caught){if(current===listGeneration)error.value=safeBrowseError(caught,'预约记录加载失败，请稍后重试。');return false}
  finally{if(current===listGeneration){loading.value=false;refreshing.value=false}}
}

async function reconcileAfterConflict(before:CourseBooking,token:number,message:string){
  if(!auth.user||!currentCancel(token,before.id))return false
  try{
    const parsed=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user)
    if(!currentCancel(token,before.id))return false
    const latest=parsed.items.find(item=>item.id===before.id)
    if(!latest&&parsed.invalidCount){error.value=`${message} 最新预约状态暂时无法确认，请重试。`;return false}
    if(!latest){items.value=items.value.filter(item=>item.id!==before.id);error.value=`${message} 该预约已不在本人列表中。`;return true}
    upsert(latest);warning.value=parsed.invalidCount?'部分预约数据异常或重复，已隐藏。':''
    if(latest.status==='cancelled'){tab.value='cancelled';highlightCancelledId.value=latest.id;successNotice.value='该预约已是取消状态，已同步取消记录。';error.value=''}else error.value=`${message} 已同步最新预约状态。`
    return true
  }catch{if(currentCancel(token,before.id))error.value=`${message} 最新预约状态暂时无法确认，请重试。`;return false}
}

async function refreshAfterSuccess(value:CourseBooking,token:number){
  if(!auth.user||!currentCancel(token,value.id))return false
  refreshing.value=true
  try{
    const parsed=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user)
    if(!currentCancel(token,value.id))return false
    const confirmed=parsed.items.find(item=>item.id===value.id&&item.status==='cancelled')
    if(!confirmed)throw new Error('cancelled-booking-missing')
    applyItems(parsed.items,parsed.invalidCount);highlightCancelledId.value=value.id;return true
  }catch{if(currentCancel(token,value.id))error.value='取消已确认，最新列表刷新失败，请重试。';return false}
  finally{if(currentCancel(token,value.id))refreshing.value=false}
}

async function cancel(item:CourseBooking){
  if(!isStudent.value||!auth.user||activeCancelId.value)return
  const authoritative=items.value.find(value=>value.id===item.id)
  if(!authoritative||authoritative!==item||!canCancelBooking(authoritative))return
  const id=authoritative.id,token=++cancelGeneration
  const previousError=error.value,previousRetryCancelId=retryCancelId.value
  activeCancelId.value=id;error.value='';retryCancelId.value=''
  try{await showConfirmDialog(cancellationConfirmation(authoritative))}catch{if(currentCancel(token,id)){error.value=previousError;retryCancelId.value=previousRetryCancelId}releaseCancel(token,id);return}
  if(!currentCancel(token,id))return
  try{
    const preflight=parseOwnBookingList(await bookingApi.getMyBookings(),auth.user)
    if(!currentCancel(token,id))return
    const latest=preflight.items.find(value=>value.id===id)
    if(!latest&&preflight.invalidCount){error.value='最新预约状态暂时无法确认，原预约事实已保留，请重试。';return}
    if(!latest){error.value='该预约不存在或当前不可见。';return}
    if(latest.status==='cancelled'){upsert(latest);tab.value='cancelled';highlightCancelledId.value=id;successNotice.value='该预约已是取消状态，已同步取消记录。';return}
    if(!sameCancellationPreflight(authoritative,latest)){upsert(latest);if(latest.attendance)tab.value='history';error.value='预约事实已变化，已同步最新状态，请重新确认。';return}
    const rawResult=await bookingApi.cancel(id,STUDENT_CANCELLATION_REASON)
    if(!currentCancel(token,id))return
    const result=parseCancellationTransition(rawResult,auth.user,latest)
    if(!result){error.value='取消结果暂时无法确认，原预约状态已保留，请重试。';retryCancelId.value=id;return}
    upsert(result);tab.value='cancelled';highlightCancelledId.value=id;successNotice.value=`预约已取消：${result.schedule.course_name}。${holdText(result)}`;showToast('预约已取消')
    await refreshAfterSuccess(result,token)
  }catch(caught){
    if(!currentCancel(token,id))return
    const message=cancellationError(caught);error.value=message
    if(axios.isAxiosError(caught)&&[404,409].includes(caught.response?.status??0))await reconcileAfterConflict(authoritative,token,message)
    else retryCancelId.value=id
  }finally{releaseCancel(token,id)}
}
async function retry(){const target=items.value.find(item=>item.id===retryCancelId.value);if(target){await cancel(target);return}await load()}
onMounted(()=>{now.value=Date.now();clock=window.setInterval(()=>{now.value=Date.now()},30_000);void load()})
onUnmounted(()=>{if(clock!==undefined)window.clearInterval(clock)})
</script>

<template>
  <StudentPageScaffold page-id="S04" available title="我的预约" kicker="课程日程" description="查看本人有效预约、履约事实和取消记录；取消操作只影响本人预约。">
    <p v-if="!isStudent" class="pending-note">仅学员账号可查看此页面。</p>
    <template v-else>
      <p v-if="successNotice" class="pending-note" role="status">{{successNotice}}</p>
      <div class="tabs"><button :class="{active:tab==='upcoming'}" @click="tab='upcoming'">待上课</button><button :class="{active:tab==='history'}" @click="tab='history'">历史记录</button><button :class="{active:tab==='cancelled'}" @click="tab='cancelled'">已取消</button></div>
      <section class="panel" style="margin-top:12px">
        <LoadingSpinner :show="loading"/>
        <p v-if="refreshing" role="status">正在同步本人预约，当前已确认事实会继续保留。</p>
        <p v-if="error" class="pending-note" role="alert">{{error}} <button type="button" :disabled="loading||refreshing||Boolean(activeCancelId)" @click="retry">重试</button></p>
        <p v-if="warning" class="pending-note" role="status">{{warning}}</p>
        <div v-if="!loading&&visible.length" class="stack">
          <article v-for="item in visible" :key="item.id" class="course-card" :data-success-booking="item.id===requestedBookingId||undefined" :data-cancelled-booking="item.id===highlightCancelledId||undefined">
            <div class="thumb"></div>
            <div><strong>{{item.schedule.course_name}}</strong><small>{{new Date(item.schedule.starts_at).toLocaleString('zh-CN')}} · {{item.schedule.store_name}} / {{item.schedule.room_name}}</small><template v-if="item.attendance"><small>{{attendanceText[item.attendance.status]??'出勤状态待确认'}} · {{item.attendance.checked_in_at?new Date(item.attendance.checked_in_at).toLocaleString('zh-CN'):'未记录签到时间'}}</small><small>权益：{{holdText(item)}}</small></template><template v-else-if="item.status==='cancelled'"><small>{{item.cancelled_at?new Date(item.cancelled_at).toLocaleString('zh-CN'):''}} · {{item.cancellation_reason||'未填写原因'}}</small><small>权益：{{holdText(item)}}</small></template><small v-else>权益：{{holdText(item)}}</small></div>
            <div class="stack"><router-link v-if="selfCheckInWindowState(item,now)==='available'" class="status-chip" :to="`/student/bookings/${item.id}/check-in`">自助签到</router-link><span v-else-if="item.status==='booked'&&!item.attendance&&selfCheckInWindowState(item,now)==='too_early'" class="status-chip">签到尚未开放</span><span v-else-if="item.status==='booked'&&!item.attendance&&selfCheckInWindowState(item,now)==='ended'" class="status-chip">签到时间已结束</span><router-link v-if="item.attendance?.class_record_id" class="status-chip" :to="`/student/records/${item.attendance.class_record_id}`">查看档案</router-link><button v-if="tab==='upcoming'&&canCancelBooking(item)" type="button" :disabled="Boolean(activeCancelId)" @click="cancel(item)">{{activeCancelId===item.id?'取消中…':'取消本人预约'}}</button><span v-else class="status-chip">{{item.status==='cancelled'?'已取消':item.attendance?(attendanceText[item.attendance.status]??'出勤状态待确认'):'待履约'}}</span></div>
          </article>
        </div>
        <div v-else-if="!loading&&!error&&!warning" class="empty"><div><i></i><strong>{{tab==='upcoming'?'暂无待上课预约':tab==='history'?'暂无履约历史':'暂无取消记录'}}</strong><p>取消记录会保留原因、时间和权益预占释放状态。</p></div></div>
      </section>
      <p v-if="!highlightCancelledId" class="pending-note">系统不会在学员取消本人预约时取消整个场次。</p>
    </template>
  </StudentPageScaffold>
</template>
