import type { AuthenticatedUser } from '@/api/modules/auth'
import type { CourseBooking } from '@/api/modules/courses'
import type { StudentFeedback } from '@/api/modules/feedback'
import type { ClassMedia, ClassRecord, PoseEntry } from '@/api/modules/training'

export interface ParsedRecords { records:ClassRecord[]; invalidCount:number }
export interface RecordAccessFact { bookingId:string; feedbackId:string|null; studentId:string; scheduleId:string; attendanceId:string }
export interface ParsedMedia { media:ClassMedia[]; invalidCount:number; refreshRequired:boolean }

const object=(value:unknown):value is Record<string,unknown>=>Boolean(value)&&typeof value==='object'&&!Array.isArray(value)
const positiveId=(value:unknown)=>typeof value==='string'&&/^[1-9]\d*$/.test(value)
const text=(value:unknown)=>typeof value==='string'
const instant=(value:unknown)=>typeof value==='string'&&!Number.isNaN(Date.parse(value))
const date=(value:unknown)=>{
  if(typeof value!=='string')return false
  const match=/^(\d{4})-(\d{2})-(\d{2})$/.exec(value);if(!match)return false
  const year=Number(match[1]),month=Number(match[2]),day=Number(match[3]);if(year<1||month<1||month>12||day<1)return false
  return day<=new Date(Date.UTC(year,month,0)).getUTCDate()
}
const sameCompany=(value:unknown,actor:AuthenticatedUser)=>String(value)===String(actor.company_id)
const validPose=(value:unknown):value is PoseEntry=>object(value)&&text(value.name)&&value.name.trim().length>0&&Number.isInteger(value.duration)&&Number(value.duration)>0&&text(value.notes)&&text(value.variations)&&text(value.assists)
const safeUrl=(value:unknown)=>typeof value==='string'&&(/^(?:https?:\/\/|\/)/.test(value))

export function positiveRouteId(value:unknown){return typeof value==='string'&&positiveId(value)?value:null}

export function monthParams(value:string){
  if(!/^\d{4}-(0[1-9]|1[0-2])$/.test(value))return null
  const [year,month]=value.split('-').map(Number)
  if(!year||year>9999)return null
  const last=new Date(Date.UTC(year!,month!,0)).getUTCDate()
  return{date_from:`${value}-01`,date_to:`${value}-${String(last).padStart(2,'0')}`}
}

export function parseRecord(value:unknown,actor:AuthenticatedUser,expectedId?:string):ClassRecord|null{
  if(actor.role!=='student'||!object(value)||!positiveId(value.id)||expectedId&&value.id!==expectedId||!sameCompany(value.company_id,actor))return null
  if(!positiveId(value.attendance_id)||!['present','late'].includes(String(value.attendance_status))||!positiveId(value.schedule_id)||!positiveId(value.student_id)||!positiveId(value.trainer_id)||!positiveId(value.store_id))return null
  if(!text(value.student_name)||!text(value.trainer_name)||!text(value.store_name)||!date(value.class_date)||!text(value.theme)||!value.theme.trim()||value.status!=='completed')return null
  if(value.session_number!==null&&(!Number.isInteger(value.session_number)||Number(value.session_number)<=0))return null
  if(value.completion_rating!==null&&(!Number.isInteger(value.completion_rating)||Number(value.completion_rating)<1||Number(value.completion_rating)>5))return null
  if(!object(value.pose_sequence)||!Array.isArray(value.pose_sequence.warmup)||!Array.isArray(value.pose_sequence.main)||!Array.isArray(value.pose_sequence.cooldown))return null
  if(![...value.pose_sequence.warmup,...value.pose_sequence.main,...value.pose_sequence.cooldown].every(validPose))return null
  if(!text(value.trainer_notes)||!text(value.homework)||!text(value.next_focus)||!Array.isArray(value.improvement_tags)||!value.improvement_tags.every(text))return null
  if(!Array.isArray(value.media)||!instant(value.created_at)||!instant(value.updated_at))return null
  return value as unknown as ClassRecord
}

export function parseRecordList(value:unknown,actor:AuthenticatedUser):ParsedRecords{
  if(!Array.isArray(value))return{records:[],invalidCount:1}
  const seen=new Set<string>(),records:ClassRecord[]=[];let invalidCount=0
  for(const raw of value){const item=parseRecord(raw,actor);if(!item||seen.has(item.id)){invalidCount++;continue}seen.add(item.id);records.push(item)}
  records.sort((a,b)=>b.class_date.localeCompare(a.class_date)||Number(b.id)-Number(a.id))
  return{records,invalidCount}
}

export function recordAccessFact(value:unknown,actor:AuthenticatedUser,record:ClassRecord):RecordAccessFact|null{
  if(actor.role!=='student'||!Array.isArray(value))return null
  const matches:RecordAccessFact[]=[]
  for(const raw of value as CourseBooking[]){
    const attendance=raw?.attendance
    if(!raw||raw.status!=='booked'||!sameCompany(raw.company_id,actor)||!sameCompany(raw.schedule?.company_id,actor)||!positiveId(raw.id)||!positiveId(raw.student?.id)||!attendance||!['present','late'].includes(attendance.status))continue
    if(attendance.booking_id!==raw.id||attendance.status!==record.attendance_status)continue
    const paid=['count','stored_value'].includes(String(raw.hold_type))&&Number.isFinite(raw.hold_value)&&raw.hold_value>0&&raw.hold_status==='consumed'&&attendance.deduction_type===raw.hold_type&&attendance.deduction_value===raw.hold_value&&instant(attendance.deducted_at)
    const noEntitlement=raw.hold_type===null&&raw.hold_value===0&&raw.hold_status==='none'&&attendance.deduction_type===null&&attendance.deduction_value===0&&attendance.deducted_at===null
    if(!paid&&!noEntitlement)continue
    if(attendance.class_record_id!==record.id||String(attendance.id)!==record.attendance_id||String(attendance.schedule_id)!==record.schedule_id||String(attendance.student_id)!==record.student_id)continue
    if(String(raw.schedule?.id)!==record.schedule_id||String(raw.schedule?.trainer_id)!==record.trainer_id||String(raw.student.id)!==record.student_id)continue
    if(attendance.feedback_id!==null&&!positiveId(attendance.feedback_id))continue
    matches.push({bookingId:raw.id,feedbackId:attendance.feedback_id,studentId:raw.student.id,scheduleId:raw.schedule.id,attendanceId:attendance.id})
  }
  return matches.length===1?matches[0]!:null
}

export function parseFeedback(value:unknown,actor:AuthenticatedUser,record:ClassRecord,expectedId?:string|null):StudentFeedback|null{
  if(actor.role!=='student'||!object(value)||!positiveId(value.id)||expectedId&&value.id!==expectedId||!sameCompany(value.company_id,actor))return null
  if(value.class_record_id!==record.id||value.student_id!==record.student_id||!object(value.class_record)||value.class_record.id!==record.id||value.class_record.trainer_id!==record.trainer_id)return null
  if(value.class_record.class_date!==record.class_date||value.class_record.theme!==record.theme||value.class_record.trainer_name!==record.trainer_name)return null
  if(!object(value.student)||value.student.id!==record.student_id||value.student.name!==record.student_name||!text(value.student.mobile))return null
  if(!['easy','moderate','hard'].includes(String(value.feeling))||!text(value.improvement_note)||!text(value.comment)||!Array.isArray(value.photos)||value.photos.length>9)return null
  if(!value.photos.every((item)=>typeof item==='string'&&/^media:[a-zA-Z0-9_-]+$/.test(item))||new Set(value.photos).size!==value.photos.length)return null
  if(!instant(value.created_at)||!instant(value.updated_at))return null
  return value as unknown as StudentFeedback
}

export function reconcileFeedbackList(value:unknown,actor:AuthenticatedUser,record:ClassRecord,fact:RecordAccessFact){
  if(!Array.isArray(value))return{feedback:null as StudentFeedback|null,valid:false}
  const parsed=value.map(item=>parseFeedback(item,actor,record)).filter((item):item is StudentFeedback=>Boolean(item))
  if(parsed.length!==value.length||parsed.length>1)return{feedback:null,valid:false}
  if(fact.feedbackId===null)return{feedback:null,valid:parsed.length===0}
  return{feedback:parsed.length===1&&parsed[0]!.id===fact.feedbackId?parsed[0]!:null,valid:parsed.length===1&&parsed[0]!.id===fact.feedbackId}
}

export function parseClassMedia(value:unknown):ParsedMedia{
  if(!Array.isArray(value))return{media:[],invalidCount:1,refreshRequired:false}
  const seen=new Set<string>(),media:ClassMedia[]=[];let invalidCount=0,refreshRequired=false
  for(const raw of value){
    if(!object(raw)||!positiveId(raw.id)){invalidCount++;continue}
    const mediaId=raw.id as string
    if(seen.has(mediaId)||!['image','video'].includes(String(raw.media_type))||raw.storage_state!=='available'||!text(raw.original_filename)||!raw.original_filename.trim()||!Number.isFinite(raw.file_size)||Number(raw.file_size)<=0||Number(raw.file_size)>10*1024*1024||!Number.isInteger(raw.sort_order)||Number(raw.sort_order)<0||!text(raw.caption)||!safeUrl(raw.access_url)){invalidCount++;continue}
    if(raw.media_type==='image'&&raw.thumbnail_access_url!==null&&raw.thumbnail_access_url!==undefined&&!safeUrl(raw.thumbnail_access_url)){invalidCount++;continue}
    const expiresAt=typeof raw.expires_at==='string'?Date.parse(raw.expires_at):Number.NaN,remaining=expiresAt-Date.now()
    if(!Number.isFinite(expiresAt)||remaining<=15*1000||remaining>5*60*1000){invalidCount++;refreshRequired=true;continue}
    seen.add(mediaId);media.push(raw as unknown as ClassMedia)
  }
  if(media.length>20){invalidCount+=media.length-20;media.length=20}
  media.sort((a,b)=>a.sort_order-b.sort_order||Number(a.id)-Number(b.id))
  return{media,invalidCount,refreshRequired}
}
