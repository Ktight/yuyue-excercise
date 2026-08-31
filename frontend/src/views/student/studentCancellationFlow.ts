import axios from 'axios'
import type { AuthenticatedUser } from '@/api/modules/auth'
import type { CourseBooking, CourseSchedule } from '@/api/modules/courses'
import { parseBooking } from './studentBookingFlow'

export const STUDENT_CANCELLATION_REASON='学员本人取消'

export function parseOwnBookingList(raw:unknown,actor:AuthenticatedUser){
  if(!Array.isArray(raw))return{items:[] as CourseBooking[],invalidCount:1,rawCount:0}
  const seen=new Set<string>(),items:CourseBooking[]=[];let invalidCount=0
  for(const value of raw){
    const parsed=parseBooking(value,actor)
    const validCancelled=parsed?.status!=='cancelled'||(
      parsed.attendance===null&&(
        (parsed.hold_status==='released'&&(parsed.hold_type==='count'||parsed.hold_type==='stored_value')&&parsed.hold_value>0)||
        (parsed.hold_status==='none'&&parsed.hold_type===null&&parsed.hold_value===0)
      )
    )
    if(!parsed||!validCancelled||seen.has(parsed.id)){invalidCount++;continue}
    seen.add(parsed.id);items.push(parsed)
  }
  return{items,invalidCount,rawCount:raw.length}
}

export function canCancelBooking(item:CourseBooking,now=Date.now()){
  return item.status==='booked'&&item.attendance===null&&Date.parse(item.schedule.starts_at)>now&&(
    (item.hold_status==='held'&&(item.hold_type==='count'||item.hold_type==='stored_value')&&item.hold_value>0)||
    (item.hold_status==='none'&&item.hold_type===null&&item.hold_value===0)
  )
}

const stableScheduleKeys:(keyof CourseSchedule)[]=['id','company_id','store_id','store_name','room_id','room_name','course_template_id','course_name','category','trainer_id','trainer_name','starts_at','ends_at','capacity','booking_deadline','mode','recurring_batch_key','status','completed_at','cancelled_at','cancellation_reason','course_description','course_cover','course_difficulty','trainer_avatar']
function sameScheduleSnapshot(before:CourseSchedule,after:CourseSchedule){return stableScheduleKeys.every(key=>before[key]===after[key])}
function sameStudent(before:CourseBooking,after:CourseBooking){return before.student.id===after.student.id&&before.student.name===after.student.name&&before.student.home_store_id===after.student.home_store_id}

export function sameCancellationPreflight(before:CourseBooking,current:CourseBooking){
  return before.id===current.id&&before.company_id===current.company_id&&current.status==='booked'&&current.attendance===null&&
    sameStudent(before,current)&&sameScheduleSnapshot(before.schedule,current.schedule)&&before.hold_type===current.hold_type&&
    before.hold_value===current.hold_value&&before.hold_status===current.hold_status&&canCancelBooking(current)
}

export function parseCancellationTransition(raw:unknown,actor:AuthenticatedUser,before:CourseBooking){
  const after=parseBooking(raw,actor,undefined,before.id)
  if(!after||before.status!=='booked'||before.attendance!==null||after.status!=='cancelled'||after.attendance!==null||
    after.cancellation_reason!==STUDENT_CANCELLATION_REASON||!after.cancelled_at||after.company_id!==before.company_id||
    !sameStudent(before,after)||!sameScheduleSnapshot(before.schedule,after.schedule)||after.hold_type!==before.hold_type||after.hold_value!==before.hold_value)return null
  const holdValid=before.hold_status==='held'?after.hold_status==='released':before.hold_status==='none'&&after.hold_status==='none'
  return holdValid?after:null
}

export function cancellationError(caught:unknown){
  if(axios.isAxiosError(caught)&&!caught.response)return'无法连接服务器，原预约状态已保留，请稍后重试取消。'
  const status=axios.isAxiosError(caught)?caught.response?.status:undefined
  const code=axios.isAxiosError(caught)?caught.response?.data?.error?.code:undefined
  const known:Record<string,string>={booking_has_attendance:'该预约已有签到记录，不能取消。',booking_not_cancellable:'课程已经开始，不能取消预约。'}
  if(known[String(code)])return known[String(code)]
  if(status===403)return'当前账号无权取消该预约。'
  if(status===404)return'该预约不存在或当前不可见。'
  if(status===409)return'预约状态已变化，正在同步最新事实。'
  return'取消未完成，原预约状态已保留，请稍后重试。'
}

export function cancellationConfirmation(item:CourseBooking){
  const startsAt=new Date(item.schedule.starts_at).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false})
  return{title:'取消本人预约',message:`课程：${item.schedule.course_name}\n开始时间：${startsAt}\n仅取消本人预约，整个场次保持不变。`}
}
