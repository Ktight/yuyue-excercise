import axios from 'axios'
import type { AuthenticatedUser } from '@/api/modules/auth'
import type { Attendance, CourseBooking } from '@/api/modules/courses'
import { parseBooking } from './studentBookingFlow'

type Dict=Record<string,unknown>
function dict(value:unknown):value is Dict{return Boolean(value)&&typeof value==='object'&&!Array.isArray(value)}
function positiveId(value:unknown):value is string{return typeof value==='string'&&/^[1-9]\d*$/.test(value)}
function instant(value:unknown):value is string{return typeof value==='string'&&Number.isFinite(Date.parse(value))}
function finitePositive(value:unknown):value is number{return typeof value==='number'&&Number.isFinite(value)&&value>0}

export type SelfCheckInWindow='available'|'too_early'|'ended'|'unavailable'|'completed'
export function selfCheckInWindowState(value:CourseBooking,now=Date.now()):SelfCheckInWindow{
  if(value.attendance)return'completed'
  if(value.status!=='booked'||value.schedule.status!=='published')return'unavailable'
  const starts=Date.parse(value.schedule.starts_at),ends=Date.parse(value.schedule.ends_at)
  if(!Number.isFinite(starts)||!Number.isFinite(ends))return'unavailable'
  if(now<starts-30*60*1000)return'too_early'
  if(now>=ends)return'ended'
  return'available'
}

function validDeduction(value:Dict,before:CourseBooking){
  if(before.hold_status==='held')return value.deduction_type===before.hold_type&&value.deduction_value===before.hold_value&&instant(value.deducted_at)
  return before.hold_status==='none'&&value.deduction_type===null&&value.deduction_value===0&&value.deducted_at===null
}

export function parseSelfCheckInAttendance(raw:unknown,actor:AuthenticatedUser,before:CourseBooking):Attendance|null{
  if(!dict(raw)||actor.role!=='student')return null
  if(!positiveId(raw.id)||raw.booking_id!==before.id||raw.schedule_id!==before.schedule.id||raw.student_id!==before.student.id)return null
  if(typeof raw.student_name!=='string'||!raw.student_name.trim()||!['present','late'].includes(String(raw.status))||!instant(raw.checked_in_at))return null
  if(raw.operated_by_id!==actor.id||!validDeduction(raw,before))return null
  return raw as unknown as Attendance
}

function validNestedAttendance(value:CourseBooking,actor:AuthenticatedUser){
  const raw=value.attendance
  if(!raw||!['present','late'].includes(raw.status)||!instant(raw.checked_in_at)||raw.operated_by_id!==actor.id)return false
  if(value.hold_status==='consumed')return raw.deduction_type===value.hold_type&&raw.deduction_value===value.hold_value&&instant(raw.deducted_at)
  return value.hold_status==='none'&&raw.deduction_type===null&&raw.deduction_value===0&&raw.deducted_at===null
}

export function parseSelfCheckInBooking(raw:unknown,actor:AuthenticatedUser,expectedId?:string):CourseBooking|null{
  const value=parseBooking(raw,actor,undefined,expectedId)
  if(!value)return null
  if(value.attendance){
    if(value.status!=='booked'||!['published','completed'].includes(value.schedule.status)||!validNestedAttendance(value,actor))return null
    if(value.hold_status!=='consumed'&&value.hold_status!=='none')return null
    return value
  }
  if(value.status!=='booked'||value.schedule.status!=='published')return null
  if(!((value.hold_status==='held'&&value.hold_type!==null&&finitePositive(value.hold_value))||(value.hold_status==='none'&&value.hold_type===null&&value.hold_value===0)))return null
  return value
}

export function parseSelfCheckInList(raw:unknown,actor:AuthenticatedUser){
  if(!Array.isArray(raw))return{items:[] as CourseBooking[],invalidCount:1}
  const items:CourseBooking[]=[],seen=new Set<string>();let invalidCount=0
  for(const candidate of raw){const value=parseSelfCheckInBooking(candidate,actor);if(!value||seen.has(value.id)){invalidCount++;continue}seen.add(value.id);items.push(value)}
  return{items,invalidCount}
}

export function sameSelfCheckInFacts(before:CourseBooking,after:CourseBooking){
  return before.id===after.id&&before.company_id===after.company_id&&before.student.id===after.student.id&&before.schedule.id===after.schedule.id&&before.schedule.starts_at===after.schedule.starts_at&&before.schedule.ends_at===after.schedule.ends_at&&before.status===after.status&&before.hold_type===after.hold_type&&before.hold_value===after.hold_value&&before.hold_status===after.hold_status&&!after.attendance
}

export function checkInError(caught:unknown){
  if(axios.isAxiosError(caught)&&!caught.response)return'网络连接中断，签到结果正在重新确认。'
  const code=axios.isAxiosError(caught)?String(caught.response?.data?.error?.code??''):''
  const known:Record<string,string>={self_checkin_window_closed:'当前不在自助签到时间窗内。',booking_not_active:'预约当前不能签到。',schedule_not_attendable:'场次当前不能签到。',student_account_disabled:'学员账号已停用。',student_disabled:'学员档案已停用。',membership_balance_changed:'会员权益余额已变化。',attendance_requires_correction:'已有签到事实需要由工作人员更正。'}
  return known[code]??(axios.isAxiosError(caught)&&caught.response?.status===404?'预约不存在或当前不可见。':'签到未完成，请稍后重试。')
}

export function attendanceLabel(value:Attendance){return value.status==='present'?'出勤':'迟到'}
export function deductionLabel(value:Attendance){if(value.deduction_type==='count')return`已核销 ${value.deduction_value} 次`;if(value.deduction_type==='stored_value')return`已核销 ${value.deduction_value} 分`;return'本次无需核销'}
