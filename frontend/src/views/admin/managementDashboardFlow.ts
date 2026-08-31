import axios from 'axios'

import type { AuthenticatedUser } from '@/api/modules/auth'
import type { DashboardParams, Period } from '@/api/modules/dashboard'

export type PartitionStatus='ready'|'partial'|'invalid'|'empty'
export interface ManagementDashboardView{
  period:Period
  summary:{student_total:number;active_student_count:number;new_student_count:number;course_count:number;booking_count:number;attendance:{present:number;late:number;absent:number;leave:number;total:number;attendance_rate:number|null}}
  new_students_by_month:Array<{month:string;count:number}>;month_status:PartitionStatus
  stores:Array<{store_id:string;company_id:string;name:string;course_count:number;booking_count:number;attendance_rate:number|null;occupied_minutes:number;available_room_minutes:number;utilization_rate:number|null}>;store_status:PartitionStatus
  trainer_ranking:Array<{trainer_id:string;name:string;course_count:number;service_student_count:number;average_rating:number|null}>;trainer_status:PartitionStatus
  membership_consumption:{count_units:number;stored_value_cents:number}
  warnings:string[]
}

const managers=['super_admin','company_admin','store_manager'] as const
const record=(value:unknown):value is Record<string,unknown>=>Boolean(value)&&typeof value==='object'&&!Array.isArray(value)
const positiveId=(value:unknown):value is string=>typeof value==='string'&&/^[1-9]\d*$/.test(value)
const count=(value:unknown):value is number=>Number.isInteger(value)&&Number(value)>=0
const integer=(value:unknown):value is number=>Number.isInteger(value)
const finiteBetween=(value:unknown,min:number,max:number):value is number=>typeof value==='number'&&Number.isFinite(value)&&value>=min&&value<=max
const safeText=(value:unknown):value is string=>typeof value==='string'&&Boolean(value.trim())&&value.length<=100&&!/[<>\u0000-\u001f]/.test(value)
const rounded=(value:number)=>Math.round((value+Number.EPSILON)*10)/10
function status(raw:unknown[],valid:number,invalid:number):PartitionStatus{return invalid?(valid?'partial':'invalid'):(raw.length?'ready':'empty')}

export function isActiveManager(value:AuthenticatedUser|null|undefined){if(!value||value.status!=='active'||!managers.includes(value.role as typeof managers[number])||!positiveId(value.id))return false;if(value.role==='super_admin')return value.company_id===null&&value.primary_store_id===null;if(value.role==='company_admin')return positiveId(value.company_id);return positiveId(value.company_id)&&positiveId(value.primary_store_id)}
export function shanghaiToday(){return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())}
export function validDate(value:unknown):value is string{if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;const[y,m,d]=value.split('-').map(Number),parsed=new Date(Date.UTC(y,m-1,d));return parsed.getUTCFullYear()===y&&parsed.getUTCMonth()===m-1&&parsed.getUTCDate()===d}
function day(value:string){const[y,m,d]=value.split('-').map(Number);return Date.UTC(y,m-1,d)/86_400_000}
export function validateManagementRange(start:string,end:string,today=shanghaiToday()){
  const errors:{start_date?:string;end_date?:string}={}
  if(!validDate(start))errors.start_date='请选择真实有效的开始日期。'
  if(!validDate(end))errors.end_date='请选择真实有效的结束日期。'
  if(Object.keys(errors).length)return errors
  if(start>end)errors.end_date='结束日期不能早于开始日期。'
  else if(end>today)errors.end_date='结束日期不能晚于今天。'
  else if(day(end)-day(start)>365)errors.end_date='统计区间最多为 366 个自然日。'
  return errors
}
export function expectedManagementPeriod(params:DashboardParams|undefined,today=shanghaiToday()):Period{return params?{start_date:params.start_date!,end_date:params.end_date!}:{start_date:`${today.slice(0,8)}01`,end_date:today}}
function validScope(value:unknown,actor:AuthenticatedUser){if(!record(value))return false;if(actor.role==='super_admin')return value.type==='platform'&&value.company_id===null&&value.store_id===null;if(actor.role==='company_admin')return positiveId(actor.company_id)&&value.type==='company'&&value.company_id===actor.company_id&&value.store_id===null;return positiveId(actor.company_id)&&positiveId(actor.primary_store_id)&&value.type==='store'&&value.company_id===actor.company_id&&value.store_id===actor.primary_store_id}
export function parseManagementDashboard(value:unknown,actor:AuthenticatedUser,period:Period):ManagementDashboardView|null{
  if(!isActiveManager(actor)||!record(value)||value.kind!=='management'||value.role!==actor.role||!validScope(value.scope,actor)||!record(value.period)||value.period.start_date!==period.start_date||value.period.end_date!==period.end_date)return null
  if(!record(value.summary)||!Array.isArray(value.new_students_by_month)||!Array.isArray(value.stores)||!Array.isArray(value.trainer_ranking)||!record(value.membership_consumption))return null
  const summary=value.summary,attendance=summary.attendance
  if(!count(summary.student_total)||!count(summary.active_student_count)||summary.active_student_count>summary.student_total||!count(summary.new_student_count)||!count(summary.course_count)||!count(summary.booking_count)||!record(attendance))return null
  if(!count(attendance.present)||!count(attendance.late)||!count(attendance.absent)||!count(attendance.leave)||!count(attendance.total)||attendance.total!==attendance.present+attendance.late+attendance.absent+attendance.leave)return null
  if(attendance.total===0?attendance.attendance_rate!==null:!finiteBetween(attendance.attendance_rate,0,100)||attendance.attendance_rate!==rounded((attendance.present+attendance.late)*100/attendance.total))return null

  const monthCounts=new Map<string,number>();for(const item of value.new_students_by_month)if(record(item)&&typeof item.month==='string')monthCounts.set(item.month,(monthCounts.get(item.month)??0)+1)
  const months:ManagementDashboardView['new_students_by_month']=[];let monthInvalid=0,previousMonth=''
  for(const item of value.new_students_by_month){if(!record(item)||typeof item.month!=='string'||!/^\d{4}-(0[1-9]|1[0-2])$/.test(item.month)||monthCounts.get(item.month)!==1||!count(item.count)||(previousMonth&&item.month<=previousMonth)){monthInvalid++;continue}previousMonth=item.month;months.push({month:item.month,count:item.count})}

  const rawStores=value.stores,storeIds=new Map<string,number>();for(const item of rawStores)if(record(item)&&positiveId(item.store_id))storeIds.set(item.store_id,(storeIds.get(item.store_id)??0)+1)
  const stores:ManagementDashboardView['stores']=[];let storeInvalid=0
  for(const item of rawStores){if(!record(item)||!positiveId(item.store_id)||storeIds.get(item.store_id)!==1||!positiveId(item.company_id)||!safeText(item.name)||!count(item.course_count)||!count(item.booking_count)||!count(item.occupied_minutes)||!count(item.available_room_minutes)||(item.attendance_rate!==null&&!finiteBetween(item.attendance_rate,0,100))){storeInvalid++;continue}
    const scopeOk=actor.role==='super_admin'||item.company_id===actor.company_id&&(actor.role!=='store_manager'||item.store_id===actor.primary_store_id),expected=item.available_room_minutes===0?null:rounded(item.occupied_minutes*100/item.available_room_minutes)
    if(!scopeOk||(item.available_room_minutes===0?(item.occupied_minutes!==0||item.utilization_rate!==null):!finiteBetween(item.utilization_rate,0,100)||item.utilization_rate!==expected)){storeInvalid++;continue}
    const attendanceRate:number|null=item.attendance_rate===null?null:Number(item.attendance_rate)
    const utilizationRate:number|null=item.utilization_rate===null?null:Number(item.utilization_rate)
    stores.push({store_id:item.store_id,company_id:item.company_id,name:item.name.trim(),course_count:item.course_count,booking_count:item.booking_count,attendance_rate:attendanceRate,occupied_minutes:item.occupied_minutes,available_room_minutes:item.available_room_minutes,utilization_rate:utilizationRate})
  }

  const rawTrainers=value.trainer_ranking,trainerIds=new Map<string,number>();for(const item of rawTrainers)if(record(item)&&positiveId(item.trainer_id))trainerIds.set(item.trainer_id,(trainerIds.get(item.trainer_id)??0)+1)
  const trainers:ManagementDashboardView['trainer_ranking']=[];let trainerInvalid=0
  for(const item of rawTrainers){if(!record(item)||!positiveId(item.trainer_id)||trainerIds.get(item.trainer_id)!==1||!safeText(item.name)||!count(item.course_count)||!count(item.service_student_count)||(item.average_rating!==null&&!finiteBetween(item.average_rating,1,5))){trainerInvalid++;continue}trainers.push({trainer_id:item.trainer_id,name:item.name.trim(),course_count:item.course_count,service_student_count:item.service_student_count,average_rating:item.average_rating})}
  for(let index=1;index<trainers.length;index++){const before=trainers[index-1],current=trainers[index];if(current.course_count>before.course_count||(current.course_count===before.course_count&&BigInt(current.trainer_id)<BigInt(before.trainer_id))){trainerInvalid+=trainers.length;trainers.splice(0);break}}
  if(!integer(value.membership_consumption.count_units)||!integer(value.membership_consumption.stored_value_cents))return null
  const month_status=status(value.new_students_by_month,months.length,monthInvalid),store_status=status(rawStores,stores.length,storeInvalid),trainer_status=status(rawTrainers,trainers.length,trainerInvalid),warnings:string[]=[]
  if(month_status==='partial')warnings.push('部分新增学员趋势数据异常，已隐藏。');if(store_status==='partial')warnings.push('部分门店统计数据异常，已隐藏。');if(trainer_status==='partial')warnings.push('部分训练师授课量数据异常，已隐藏。')
  const attendanceRate:number|null=attendance.attendance_rate===null?null:Number(attendance.attendance_rate)
  return{period:{start_date:period.start_date,end_date:period.end_date},summary:{student_total:summary.student_total,active_student_count:summary.active_student_count,new_student_count:summary.new_student_count,course_count:summary.course_count,booking_count:summary.booking_count,attendance:{present:attendance.present,late:attendance.late,absent:attendance.absent,leave:attendance.leave,total:attendance.total,attendance_rate:attendanceRate}},new_students_by_month:months,month_status,stores,store_status,trainer_ranking:trainers,trainer_status,membership_consumption:{count_units:value.membership_consumption.count_units,stored_value_cents:value.membership_consumption.stored_value_cents},warnings}
}
export function safeManagementDashboardError(error:unknown){
  if(!axios.isAxiosError(error)||!error.response)return'无法连接服务器，请检查网络后重试。'
  const code=typeof error.response.data?.error?.code==='string'?error.response.data.error.code:''
  const stable:Record<string,string>={date_order:'结束日期不能早于开始日期。',future_end_date:'结束日期不能晚于今天。',date_range_too_large:'统计区间最多为 366 个自然日。'}
  if(stable[code])return stable[code]
  if(error.response.status===401)return'登录状态已失效，请重新登录。'
  if(error.response.status===403)return'当前账号无权查看经营看板。'
  if(error.response.status===404)return'经营看板不存在或当前不可见。'
  if(error.response.status===400)return'日期范围无效，请调整后重试。'
  if(error.response.status>=500)return'经营看板暂不可用，请稍后重试。'
  return'经营看板读取失败，请稍后重试。'
}
