import type { AuthenticatedUser } from '@/api/modules/auth'
import type { DashboardParams, StudentDashboard } from '@/api/modules/dashboard'

type Dict=Record<string,unknown>
const object=(value:unknown):value is Dict=>Boolean(value)&&typeof value==='object'&&!Array.isArray(value)
const id=(value:unknown)=>typeof value==='string'&&/^[1-9]\d*$/.test(value)
const natural=(value:unknown)=>Number.isInteger(value)&&Number(value)>=0
const finite=(value:unknown,min:number,max:number)=>typeof value==='number'&&Number.isFinite(value)&&value>=min&&value<=max
const halfUp=(value:number)=>Math.floor(value*10+0.5+Number.EPSILON)/10

export function realDate(value:unknown):value is string{
  if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return false
  const[y,m,d]=value.split('-').map(Number),date=new Date(Date.UTC(y,m-1,d))
  return date.getUTCFullYear()===y&&date.getUTCMonth()===m-1&&date.getUTCDate()===d
}
export function shanghaiToday(now=Date.now()){return new Date(now+8*60*60*1000).toISOString().slice(0,10)}
export function defaultStudentPeriod(today=shanghaiToday()){
  const[y,m,d]=today.split('-').map(Number),start=new Date(Date.UTC(y,m-1,d-89))
  return{start_date:`${start.getUTCFullYear()}-${String(start.getUTCMonth()+1).padStart(2,'0')}-${String(start.getUTCDate()).padStart(2,'0')}`,end_date:today}
}
export function validateStudentRange(start:string,end:string,today=shanghaiToday()){
  const errors:{start_date?:string;end_date?:string}={}
  if(!start)errors.start_date='请输入完整的开始日期。';else if(!realDate(start))errors.start_date='请输入真实有效的开始日期。'
  if(!end)errors.end_date='请输入完整的结束日期。';else if(!realDate(end))errors.end_date='请输入真实有效的结束日期。'
  if(Object.keys(errors).length)return errors
  if(start>end)errors.end_date='结束日期不能早于开始日期。'
  else if(end>today)errors.end_date='结束日期不能晚于今天。'
  else if((Date.parse(`${end}T00:00:00Z`)-Date.parse(`${start}T00:00:00Z`))/86_400_000>365)errors.end_date='统计区间最多为 366 个自然日。'
  return errors
}
export function exactStudentParams(value:unknown):value is Required<DashboardParams>{
  if(!object(value))return false
  const keys=Object.keys(value)
  return keys.length===2&&keys.includes('start_date')&&keys.includes('end_date')&&typeof value.start_date==='string'&&typeof value.end_date==='string'
}

export type TrendStatus='ready'|'partial'|'invalid'|'empty'
export interface StudentDashboardView{
  period:{start_date:string;end_date:string}
  summary:StudentDashboard['summary']
  rating_trend:StudentDashboard['rating_trend']
  trendStatus:TrendStatus
  warnings:string[]
}
export function parseStudentPersonalDashboard(raw:unknown,actor:AuthenticatedUser,expected:{start_date:string;end_date:string}):StudentDashboardView|null{
  if(!object(raw)||actor.role!=='student'||actor.status!=='active'||!id(actor.id)||!id(actor.company_id)||raw.kind!=='student'||raw.role!=='student')return null
  const scope=raw.scope,period=raw.period,summary=raw.summary
  if(!object(scope)||scope.type!=='student'||!id(scope.student_id)||scope.company_id!==actor.company_id)return null
  if(!object(period)||period.start_date!==expected.start_date||period.end_date!==expected.end_date)return null
  if(!object(summary)||!natural(summary.completed_record_count)||!(summary.average_rating===null||finite(summary.average_rating,1,5)))return null
  const attendance=summary.attendance
  if(!object(attendance)||!natural(attendance.present)||!natural(attendance.late)||!natural(attendance.absent)||!natural(attendance.leave)||!natural(attendance.total))return null
  const total=Number(attendance.present)+Number(attendance.late)+Number(attendance.absent)+Number(attendance.leave)
  if(attendance.total!==total)return null
  const expectedRate=total===0?null:halfUp((Number(attendance.present)+Number(attendance.late))*100/total)
  if(attendance.attendance_rate!==expectedRate)return null
  if(!Array.isArray(raw.rating_trend))return null
  const rating_trend:StudentDashboard['rating_trend']=[],seen=new Set<string>();let previous='',invalid=0
  for(const point of raw.rating_trend){
    if(!object(point)||!realDate(point.week_start)||new Date(`${point.week_start}T00:00:00Z`).getUTCDay()!==1||!finite(point.average_rating,0,5)||seen.has(point.week_start)||point.week_start<=previous){invalid++;continue}
    seen.add(point.week_start);previous=point.week_start;rating_trend.push({week_start:point.week_start,average_rating:Number(point.average_rating)})
  }
  const trendStatus:TrendStatus=raw.rating_trend.length===0?'empty':rating_trend.length===0?'invalid':invalid?'partial':'ready'
  return{period:{start_date:expected.start_date,end_date:expected.end_date},summary:summary as unknown as StudentDashboard['summary'],rating_trend,trendStatus,warnings:invalid&&rating_trend.length?['部分评分趋势数据异常，已隐藏。']:[]}
}

export function safeStudentDataError(caught:unknown,subject='个人训练数据'){
  if(!object(caught)||!object(caught.response))return'无法连接服务器，请检查网络后重试。'
  const status=caught.response.status,body=caught.response.data,code=object(body)&&object(body.error)?String(body.error.code??''):''
  if(status===401)return'登录状态已失效，请重新登录。'
  if(status===403)return`当前账号无权查看${subject}。`
  if(status===404)return`${subject}不存在或当前不可见。`
  if(status===400){const known:Record<string,string>={date_order:'开始日期不能晚于结束日期。',future_end_date:'结束日期不能晚于今天。',date_range_too_large:'统计区间最多为 366 个自然日。'};return known[code]??'日期范围无效，请修正后重试。'}
  return`${subject}暂时无法读取，请稍后重试。`
}
