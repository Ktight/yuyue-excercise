<script setup lang="ts">
import axios from 'axios'
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showToast } from 'vant'

import { assessmentsApi, studentsApi, type Assessment, type AssessmentWrite, type StudentProfile } from '@/api/modules/members'
import PrivateImageUploader from '@/components/common/PrivateImageUploader.vue'
import { useUnsavedChangesGuard } from '@/composables/useUnsavedChangesGuard'
import { useAuthStore } from '@/stores/auth'

const route=useRoute(),router=useRouter(),auth=useAuthStore()
const studentId=computed(()=>String(route.params.id)),assessmentId=computed(()=>route.params.assessmentId?String(route.params.assessmentId):null)
const student=ref<StudentProfile>(),assessment=ref<Assessment>()
const studentLoading=ref(false),studentRefreshing=ref(false),studentError=ref(''),assessmentLoading=ref(false),assessmentRefreshing=ref(false),assessmentError=ref('')
const saving=ref(false),mediaBusy=ref(false),writeLocked=ref(false),writeNotice=ref('')
const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())
const emptyForm=():AssessmentWrite=>({assess_date:today,height:null,weight:null,posture_spine:'',posture_pelvis:'',posture_shoulder:'',flexibility_score:null,core_strength_score:null,photos:[],notes:''})
const form=reactive<AssessmentWrite>(emptyForm()),fieldErrors=reactive<Record<string,string>>({})
const uploader=ref<{markBound:(references:string[])=>void;managedReferences?:()=>string[]}|null>(null),baseline=ref(''),bypassDirty=ref(false),allowedPhotos=ref(new Set<string>())
let studentGeneration=0,assessmentGeneration=0
const dirty=computed(()=>baseline.value!==''&&JSON.stringify(form)!==baseline.value)
useUnsavedChangesGuard(dirty,bypassDirty,'有尚未保存的评估或图片，离开将放弃未绑定图片，确定离开吗？')
const postureOptions=['未见明显异常','轻度异常','中度异常','重度异常','建议进一步评估']
function studentFactsPermitWrite(value=student.value){return auth.user?.role==='trainer'&&value?.status==='active'&&value.account.status==='active'&&String(value.primary_trainer?.id)===String(auth.user.id)}
function assessmentFactsPermitWrite(value=assessment.value){return !assessmentId.value||(String(value?.student_id)===studentId.value&&String(value?.recorder.id)===String(auth.user?.id))}
function factsPermitWrite(){return !studentLoading.value&&!studentRefreshing.value&&!studentError.value&&studentFactsPermitWrite()&&(!assessmentId.value||(!assessmentLoading.value&&!assessmentRefreshing.value&&!assessmentError.value&&Boolean(assessment.value)&&assessmentFactsPermitWrite()))}
function syncWriteAccess(){
  const allowed=factsPermitWrite()
  writeLocked.value=!allowed
  if(allowed){writeNotice.value='';return true}
  if(auth.user?.role!=='trainer')writeNotice.value='当前账号不能修改训练师评估。'
  else if(student.value&&!studentFactsPermitWrite())writeNotice.value='学员状态或负责关系已变化，当前评估已转为只读。'
  else if(assessment.value&&!assessmentFactsPermitWrite())writeNotice.value='评估归属已变化，当前记录已转为只读。'
  return false
}
const editable=computed(()=>!writeLocked.value&&factsPermitWrite())
const loading=computed(()=>studentLoading.value||assessmentLoading.value)

function clearFields(){for(const key of Object.keys(fieldErrors))delete fieldErrors[key]}
function stableReference(value:unknown):value is string{return typeof value==='string'&&value.length<=1024&&/^media:[^\s]+$/.test(value)}
function acceptPhotos(values:string[]){if(values.length>9||values.some(value=>!stableReference(value))){showToast('体测照片必须来自当前上传器，且最多 9 张');return}for(const value of values)allowedPhotos.value.add(value);form.photos=[...values]}
function validDate(value:string){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;const date=new Date(`${value}T00:00:00Z`);return !Number.isNaN(date.getTime())&&date.toISOString().slice(0,10)===value}
function validate(){clearFields();if(!validDate(form.assess_date)||form.assess_date>today){fieldErrors.assess_date='评估日期必须是真实且不能晚于今天。';return false}if(form.height!==null&&(!Number.isFinite(form.height)||form.height<=0)){fieldErrors.height='身高必须大于 0。';return false}if(form.weight!==null&&(!Number.isFinite(form.weight)||form.weight<=0)){fieldErrors.weight='体重必须大于 0。';return false}if(form.flexibility_score!==null&&(!Number.isInteger(form.flexibility_score)||form.flexibility_score<1||form.flexibility_score>10)){fieldErrors.flexibility_score='柔韧性评分必须为 1 至 10 的整数。';return false}if(form.core_strength_score!==null&&(!Number.isInteger(form.core_strength_score)||form.core_strength_score<1||form.core_strength_score>10)){fieldErrors.core_strength_score='核心力量评分必须为 1 至 10 的整数。';return false}for(const key of ['posture_spine','posture_pelvis','posture_shoulder'] as const)if(form[key].length>100){fieldErrors[key]='姿态说明不能超过 100 个字符。';return false}const managed=uploader.value?.managedReferences?.();if(form.photos.length>9||form.photos.some(photo=>!stableReference(photo)||!allowedPhotos.value.has(photo)||(managed&&!managed.includes(photo)))){fieldErrors.photos='照片必须来自当前上传器，且最多 9 张。';return false}return true}
function assignFieldErrors(error:unknown){clearFields();const fields=axios.isAxiosError(error)?(error.response?.data as {error?:{details?:{fields?:Record<string,unknown>}}}|undefined)?.error?.details?.fields??{}:{};const labels:Record<string,string>={assess_date:'请检查评估日期。',height:'请检查身高。',weight:'请检查体重。',posture_spine:'请检查脊柱评估。',posture_pelvis:'请检查骨盆评估。',posture_shoulder:'请检查肩颈评估。',flexibility_score:'请检查柔韧性评分。',core_strength_score:'请检查核心力量评分。',photos:'请检查体测照片。',notes:'请检查备注。'};for(const [key,label] of Object.entries(labels))if(key in fields)fieldErrors[key]=label}
function hydrate(value:Assessment){assessment.value=value;const {id,company_id,student_id,recorder,created_at,updated_at,...body}=value;Object.assign(form,body);allowedPhotos.value=new Set(body.photos);baseline.value=JSON.stringify(form)}

async function loadStudent(background=false){const id=studentId.value,generation=++studentGeneration;if(background)studentRefreshing.value=true;else studentLoading.value=true;studentError.value='';writeLocked.value=true;try{const value=await studentsApi.getDetail(id);if(generation!==studentGeneration||id!==studentId.value)return false;student.value=value;return true}catch{if(generation===studentGeneration){studentError.value='学员资料读取失败或已不可访问。';writeLocked.value=true}return false}finally{if(generation===studentGeneration){studentLoading.value=false;studentRefreshing.value=false;syncWriteAccess()}}}
async function loadAssessment(background=false,preserveDraft=false){const sid=studentId.value,aid=assessmentId.value;if(!aid){assessment.value=undefined;syncWriteAccess();return true}const generation=++assessmentGeneration;if(background)assessmentRefreshing.value=true;else assessmentLoading.value=true;assessmentError.value='';writeLocked.value=true;try{const value=await assessmentsApi.getDetail(sid,aid);if(generation!==assessmentGeneration||sid!==studentId.value||aid!==assessmentId.value)return false;if(preserveDraft){assessment.value=value;for(const photo of value.photos)allowedPhotos.value.add(photo)}else hydrate(value);return true}catch{if(generation===assessmentGeneration){assessmentError.value='身体评估读取失败或已不可访问。';writeLocked.value=true}return false}finally{if(generation===assessmentGeneration){assessmentLoading.value=false;assessmentRefreshing.value=false;syncWriteAccess()}}}
function loadRoute(){studentGeneration++;assessmentGeneration++;student.value=undefined;assessment.value=undefined;Object.assign(form,emptyForm());allowedPhotos.value=new Set();baseline.value='';writeLocked.value=true;writeNotice.value=auth.user?.role==='trainer'?'':'当前账号不能修改训练师评估。';clearFields();void loadStudent();if(assessmentId.value)void loadAssessment();else baseline.value=JSON.stringify(form)}
async function reconcile(){const [studentOk,assessmentOk]=await Promise.all([loadStudent(true),assessmentId.value?loadAssessment(true,true):Promise.resolve(true)]);if(!studentOk||!assessmentOk){writeLocked.value=true;return false}return syncWriteAccess()}

async function save(){
  if(!editable.value||saving.value||mediaBusy.value||!validate())return
  saving.value=true;writeNotice.value='';const sid=studentId.value,aid=assessmentId.value
  try{
    const currentStudent=await studentsApi.getDetail(sid)
    if(sid!==studentId.value||aid!==assessmentId.value)return
    student.value=currentStudent
    if(auth.user?.role!=='trainer'||currentStudent.status!=='active'||currentStudent.account.status!=='active'||String(currentStudent.primary_trainer?.id)!==String(auth.user.id)){writeLocked.value=true;writeNotice.value='学员状态或负责关系已变化，当前评估已转为只读。';return}
    if(aid){const currentAssessment=await assessmentsApi.getDetail(sid,aid);if(sid!==studentId.value||aid!==assessmentId.value)return;assessment.value=currentAssessment;for(const photo of currentAssessment.photos)allowedPhotos.value.add(photo);if(String(currentAssessment.student_id)!==sid||String(currentAssessment.recorder.id)!==String(auth.user.id)){writeLocked.value=true;writeNotice.value='评估归属已变化，当前记录已转为只读。';return}}
    if(!validate())return
    const payload:AssessmentWrite={assess_date:form.assess_date,height:form.height,weight:form.weight,posture_spine:form.posture_spine,posture_pelvis:form.posture_pelvis,posture_shoulder:form.posture_shoulder,flexibility_score:form.flexibility_score,core_strength_score:form.core_strength_score,photos:[...form.photos],notes:form.notes}
    const response=aid?await assessmentsApi.update(sid,aid,payload):await assessmentsApi.create(sid,payload)
    hydrate(response);uploader.value?.markBound(response.photos);bypassDirty.value=true;showToast('身体评估已保存');await router.push(`/trainer/students/${sid}`)
  }catch(error){assignFieldErrors(error);const code=axios.isAxiosError(error)&&typeof error.response?.data?.error?.code==='string'?error.response.data.error.code:'';writeNotice.value=code==='assessment_date_conflict'?'同一天已有身体评估，请修改日期。':Object.values(fieldErrors)[0]??(axios.isAxiosError(error)&&!error.response?'无法连接服务器，草稿与未绑定图片已保留。':'身体评估未保存，请检查标记字段或刷新后重试。');if(axios.isAxiosError(error)&&[403,404,409].includes(error.response?.status??0))await reconcile()}
  finally{saving.value=false}
}

watch(()=>[studentId.value,assessmentId.value] as const,loadRoute,{immediate:true})
</script>

<template>
  <section class="mobile-page"><router-link :to="`/trainer/students/${studentId}`">← 返回学员详情</router-link><p v-if="loading">正在读取评估事实…</p><p v-if="studentRefreshing">正在刷新学员资料…</p><p v-if="assessmentRefreshing">正在刷新评估资料…</p><p v-if="studentError" class="error">{{studentError}} <button type="button" data-testid="student-facts-retry" @click="loadStudent(true)">重试学员资料</button></p><p v-if="assessmentError" class="error">{{assessmentError}} <button type="button" data-testid="assessment-facts-retry" @click="loadAssessment(true,true)">重试评估资料</button></p><p v-if="writeNotice" class="notice" role="status">{{writeNotice}}</p><template v-if="student"><header class="page-head"><div><h1>{{assessmentId?'身体评估详情':'新增身体评估'}}</h1><p>{{student.account.name}}</p></div></header><p v-if="assessment">录入人：{{assessment.recorder.name}}</p><p v-if="!editable" class="hint">当前状态只可查看。</p><form class="edit-form" data-testid="trainer-assessment-form" @submit.prevent="save"><fieldset :disabled="!editable||saving"><label>评估日期<input v-model="form.assess_date" type="date" :max="today" required></label><small v-if="fieldErrors.assess_date">{{fieldErrors.assess_date}}</small><label>身高<input v-model.number="form.height" type="number" min="0.01" step="0.1"></label><small v-if="fieldErrors.height">{{fieldErrors.height}}</small><label>体重<input v-model.number="form.weight" type="number" min="0.01" step="0.1"></label><small v-if="fieldErrors.weight">{{fieldErrors.weight}}</small><label>脊柱评估<select v-model="form.posture_spine"><option value="">请选择</option><option v-if="form.posture_spine&&!postureOptions.includes(form.posture_spine)" :value="form.posture_spine">{{form.posture_spine}}</option><option v-for="option in postureOptions" :key="option" :value="option">{{option}}</option></select></label><label>骨盆评估<select v-model="form.posture_pelvis"><option value="">请选择</option><option v-if="form.posture_pelvis&&!postureOptions.includes(form.posture_pelvis)" :value="form.posture_pelvis">{{form.posture_pelvis}}</option><option v-for="option in postureOptions" :key="option" :value="option">{{option}}</option></select></label><label>肩颈评估<select v-model="form.posture_shoulder"><option value="">请选择</option><option v-if="form.posture_shoulder&&!postureOptions.includes(form.posture_shoulder)" :value="form.posture_shoulder">{{form.posture_shoulder}}</option><option v-for="option in postureOptions" :key="option" :value="option">{{option}}</option></select></label><label>柔韧性评分：{{form.flexibility_score??'未评分'}}<input v-model.number="form.flexibility_score" type="range" min="1" max="10"></label><label>核心力量评分：{{form.core_strength_score??'未评分'}}<input v-model.number="form.core_strength_score" type="range" min="1" max="10"></label><textarea v-model="form.notes" placeholder="备注"/><label>体测照片（最多 9 张）</label><PrivateImageUploader ref="uploader" :model-value="form.photos" purpose="body_assessment" :max-count="9" :disabled="!editable||saving" @update:model-value="acceptPhotos" @busy="mediaBusy=$event"/><small v-if="fieldErrors.photos">{{fieldErrors.photos}}</small><p class="hint">每张图片独立上传；只保存当前上传器已成功的私有媒体引用。</p><button v-if="editable" type="submit" :disabled="saving||mediaBusy">{{mediaBusy?'照片上传中…':saving?'保存中…':'保存评估'}}</button></fieldset></form><p>体测记录不可删除。</p></template>
  </section>
</template>

<style scoped>
.mobile-page{width:min(100%,860px);margin:auto;padding:28px 24px calc(96px + env(safe-area-inset-bottom));overflow-x:hidden;color:#111;font-family:Inter,"Microsoft YaHei",sans-serif}.mobile-page>a{display:inline-flex;min-height:44px;align-items:center;color:#111;font-weight:600}.page-head{padding:16px 0 20px;border-bottom:1px solid #e5e7eb}.page-head h1{margin:0;font-size:36px;font-weight:600;letter-spacing:-.04em}.page-head p,.hint{color:#6b7280}.edit-form{margin-top:20px;padding:20px;border:1px solid #e5e7eb;border-radius:12px;background:#fff}.edit-form fieldset{display:grid;grid-template-columns:1fr 1fr;gap:14px;border:0;padding:0;margin:0}.edit-form label{display:grid;gap:7px;color:#374151;font-size:13px;font-weight:500}.edit-form input,.edit-form select,.edit-form textarea{width:100%;min-height:40px;border:1px solid #d1d5db;border-radius:8px;padding:0 12px;background:#fff;color:#111}.edit-form textarea{grid-column:1/-1;min-height:96px;padding:10px 12px}.edit-form button[type="submit"]{grid-column:1/-1;min-height:40px;border:1px solid #111;border-radius:8px;background:#111;color:#fff;font-weight:600}.notice,.error{padding:10px 12px;border:1px solid #e5e7eb;border-radius:8px;background:#f8f9fa}.error{border-color:#fecaca;color:#991b1b;background:#fef2f2}@media(max-width:600px){.mobile-page{padding:18px 14px calc(96px + env(safe-area-inset-bottom))}.page-head h1{font-size:30px}.edit-form{padding:16px}.edit-form fieldset{grid-template-columns:1fr}.edit-form textarea,.edit-form button[type="submit"]{grid-column:auto}.edit-form input,.edit-form select,.edit-form button{min-height:44px}}
</style>
