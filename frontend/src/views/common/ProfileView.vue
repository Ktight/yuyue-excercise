<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { authApi, type AuthenticatedUser } from '@/api/modules/auth'
import { studentsApi, type StudentProfile, type StudentUpdate } from '@/api/modules/members'
import PrivateImageUploader from '@/components/common/PrivateImageUploader.vue'
import { useUnsavedChangesGuard } from '@/composables/useUnsavedChangesGuard'
import { useAuthStore } from '@/stores/auth'
import { accountChanges, accountDraft, actorIdentity, immutableStudentEqual, parseActor, parseStudent, shanghaiToday, studentChanges, studentDraft, type StudentDraft, validateName, validateStudentDraft } from '@/utils/profileMembershipRuntime'

type State='loading'|'ready'|'error'|'idle'
type Feedback={kind:'success'|'error';message:string}|null
const auth=useAuthStore(),route=useRoute()
const accountState=ref<State>('loading'),studentState=ref<State>('idle'),accountFeedback=ref<Feedback>(null),studentFeedback=ref<Feedback>(null)
const accountErrors=reactive<Record<string,string>>({}),studentErrors=reactive<Record<string,string>>({})
const savingAccount=ref(false),savingStudent=ref(false),mediaBusy=ref(false),student=ref<StudentProfile|null>(null),loadedActor=ref<AuthenticatedUser|null>(null)
const accountForm=reactive({name:'',avatar:[] as string[]}),studentForm=reactive<StudentDraft>({gender:'unspecified',birth_date:null,emergency_contact:'',training_goal:'',preferred_style:''})
const accountBaseline=ref<{name:string;avatar:string}|null>(null),studentBaseline=ref<StudentDraft|null>(null),studentFactBaseline=ref<StudentProfile|null>(null)
const avatarUploader=ref<{markBound:(references:string[])=>void}|null>(null),bypassDirtyGuard=ref(false)
let accountGeneration=0,studentGeneration=0,accountFlight:Promise<void>|null=null,studentFlight:Promise<void>|null=null,accountSaveGeneration=0,studentSaveGeneration=0
const isStudent=computed(()=>loadedActor.value?.role==='student'),today=computed(()=>shanghaiToday())
const accountDirty=computed(()=>Boolean(accountBaseline.value)&&JSON.stringify({name:accountForm.name,avatar:accountForm.avatar[0]??''})!==JSON.stringify(accountBaseline.value))
const studentDirty=computed(()=>Boolean(studentBaseline.value)&&JSON.stringify(studentForm)!==JSON.stringify(studentBaseline.value))
const pageDirty=computed(()=>(accountState.value==='ready'&&accountDirty.value)||(studentState.value==='ready'&&studentDirty.value))
useUnsavedChangesGuard(pageDirty,bypassDirtyGuard)

function clear(record:Record<string,string>){for(const key of Object.keys(record))delete record[key]}
function safeFailure(error:unknown,fallback:string,fields:Record<string,string>={}){
  const output:Record<string,string>={};if(!axios.isAxiosError(error))return {message:fallback,fields:output}
  if(!error.response)return {message:'无法连接服务器，请检查网络后重试。',fields:output}
  const status=error.response.status,data=error.response.data as {error?:{details?:{fields?:Record<string,unknown>}}}|undefined
  if(status===400)for(const [backend,message] of Object.entries(fields))if(data?.error?.details?.fields?.[backend])output[backend]=message
  const message=status===400?'请检查标记字段后重试。':status===403?'当前账号无权执行此操作。':status===404?'相关资料不存在或已不可访问。':status===409?'资料已发生变化，请重新加载后再试。':status>=500?'服务暂时不可用，请稍后重试。':fallback
  return {message,fields:output}
}
function hydrateAccount(value:AuthenticatedUser){accountForm.name=value.name;accountForm.avatar=value.avatar?[value.avatar]:[];accountBaseline.value=accountDraft(value)}
function hydrateStudent(value:StudentProfile){Object.assign(studentForm,studentDraft(value));studentBaseline.value=studentDraft(value);studentFactBaseline.value=value}
function syncVerifiedStudentAccount(value:AuthenticatedUser){
  const project=(profile:StudentProfile)=>profile.account.id===value.id?{...profile,account:{...profile.account,name:value.name,avatar:value.avatar}}:profile
  if(student.value)student.value=project(student.value)
  if(studentFactBaseline.value)studentFactBaseline.value=project(studentFactBaseline.value)
}
function activeCachedActor(){return parseActor(auth.user)}
function resetForIdentity(){accountGeneration++;studentGeneration++;accountSaveGeneration++;studentSaveGeneration++;accountFlight=null;studentFlight=null;savingAccount.value=false;savingStudent.value=false;loadedActor.value=null;student.value=null;accountBaseline.value=null;studentBaseline.value=null;studentFactBaseline.value=null;Object.assign(accountForm,{name:'',avatar:[]});Object.assign(studentForm,{gender:'unspecified',birth_date:null,emergency_contact:'',training_goal:'',preferred_style:''});accountState.value='idle';studentState.value='idle';accountFeedback.value=null;studentFeedback.value=null;clear(accountErrors);clear(studentErrors)}

async function loadStudent(actor:AuthenticatedUser){
  if(actor.role!=='student'){studentState.value='idle';student.value=null;return}
  if(studentFlight)return studentFlight
  const generation=++studentGeneration;studentState.value=student.value?'ready':'loading';studentFeedback.value=null
  const task=(async()=>{try{const rows=await studentsApi.getList();if(generation!==studentGeneration||actorIdentity(loadedActor.value)!==actorIdentity(actor))return
    if(rows.length!==1){studentState.value='error';studentFeedback.value={kind:'error',message:'学员档案关系异常，请联系机构处理。'};return}
    const parsed=parseStudent(rows[0],actor);if(!parsed){studentState.value='error';studentFeedback.value={kind:'error',message:'学员档案关系异常，请联系机构处理。'};return}
    student.value=parsed;hydrateStudent(parsed);studentState.value='ready'
  }catch(error){if(generation===studentGeneration){const failure=safeFailure(error,'无法读取学员资料，请稍后重试。');studentState.value=student.value?'ready':'error';studentFeedback.value={kind:'error',message:failure.message}}}finally{if(generation===studentGeneration)studentFlight=null}})()
  studentFlight=task;return task
}
async function loadAccount(){
  const expected=activeCachedActor();if(!expected){accountState.value='error';accountFeedback.value={kind:'error',message:'当前账号状态无法使用个人资料。'};return}
  if(accountFlight)return accountFlight
  const generation=++accountGeneration,identity=actorIdentity(expected);accountState.value=loadedActor.value?'ready':'loading';accountFeedback.value=null
  const task=(async()=>{try{const raw=await authApi.getProfile();if(generation!==accountGeneration||actorIdentity(auth.user)!==identity)return
    const profile=parseActor(raw,expected);if(!profile){accountState.value='error';accountFeedback.value={kind:'error',message:'账号身份已发生变化，请重新登录。'};return}
    loadedActor.value=profile;auth.user=profile;hydrateAccount(profile);accountState.value='ready';await loadStudent(profile)
  }catch(error){if(generation===accountGeneration){const failure=safeFailure(error,'无法读取账号资料，请稍后重试。');accountState.value=loadedActor.value?'ready':'error';accountFeedback.value={kind:'error',message:failure.message}}}finally{if(generation===accountGeneration)accountFlight=null}})()
  accountFlight=task;return task
}
function accountResponseValid(value:unknown,preflight:AuthenticatedUser,payload:{name?:string;avatar?:string}){const parsed=parseActor(value,preflight);return parsed&&parsed.name===(payload.name??preflight.name)&&parsed.avatar===(payload.avatar??preflight.avatar)?parsed:null}
async function saveAccount(){
  if(savingAccount.value||accountState.value!=='ready'||mediaBusy.value||!loadedActor.value||!accountBaseline.value)return
  clear(accountErrors);accountFeedback.value=null;const name=validateName(accountForm.name)
  if(!name){accountErrors.name='姓名需为 1–100 个安全字符';return}
  const draft={name,avatar:accountForm.avatar},payload=accountChanges(draft,accountBaseline.value)
  if(!Object.keys(payload).length){accountFeedback.value={kind:'success',message:'账号资料没有需要保存的更改。'};return}
  const generation=++accountSaveGeneration;savingAccount.value=true
  try{const preflightRaw=await authApi.getProfile();if(generation!==accountSaveGeneration)return
    const preflight=parseActor(preflightRaw,loadedActor.value);if(!preflight||preflight.name!==accountBaseline.value.name||preflight.avatar!==accountBaseline.value.avatar){accountFeedback.value={kind:'error',message:'账号身份已发生变化，请重新加载后再试。'};return}
    const response=await authApi.updateProfile(payload);if(generation!==accountSaveGeneration)return
    const parsed=accountResponseValid(response,preflight,payload);if(!parsed){accountFeedback.value={kind:'error',message:'无法确认保存结果，已保留当前输入。'};return}
    loadedActor.value=parsed;auth.user=parsed;hydrateAccount(parsed);syncVerifiedStudentAccount(parsed);avatarUploader.value?.markBound(accountForm.avatar);accountFeedback.value={kind:'success',message:'账号资料已保存。'}
  }catch(error){if(generation===accountSaveGeneration){const failure=safeFailure(error,'账号资料保存失败，请稍后重试。',{name:'姓名格式不正确或已不可用',avatar:'头像引用无效，请重新选择'});Object.assign(accountErrors,failure.fields);accountFeedback.value={kind:'error',message:failure.message}}}finally{if(generation===accountSaveGeneration)savingAccount.value=false}
}
function sameDraft(left:StudentDraft,right:StudentDraft){return JSON.stringify(left)===JSON.stringify(right)}
async function saveStudent(){
  if(savingStudent.value||studentState.value!=='ready'||!student.value||!studentBaseline.value||!studentFactBaseline.value||!loadedActor.value||loadedActor.value.role!=='student')return
  clear(studentErrors);studentFeedback.value=null;const validation=validateStudentDraft(studentForm,today.value);Object.assign(studentErrors,validation);if(Object.keys(validation).length)return
  const draft={...studentForm},payload=studentChanges(draft,studentBaseline.value);if(!Object.keys(payload).length){studentFeedback.value={kind:'success',message:'学员资料没有需要保存的更改。'};return}
  const generation=++studentSaveGeneration;savingStudent.value=true
  try{const actorRaw=await authApi.getProfile();if(generation!==studentSaveGeneration)return
    const actor=parseActor(actorRaw,loadedActor.value);if(!actor){studentFeedback.value={kind:'error',message:'账号身份已发生变化，请重新加载后再试。'};return}
    const factRaw=await studentsApi.getDetail(student.value.id);if(generation!==studentSaveGeneration)return
    const fact=parseStudent(factRaw,actor);if(!fact||!immutableStudentEqual(fact,studentFactBaseline.value)||!sameDraft(studentDraft(fact),studentBaseline.value)){studentFeedback.value={kind:'error',message:'学员资料已发生变化，请重新加载后再试。'};return}
    const responseRaw=await studentsApi.update(fact.id,payload);if(generation!==studentSaveGeneration)return
    const response=parseStudent(responseRaw,actor),expected={...studentDraft(fact),...payload} as StudentDraft
    if(!response||!immutableStudentEqual(response,fact)||!sameDraft(studentDraft(response),expected)){studentFeedback.value={kind:'error',message:'无法确认保存结果，已保留当前输入。'};return}
    student.value=response;hydrateStudent(response);studentFeedback.value={kind:'success',message:'学员资料已保存。'}
  }catch(error){if(generation===studentSaveGeneration){const failure=safeFailure(error,'学员资料保存失败，请稍后重试。',{gender:'性别值无效',birth_date:'出生日期无效',emergency_contact:'紧急联系人格式不正确或过长',training_goal:'训练目标格式不正确或过长',preferred_style:'偏好风格格式不正确或过长'});Object.assign(studentErrors,failure.fields);studentFeedback.value={kind:'error',message:failure.message}}}finally{if(generation===studentSaveGeneration)savingStudent.value=false}
}
onMounted(loadAccount)
watch(()=>`${route.fullPath}|${actorIdentity(auth.user)}`,(identity,previous)=>{if(previous&&identity!==previous&&actorIdentity(auth.user)!==actorIdentity(loadedActor.value)){resetForIdentity();void loadAccount()}})
</script>

<template>
  <main class="common-page" data-page-id="G05">
    <header class="page-heading"><p class="eyebrow">个人中心</p><h1>我的资料</h1><p>账号资料与学员业务资料分区保存。</p></header>
    <section class="profile-section" :data-account-state="accountState"><h2>账号资料</h2><p v-if="accountState==='loading'" role="status">正在读取账号资料…</p><div v-if="accountState==='error'" class="section-feedback error" role="alert"><p>{{accountFeedback?.message}}</p><button type="button" data-testid="retry-account-profile" @click="loadAccount">重新加载账号资料</button></div><form v-if="accountState==='ready'" data-testid="account-profile-form" @submit.prevent="saveAccount"><fieldset :disabled="savingAccount||mediaBusy"><label>姓名<input v-model="accountForm.name" data-testid="account-name" maxlength="100"><small v-if="accountErrors.name">{{accountErrors.name}}</small></label><label>头像</label><PrivateImageUploader ref="avatarUploader" v-model="accountForm.avatar" purpose="avatar" :max-count="1" :disabled="savingAccount||mediaBusy" @busy="mediaBusy=$event"/><small v-if="accountErrors.avatar">{{accountErrors.avatar}}</small></fieldset><p v-if="accountFeedback" class="section-feedback" :class="accountFeedback.kind" :role="accountFeedback.kind==='error'?'alert':'status'">{{accountFeedback.message}}</p><button v-if="accountFeedback?.kind==='error'" type="button" data-testid="refresh-account-profile" @click="loadAccount">重新同步账号资料</button><button :disabled="savingAccount||mediaBusy">{{savingAccount?'保存中…':'保存账号资料'}}</button></form></section>
    <section v-if="isStudent" class="profile-section" :data-student-state="studentState"><h2>学员资料</h2><p v-if="studentState==='loading'" role="status">正在读取学员档案…</p><div v-if="studentState==='error'" class="section-feedback error" role="alert"><p>{{studentFeedback?.message}}</p><button type="button" data-testid="retry-student-profile" @click="loadStudent(loadedActor!)">重新加载学员资料</button></div><form v-if="studentState==='ready'&&student" data-testid="student-profile-form" @submit.prevent="saveStudent"><fieldset :disabled="savingStudent"><label>性别<select v-model="studentForm.gender" data-testid="student-gender"><option value="unspecified">未说明</option><option value="female">女</option><option value="male">男</option><option value="other">其他</option></select><small v-if="studentErrors.gender">{{studentErrors.gender}}</small></label><label>出生日期<input v-model="studentForm.birth_date" data-testid="student-birth-date" type="date" :max="today"><small v-if="studentErrors.birth_date">{{studentErrors.birth_date}}</small></label><label>紧急联系人<input v-model="studentForm.emergency_contact" data-testid="student-emergency" maxlength="200"><small v-if="studentErrors.emergency_contact">{{studentErrors.emergency_contact}}</small></label><label>训练目标<textarea v-model="studentForm.training_goal" data-testid="student-goal" maxlength="500"/><small v-if="studentErrors.training_goal">{{studentErrors.training_goal}}</small></label><label>偏好风格<input v-model="studentForm.preferred_style" data-testid="student-style" maxlength="200"><small v-if="studentErrors.preferred_style">{{studentErrors.preferred_style}}</small></label></fieldset><dl class="readonly-health"><div><dt>健康说明</dt><dd>{{student.health_notes||'暂无'}}</dd></div><div><dt>伤病史</dt><dd>{{student.injury_history||'暂无'}}</dd></div><div><dt>禁忌事项</dt><dd>{{student.contraindications||'暂无'}}</dd></div></dl><p v-if="studentFeedback" class="section-feedback" :class="studentFeedback.kind" :role="studentFeedback.kind==='error'?'alert':'status'">{{studentFeedback.message}}</p><button v-if="studentFeedback?.kind==='error'" type="button" data-testid="refresh-student-profile" @click="loadStudent(loadedActor!)">重新同步学员资料</button><button :disabled="savingStudent">{{savingStudent?'保存中…':'保存学员资料'}}</button></form></section>
    <nav v-if="isStudent" class="related-links"><router-link to="/student/assessments">身体评估</router-link><router-link to="/student/membership">会员权益</router-link></nav>
  </main>
</template>

<style scoped>
.profile-section{display:grid;gap:14px;padding:20px;margin-top:18px;border:1px solid var(--color-border-light);border-radius:var(--radius-lg);background:#fff}.profile-section h2{margin:0}.profile-section form,.profile-section fieldset{display:grid;gap:14px}.profile-section fieldset{margin:0;padding:0;border:0}.profile-section label{display:grid;gap:6px}.profile-section input,.profile-section select,.profile-section textarea{padding:10px;border:1px solid var(--color-border);border-radius:var(--radius-md)}.profile-section small,.section-feedback.error{color:var(--color-danger)}.section-feedback{margin:0;padding:11px;border-radius:var(--radius-md);background:var(--color-primary-lighter)}.section-feedback.success{color:#276847}.readonly-health{display:grid;gap:8px;padding:14px;margin:0;border-radius:var(--radius-md);background:var(--color-bg)}.readonly-health div{display:grid;grid-template-columns:90px 1fr;gap:10px}.readonly-health dt{color:var(--color-text-secondary)}.readonly-health dd{margin:0}.related-links{display:flex;gap:14px;margin-top:18px}
.profile-section{border-color:var(--color-border);box-shadow:var(--shadow-xs)}
.profile-section h2{font-weight:600;letter-spacing:-.02em}
</style>
