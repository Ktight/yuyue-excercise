import type { AuthenticatedUser } from '@/api/modules/auth'
import type { Assessment, StudentProfile } from '@/api/modules/members'
import type { ReportAssessmentSnapshot, StageReport, StageReportSnapshot } from '@/api/modules/reports'
import type { LinkedClassRecordSummary, TrainingPlan } from '@/api/modules/trainingPlans'

const object=(value:unknown):value is Record<string,unknown>=>Boolean(value)&&typeof value==='object'&&!Array.isArray(value)
const id=(value:unknown)=>typeof value==='string'&&/^[1-9]\d*$/.test(value)
const text=(value:unknown)=>typeof value==='string'&&value.length<=4000&&!/[<>]/.test(value)
const finite=(value:unknown)=>typeof value==='number'&&Number.isFinite(value)
const inRange=(value:unknown,min:number,max:number)=>typeof value==='number'&&Number.isFinite(value)&&value>=min&&value<=max
const natural=(value:unknown)=>Number.isInteger(value)&&Number(value)>=0
const positive=(value:unknown)=>Number.isInteger(value)&&Number(value)>0
const score=(value:unknown,max=10)=>value===null||(finite(value)&&Number(value)>=1&&Number(value)<=max)
const instant=(value:unknown)=>typeof value==='string'&&Number.isFinite(Date.parse(value))
export function realDate(value:unknown):value is string{
  if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return false
  const [y,m,d]=value.split('-').map(Number),date=new Date(Date.UTC(y,m-1,d))
  return date.getUTCFullYear()===y&&date.getUTCMonth()===m-1&&date.getUTCDate()===d
}
export const realMonth=(value:string)=>/^\d{4}-(0[1-9]|1[0-2])$/.test(value)
export const isStudent=(actor:AuthenticatedUser|null)=>actor?.role==='student'&&actor.status==='active'&&id(actor.id)&&id(actor.company_id)
export function safeReadError(caught:unknown,subject:string){
  const status=object(caught)&&object(caught.response)&&typeof caught.response.status==='number'?caught.response.status:0
  if(status===403)return`当前账号无权查看${subject}。`
  if(status===404)return`${subject}不存在或不属于当前账号。`
  return status===0?'无法连接服务，请检查网络后重试。':`${subject}加载失败，请稍后重试。`
}

export function ownProfile(value:unknown,actor:AuthenticatedUser):StudentProfile|null{
  if(!object(value)||!id(value.id)||value.company_id!==actor.company_id||value.status!=='active'||!object(value.account)||value.account.id!==actor.id||value.account.status!=='active')return null
  return value as unknown as StudentProfile
}
const halfUp=(value:number)=>Math.floor(value*10+0.5+Number.EPSILON)/10
function progress(value:unknown,startDate:string,endDate:string,frequency:number){
  if(!object(value)||!natural(value.target_sessions)||!natural(value.completed_sessions)||!inRange(value.progress_percentage,0,100)||!score(value.average_rating,5)||!Array.isArray(value.rating_trend))return false
  const inclusiveDays=Math.round((Date.parse(`${endDate}T00:00:00Z`)-Date.parse(`${startDate}T00:00:00Z`))/86_400_000)+1
  const expectedTarget=Math.ceil(inclusiveDays/7)*frequency
  if(expectedTarget<=0||value.target_sessions!==expectedTarget)return false
  const expectedPercentage=Math.min(100,halfUp(Number(value.completed_sessions)/expectedTarget*100))
  if(value.progress_percentage!==expectedPercentage)return false
  let previous='',trendTotal=0
  for(const point of value.rating_trend){
    if(!object(point)||!realDate(point.week_start)||point.week_start<=previous||!natural(point.completed_sessions)||!score(point.average_rating,5))return false
    previous=point.week_start;trendTotal+=Number(point.completed_sessions)
  }
  return trendTotal===value.completed_sessions
}
export function planFact(value:unknown,companyId:string):TrainingPlan|null{
  if(!object(value)||!id(value.id)||value.company_id!==companyId||!id(value.student_id)||!id(value.trainer_id)||!text(value.student_name)||!text(value.trainer_name)||!text(value.title)||!realDate(value.start_date)||!realDate(value.end_date)||value.start_date>value.end_date||!positive(value.target_frequency_per_week)||!text(value.goal_description)||!Array.isArray(value.focus_tags)||value.focus_tags.some(tag=>!text(tag))||new Set(value.focus_tags).size!==value.focus_tags.length||!positive(value.next_session_number)||!['active','paused','completed'].includes(String(value.status))||!progress(value.progress,value.start_date,value.end_date,Number(value.target_frequency_per_week))||!instant(value.created_at)||!instant(value.updated_at))return null
  return value as unknown as TrainingPlan
}
export function linkedFact(value:unknown):LinkedClassRecordSummary|null{
  if(!object(value)||!id(value.id)||!realDate(value.class_date)||!text(value.theme)||!positive(value.session_number)||!score(value.completion_rating,5)||value.status!=='completed')return null
  return value as unknown as LinkedClassRecordSummary
}
export function samePlanScope(a:TrainingPlan,b:TrainingPlan){return a.id===b.id&&a.company_id===b.company_id&&a.student_id===b.student_id&&a.trainer_id===b.trainer_id}

const mediaRef=(value:unknown)=>typeof value==='string'&&/^media:[A-Za-z0-9._-]+$/.test(value)
export function assessmentFact(value:unknown,profile:StudentProfile):Assessment|null{
  if(!object(value)||!id(value.id)||value.company_id!==profile.company_id||value.student_id!==profile.id||!object(value.recorder)||!id(value.recorder.id)||!text(value.recorder.name)||!realDate(value.assess_date)||!(value.height===null||inRange(value.height,0.01,300))||!(value.weight===null||inRange(value.weight,0.01,500))||!text(value.posture_spine)||!text(value.posture_pelvis)||!text(value.posture_shoulder)||!score(value.flexibility_score)||!score(value.core_strength_score)||!Array.isArray(value.photos)||value.photos.length>9||value.photos.some(photo=>!mediaRef(photo))||!text(value.notes)||!instant(value.created_at)||!instant(value.updated_at))return null
  return value as unknown as Assessment
}

function reportBase(value:unknown,companyId:string,expectedId?:string):value is StageReport{
  if(!object(value)||!id(value.id)||(expectedId&&value.id!==expectedId)||value.company_id!==companyId||!id(value.student_id)||!object(value.student)||value.student.id!==value.student_id||!text(value.student.name)||!text(value.student.mobile)||!id(value.generated_by_id)||!object(value.generated_by)||value.generated_by.id!==value.generated_by_id||!text(value.generated_by.name)||!positive(value.version)||!realDate(value.start_date)||!realDate(value.end_date)||value.start_date>value.end_date||value.status!=='published'||!instant(value.published_at)||!instant(value.created_at)||!instant(value.updated_at)||!text(value.trainer_comment)||!text(value.next_stage_advice)||!object(value.snapshot))return false
  return true
}
export function reportListFact(value:unknown,companyId:string):StageReport|null{
  if(!reportBase(value,companyId))return null
  const snap=value.snapshot
  if(snap.schema_version!==1||!instant(snap.generated_at)||!object(snap.period)||snap.period.start_date!==value.start_date||snap.period.end_date!==value.end_date||!natural(snap.total_sessions))return null
  return value
}
function assessmentSnapshot(value:unknown):ReportAssessmentSnapshot|null|undefined{
  if(value===null)return null
  if(!object(value)||!id(value.id)||!realDate(value.assess_date)||!(value.height===null||inRange(value.height,0.01,300))||!(value.weight===null||inRange(value.weight,0.01,500))||!text(value.posture_spine)||!text(value.posture_pelvis)||!text(value.posture_shoulder)||!score(value.flexibility_score)||!score(value.core_strength_score)||!Array.isArray(value.photos)||value.photos.length>9||value.photos.some(photo=>!mediaRef(photo))||!text(value.notes))return undefined
  return value as unknown as ReportAssessmentSnapshot
}
export interface SafeSnapshot {
  base:Pick<StageReportSnapshot,'schema_version'|'generated_at'|'period'|'total_sessions'>
  attendance:StageReportSnapshot['attendance']|null
  ratingTrend:StageReportSnapshot['rating_trend']|null
  assessments:{before:ReportAssessmentSnapshot|null;after:ReportAssessmentSnapshot|null}|null
  feedback:StageReportSnapshot['feedback_distribution']|null
  trainerSummaries:StageReportSnapshot['trainer_comment_summary']|null
  studentSummaries:StageReportSnapshot['student_feedback_summary']|null
  warnings:string[]
}
export function reportDetailFact(value:unknown,companyId:string,expectedId:string):{report:StageReport;snapshot:SafeSnapshot}|null{
  if(!reportBase(value,companyId,expectedId))return null
  const snap=value.snapshot
  if(snap.schema_version!==1||!instant(snap.generated_at)||!object(snap.period)||snap.period.start_date!==value.start_date||snap.period.end_date!==value.end_date||!natural(snap.total_sessions))return null
  const warnings:string[]=[]
  let attendance:SafeSnapshot['attendance']=null
  if(object(snap.attendance)&&natural(snap.attendance.present)&&natural(snap.attendance.late)&&natural(snap.attendance.absent)&&natural(snap.attendance.leave)&&natural(snap.attendance.total)&&snap.attendance.total===snap.attendance.present+snap.attendance.late+snap.attendance.absent+snap.attendance.leave){
    const expectedRate=snap.attendance.total===0?null:halfUp((Number(snap.attendance.present)+Number(snap.attendance.late))/Number(snap.attendance.total)*100)
    if(snap.attendance.attendance_rate===expectedRate)attendance=snap.attendance as unknown as StageReportSnapshot['attendance'];else warnings.push('出勤构成无法确认')
  }else warnings.push('出勤构成无法确认')
  let ratingTrend:SafeSnapshot['ratingTrend']=null
  if(Array.isArray(snap.rating_trend)){let previous='';const valid=snap.rating_trend.every(point=>{if(!object(point)||!realDate(point.date)||point.date<=previous||!inRange(point.rating,1,5))return false;previous=point.date;return true});if(valid)ratingTrend=[...snap.rating_trend] as StageReportSnapshot['rating_trend'];else warnings.push('评分趋势无法确认')}else warnings.push('评分趋势无法确认')
  const before=object(snap.assessment_comparison)?assessmentSnapshot(snap.assessment_comparison.before):undefined,after=object(snap.assessment_comparison)?assessmentSnapshot(snap.assessment_comparison.after):undefined
  const assessments=before!==undefined&&after!==undefined?{before,after}:null;if(!assessments)warnings.push('身体评估对比无法确认')
  let feedback:SafeSnapshot['feedback']=null
  if(object(snap.feedback_distribution)&&natural(snap.feedback_distribution.easy)&&natural(snap.feedback_distribution.moderate)&&natural(snap.feedback_distribution.hard)&&natural(snap.feedback_distribution.total)&&snap.feedback_distribution.total===snap.feedback_distribution.easy+snap.feedback_distribution.moderate+snap.feedback_distribution.hard)feedback=snap.feedback_distribution as unknown as StageReportSnapshot['feedback_distribution'];else warnings.push('反馈分布无法确认')
  const summary=(raw:unknown,student=false)=>{const seen=new Set<string>();return Array.isArray(raw)&&raw.every(item=>{if(!object(item)||!id(item.class_record_id)||!student&&(!id(item.trainer_id)||!text(item.trainer_name)||!text(item.comment))||student&&(!id(item.feedback_id)||!['easy','moderate','hard'].includes(String(item.feeling))||!text(item.improvement_note)||!text(item.comment))||!realDate(item.date))return false;const key=String(student?item.feedback_id:item.class_record_id);if(seen.has(key))return false;seen.add(key);return true})}
  const trainerSummaries=summary(snap.trainer_comment_summary)?snap.trainer_comment_summary as StageReportSnapshot['trainer_comment_summary']:null;if(!trainerSummaries)warnings.push('训练师课时总结无法确认')
  const studentSummaries=summary(snap.student_feedback_summary,true)?snap.student_feedback_summary as StageReportSnapshot['student_feedback_summary']:null;if(!studentSummaries)warnings.push('学员反馈摘要无法确认')
  return{report:value,snapshot:{base:{schema_version:snap.schema_version,generated_at:snap.generated_at,period:snap.period,total_sessions:snap.total_sessions},attendance,ratingTrend,assessments,feedback,trainerSummaries,studentSummaries,warnings}}
}
