import type { AuthenticatedUser, UserRole } from '@/api/modules/auth'
import type { MembershipChange, MembershipSnapshot, StudentProfile, StudentUpdate } from '@/api/modules/members'

type RecordValue = Record<string, unknown>
const roles: UserRole[] = ['super_admin','company_admin','store_manager','trainer','student']
const kinds = ['count','month','quarter','year','stored_value'] as const
const validity = ['active','expiring','expired','not_started'] as const
const changeKinds = ['create','renew','replace','balance_correction','attendance_deduction','attendance_correction'] as const
const genders = ['unspecified','female','male','other'] as const

function record(value:unknown):value is RecordValue{return Boolean(value)&&typeof value==='object'&&!Array.isArray(value)}
function text(value:unknown,max:number,blank=true){return typeof value==='string'&&value.length<=max&&(blank||value.trim().length>0)&&!/[<>\u0000-\u001f\u007f]/.test(value)}
function id(value:unknown){return typeof value==='string'&&/^[1-9]\d*$/.test(value)}
function nullableId(value:unknown){return value===null||id(value)}
function integer(value:unknown){return typeof value==='number'&&Number.isSafeInteger(value)&&value>=0}
export function realDate(value:unknown):value is string{
  if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return false
  const [year,month,day]=value.split('-').map(Number);const parsed=new Date(Date.UTC(year,month-1,day))
  return parsed.getUTCFullYear()===year&&parsed.getUTCMonth()===month-1&&parsed.getUTCDate()===day
}
function iso(value:unknown){return typeof value==='string'&&Number.isFinite(Date.parse(value))}
export function shanghaiToday(now=Date.now()){return new Date(now+8*60*60*1000).toISOString().slice(0,10)}
function addDays(value:string,days:number){const [y,m,d]=value.split('-').map(Number);return new Date(Date.UTC(y,m-1,d+days)).toISOString().slice(0,10)}

export function parseActor(value:unknown,expected?:AuthenticatedUser):AuthenticatedUser|null{
  if(!record(value)||!id(value.id)||!text(value.mobile,32,false)||!text(value.name,100,false)||typeof value.avatar!=='string'||value.avatar.length>1024||!roles.includes(value.role as UserRole)||!nullableId(value.company_id)||!nullableId(value.primary_store_id)||value.status!=='active')return null
  const actor=value as unknown as AuthenticatedUser
  if(expected&&(actor.id!==expected.id||actor.role!==expected.role||actor.company_id!==expected.company_id||actor.primary_store_id!==expected.primary_store_id||actor.mobile!==expected.mobile||expected.status!=='active'))return null
  return actor
}

export function actorIdentity(value:AuthenticatedUser|null|undefined){return value?`${value.id}|${value.role}|${value.company_id??''}|${value.primary_store_id??''}|${value.status}`:''}

export function parseMembership(value:unknown,today=shanghaiToday()):StudentProfile['membership']|null{
  if(!record(value)||!kinds.includes(value.kind as typeof kinds[number])||!realDate(value.starts_on)||!realDate(value.expires_on)||value.starts_on>value.expires_on||!integer(value.balance)||!validity.includes(value.validity_status as typeof validity[number]))return null
  if(['month','quarter','year'].includes(value.kind as string)&&value.balance!==0)return null
  const expected=value.starts_on>today?'not_started':value.expires_on<today?'expired':value.expires_on<addDays(today,7)?'expiring':'active'
  if(value.validity_status!==expected)return null
  return value as unknown as StudentProfile['membership']
}

function parseSnapshot(value:unknown):MembershipSnapshot|null{
  if(!record(value)||!kinds.includes(value.kind as typeof kinds[number])||!realDate(value.starts_on)||!realDate(value.expires_on)||value.starts_on>value.expires_on||!integer(value.balance))return null
  if(['month','quarter','year'].includes(value.kind as string)&&value.balance!==0)return null
  return value as unknown as MembershipSnapshot
}

export function parseStudent(value:unknown,actor:AuthenticatedUser):StudentProfile|null{
  if(!record(value)||!id(value.id)||value.company_id!==actor.company_id||value.status!=='active'||!record(value.account)||value.account.id!==actor.id||value.account.status!=='active'||!text(value.account.mobile,32,false)||!text(value.account.name,100,false)||typeof value.account.avatar!=='string')return null
  if(!record(value.home_store)||!id(value.home_store.id)||!text(value.home_store.name,100,false))return null
  if(value.primary_trainer!==null&&(!record(value.primary_trainer)||!id(value.primary_trainer.id)||!text(value.primary_trainer.name,100,false)))return null
  if(!genders.includes(value.gender as typeof genders[number])||(value.birth_date!==null&&!realDate(value.birth_date)))return null
  if(!text(value.emergency_contact,200)||!text(value.health_notes,10000)||!text(value.injury_history,10000)||!text(value.contraindications,10000)||!text(value.training_goal,500)||!text(value.preferred_style,200))return null
  if(!parseMembership(value.membership)||!iso(value.created_at)||!iso(value.updated_at))return null
  return value as unknown as StudentProfile
}

function snapshotEqual(left:MembershipSnapshot|StudentProfile['membership'],right:MembershipSnapshot){return left.kind===right.kind&&left.starts_on===right.starts_on&&left.expires_on===right.expires_on&&left.balance===right.balance}
function compareChange(left:MembershipChange,right:MembershipChange){const time=Date.parse(right.operated_at)-Date.parse(left.operated_at);return time||Number(BigInt(right.id)-BigInt(left.id))}

export function parseMembershipChanges(raw:unknown,current:StudentProfile['membership']){
  if(!Array.isArray(raw))return {items:[] as MembershipChange[],invalidCount:1,rawEmpty:false,converged:false}
  const counts=new Map<string,number>();for(const value of raw)if(record(value)&&id(value.id)){const itemId=value.id as string;counts.set(itemId,(counts.get(itemId)??0)+1)}
  const items:MembershipChange[]=[];let invalidCount=0
  for(const value of raw){
    if(!record(value)||!id(value.id)||counts.get(value.id as string)!==1||!changeKinds.includes(value.kind as typeof changeKinds[number])||!text(value.reason,500,false)||!record(value.actor)||!id(value.actor.id)||!text(value.actor.name,100,false)||!iso(value.operated_at)){invalidCount++;continue}
    const before=value.before_snapshot===null?null:parseSnapshot(value.before_snapshot),after=parseSnapshot(value.after_snapshot)
    if(!after||(value.before_snapshot!==null&&!before)||(value.kind==='create'&&before!==null)){invalidCount++;continue}
    items.push({...value,before_snapshot:before,after_snapshot:after} as MembershipChange)
  }
  items.sort(compareChange)
  return {items,invalidCount,rawEmpty:raw.length===0,converged:items.length>0?snapshotEqual(current,items[0].after_snapshot):raw.length===0}
}

export function accountDraft(user:AuthenticatedUser){return {name:user.name,avatar:user.avatar}}
export function validateName(value:string){const trimmed=value.trim();return text(trimmed,100,false)?trimmed:null}
export function accountChanges(form:{name:string;avatar:string[]},baseline:{name:string;avatar:string}){
  const payload:{name?:string;avatar?:string}={};const name=form.name.trim(),avatar=form.avatar[0]??''
  if(name!==baseline.name)payload.name=name;if(avatar!==baseline.avatar)payload.avatar=avatar
  return payload
}

export type StudentDraft=Pick<StudentProfile,'gender'|'birth_date'|'emergency_contact'|'training_goal'|'preferred_style'>
export function studentDraft(value:StudentProfile):StudentDraft{return {gender:value.gender,birth_date:value.birth_date,emergency_contact:value.emergency_contact,training_goal:value.training_goal,preferred_style:value.preferred_style}}
export function validateStudentDraft(value:StudentDraft,today=shanghaiToday()){
  const errors:Record<string,string>={}
  if(!genders.includes(value.gender))errors.gender='请选择有效性别'
  if(value.birth_date!==null&&(!realDate(value.birth_date)||value.birth_date>today))errors.birth_date='请输入有效出生日期，且不能晚于今天'
  if(!text(value.emergency_contact,200))errors.emergency_contact='紧急联系人内容格式不正确或过长'
  if(!text(value.training_goal,500))errors.training_goal='训练目标包含不支持的字符或内容过长'
  if(!text(value.preferred_style,200))errors.preferred_style='偏好风格包含不支持的字符或内容过长'
  return errors
}
export function studentChanges(value:StudentDraft,baseline:StudentDraft):StudentUpdate{
  const payload:StudentUpdate={};for(const key of Object.keys(value) as (keyof StudentDraft)[])if(value[key]!==baseline[key])(payload as Record<string,unknown>)[key]=value[key]
  return payload
}
export function immutableStudentEqual(left:StudentProfile,right:StudentProfile){return left.id===right.id&&left.company_id===right.company_id&&JSON.stringify(left.account)===JSON.stringify(right.account)&&JSON.stringify(left.home_store)===JSON.stringify(right.home_store)&&JSON.stringify(left.primary_trainer)===JSON.stringify(right.primary_trainer)&&left.status===right.status&&left.health_notes===right.health_notes&&left.injury_history===right.injury_history&&left.contraindications===right.contraindications&&JSON.stringify(left.membership)===JSON.stringify(right.membership)}
