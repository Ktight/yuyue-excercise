import axios from 'axios'
import type { StudentProfile } from '@/api/modules/members'
import type { ReportAssessmentSnapshot, StageReport, StageReportSnapshot, StageReportUpdate } from '@/api/modules/reports'

export const shanghaiToday=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())
export function validDate(value:string){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;const parsed=new Date(`${value}T00:00:00+08:00`);return!Number.isNaN(parsed.getTime())&&new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(parsed)===value}
const record=(value:unknown):value is Record<string,unknown>=>Boolean(value)&&typeof value==='object'&&!Array.isArray(value)
const text=(value:unknown):value is string=>typeof value==='string'
const nonempty=(value:unknown):value is string=>text(value)&&Boolean(value.trim())
const identifier=(value:unknown):value is string=>text(value)&&/^[1-9]\d*$/.test(value)
const mediaReference=(value:unknown)=>text(value)&&value.startsWith('media:')
const natural=(value:unknown)=>Number.isInteger(value)&&Number(value)>=0
const assessment=(value:unknown):value is ReportAssessmentSnapshot|null=>value===null||(record(value)&&identifier(value.id)&&validDate(String(value.assess_date))&&(value.height===null||typeof value.height==='number')&&(value.weight===null||typeof value.weight==='number')&&text(value.posture_spine)&&text(value.posture_pelvis)&&text(value.posture_shoulder)&&(value.flexibility_score===null||typeof value.flexibility_score==='number')&&(value.core_strength_score===null||typeof value.core_strength_score==='number')&&Array.isArray(value.photos)&&value.photos.every(mediaReference)&&text(value.notes))
const attendance=(value:unknown):value is StageReportSnapshot['attendance']=>record(value)&&['present','late','absent','leave','total'].every(key=>natural(value[key]))&&(value.attendance_rate===null||(typeof value.attendance_rate==='number'&&Number.isFinite(value.attendance_rate)))
const ratings=(value:unknown):value is StageReportSnapshot['rating_trend']=>Array.isArray(value)&&value.every(row=>record(row)&&validDate(String(row.date))&&Number.isInteger(row.rating)&&Number(row.rating)>=1&&Number(row.rating)<=5)
const distribution=(value:unknown):value is StageReportSnapshot['feedback_distribution']=>record(value)&&['easy','moderate','hard','total'].every(key=>natural(value[key]))
const trainerComments=(value:unknown):value is StageReportSnapshot['trainer_comment_summary']=>Array.isArray(value)&&value.every(row=>record(row)&&identifier(row.class_record_id)&&validDate(String(row.date))&&identifier(row.trainer_id)&&nonempty(row.trainer_name)&&text(row.comment))
const studentComments=(value:unknown):value is StageReportSnapshot['student_feedback_summary']=>Array.isArray(value)&&value.every(row=>record(row)&&identifier(row.feedback_id)&&identifier(row.class_record_id)&&validDate(String(row.date))&&['easy','moderate','hard'].includes(String(row.feeling))&&text(row.improvement_note)&&text(row.comment))

export function validSnapshot(value:unknown):value is StageReportSnapshot{
  if(!record(value)||!Number.isInteger(value.schema_version)||Number(value.schema_version)<1||!text(value.generated_at)||Number.isNaN(Date.parse(value.generated_at))||!natural(value.total_sessions))return false
  if(!record(value.period)||!validDate(String(value.period.start_date))||!validDate(String(value.period.end_date)))return false
  if(!attendance(value.attendance)||!ratings(value.rating_trend))return false
  if(!record(value.assessment_comparison)||!assessment(value.assessment_comparison.before)||!assessment(value.assessment_comparison.after))return false
  if(!distribution(value.feedback_distribution)||!trainerComments(value.trainer_comment_summary)||!studentComments(value.student_feedback_summary))return false
  return true
}

export function validStudent(item:unknown,user:{id:string;company_id:string|null}):item is StudentProfile{return record(item)&&identifier(item.id)&&item.company_id===user.company_id&&item.status==='active'&&record(item.account)&&item.account.status==='active'&&record(item.primary_trainer)&&item.primary_trainer.id===user.id}

export function validReportEnvelope(item:unknown,user:{id:string;company_id:string|null},studentIds:Set<string>,expectedId?:string):item is StageReport{
  if(!record(item)||!identifier(item.id)||(expectedId&&item.id!==expectedId))return false
  if(item.company_id!==user.company_id||!identifier(item.student_id)||!studentIds.has(item.student_id)||!record(item.student)||item.student.id!==item.student_id||!text(item.student.name)||!text(item.student.mobile))return false
  if(!Number.isInteger(item.version)||Number(item.version)<1||!text(item.status)||!['draft','published'].includes(item.status)||!text(item.start_date)||!validDate(item.start_date)||!text(item.end_date)||!validDate(item.end_date)||item.start_date>item.end_date)return false
  if(!identifier(item.generated_by_id)||!record(item.generated_by)||item.generated_by.id!==item.generated_by_id||!text(item.generated_by.name)||!record(item.snapshot)||!Number.isInteger(item.snapshot.schema_version)||Number(item.snapshot.schema_version)<1||!text(item.snapshot.generated_at)||Number.isNaN(Date.parse(item.snapshot.generated_at))||!record(item.snapshot.period)||!validDate(String(item.snapshot.period.start_date))||!validDate(String(item.snapshot.period.end_date)))return false
  if(item.snapshot.period.start_date!==item.start_date||item.snapshot.period.end_date!==item.end_date)return false
  if(!text(item.trainer_comment)||!text(item.next_stage_advice)||!text(item.created_at)||Number.isNaN(Date.parse(item.created_at))||!text(item.updated_at)||Number.isNaN(Date.parse(item.updated_at)))return false
  if(item.status==='draft'&&(item.generated_by_id!==user.id||item.published_at!==null))return false
  if(item.status==='published'&&(!text(item.published_at)||Number.isNaN(Date.parse(item.published_at))))return false
  return true
}

export function validReport(item:unknown,user:{id:string;company_id:string|null},studentIds:Set<string>,expectedId?:string):item is StageReport{return validReportEnvelope(item,user,studentIds,expectedId)&&validSnapshot(item.snapshot)}

export function snapshotSections(value:StageReportSnapshot){
  const assessmentGroup:Record<string,unknown>=record(value.assessment_comparison)?value.assessment_comparison:{},beforeValue=assessmentGroup['before'],afterValue=assessmentGroup['after'],beforeValid=assessment(beforeValue),afterValid=assessment(afterValue)
  const result={
    totalSessions:natural(value.total_sessions)?value.total_sessions:null,
    attendance:attendance(value.attendance)?value.attendance:null,
    ratingTrend:ratings(value.rating_trend)?value.rating_trend:null,
    before:beforeValid?beforeValue:null,beforeValid,
    after:afterValid?afterValue:null,afterValid,
    feedbackDistribution:distribution(value.feedback_distribution)?value.feedback_distribution:null,
    trainerComments:trainerComments(value.trainer_comment_summary)?value.trainer_comment_summary:null,
    studentFeedbacks:studentComments(value.student_feedback_summary)?value.student_feedback_summary:null,
    warnings:[] as string[],
  }
  if(result.totalSessions===null)result.warnings.push('总课次数据无法显示。')
  if(!result.attendance)result.warnings.push('部分出勤数据无法显示。')
  if(!result.ratingTrend)result.warnings.push('部分评分数据无法显示。')
  if(!beforeValid||!afterValid)result.warnings.push('部分体测数据无法显示。')
  if(!result.feedbackDistribution)result.warnings.push('部分反馈分布无法显示。')
  if(!result.trainerComments)result.warnings.push('部分训练评语无法显示。')
  if(!result.studentFeedbacks)result.warnings.push('部分学员反馈摘要无法显示。')
  return result
}

export const reportValues=(item:StageReport):StageReportUpdate=>({start_date:item.start_date,end_date:item.end_date,trainer_comment:item.trainer_comment,next_stage_advice:item.next_stage_advice})

export function safeReportError(error:unknown,fallback:string){
  if(!axios.isAxiosError(error)||!error.response)return'无法连接服务器，请保留当前内容后重试。'
  const code=error.response.data?.error?.code
  const stable:Record<string,string>={date_order:'结束日期不能早于开始日期。',future_date:'结束日期不能晚于今天。',stage_report_published:'报告已经发布，不能继续修改或刷新。',stage_report_version_conflict:'报告版本已变化，请核对最新状态。',company_contract_inactive:'当前公司暂不可开展业务。',student_disabled:'该学员当前已停用。'}
  if(stable[code])return stable[code]
  if(error.response.status===401)return'登录状态已失效，请重新登录。'
  if(error.response.status===403)return'当前账号无权执行此操作。'
  if(error.response.status===404)return'报告或学员不存在，或已不在当前范围。'
  if(error.response.status===409)return'报告状态已变化，请核对最新事实。'
  if(error.response.status>=500)return'服务暂时不可用，请稍后重试。'
  return fallback
}
