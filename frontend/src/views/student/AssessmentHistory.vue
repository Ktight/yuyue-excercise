<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { assessmentsApi, studentsApi, type Assessment, type StudentProfile } from '@/api/modules/members'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import { useAuthStore } from '@/stores/auth'
import { assessmentFact, isStudent, ownProfile, safeReadError } from './studentGrowthFlow'
const auth=useAuthStore(),student=ref<StudentProfile|null>(null),assessments=ref<Assessment[]>([]),loading=ref(false),refreshing=ref(false),error=ref(''),warning=ref(''),beforeId=ref(''),afterId=ref('')
let generation=0,pending:Promise<void>|null=null
const allowed=computed(()=>isStudent(auth.user)),ordered=computed(()=>[...assessments.value].sort((a,b)=>b.assess_date.localeCompare(a.assess_date)||Number(b.id)-Number(a.id)))
const before=computed(()=>ordered.value.find(item=>item.id===beforeId.value)??null),after=computed(()=>ordered.value.find(item=>item.id===afterId.value)??null)
function difference(field:'height'|'weight'|'flexibility_score'|'core_strength_score'){
  const a=before.value?.[field],b=after.value?.[field];if(typeof a!=='number'||typeof b!=='number')return'未记录'
  const value=Math.round((b-a)*10)/10;return`${value>0?'+':''}${value}`
}
async function load(){
  if(!allowed.value)return
  if(pending)return pending
  const request=++generation,had=assessments.value.length>0;loading.value=!had;refreshing.value=had;error.value='';warning.value=''
  pending=(async()=>{try{
    const profiles=await studentsApi.getList();if(request!==generation||!allowed.value)return
    if(profiles.length!==1){error.value='无法确认本人档案，请稍后重试。';return}
    const profile=ownProfile(profiles[0],auth.user!);if(!profile){error.value='无法确认本人档案，请稍后重试。';return}
    const raw=await assessmentsApi.getList(profile.id);if(request!==generation||!allowed.value)return
    const seen=new Set<string>(),valid:Assessment[]=[];let invalid=0
    for(const candidate of raw){const item=assessmentFact(candidate,profile);if(!item||seen.has(item.id)){invalid++;continue}seen.add(item.id);valid.push(item)}
    valid.sort((a,b)=>b.assess_date.localeCompare(a.assess_date)||Number(b.id)-Number(a.id))
    if(raw.length&&valid.length===0){error.value='评估数据无法确认，请重试。';return}
    student.value=profile;assessments.value=valid
    afterId.value=valid.some(item=>item.id===afterId.value)?afterId.value:(valid[0]?.id??'');beforeId.value=valid.some(item=>item.id===beforeId.value)&&beforeId.value!==afterId.value?beforeId.value:(valid[1]?.id??'')
    warning.value=invalid?'部分评估记录无法确认，已安全隐藏。':''
  }catch(caught){if(request===generation)error.value=safeReadError(caught,'身体评估')}
  finally{if(request===generation){loading.value=false;refreshing.value=false}pending=null}})();return pending
}
onMounted(load)
</script>
<template><section class="student-assessments" data-page-id="S09"><header><span>身体评估</span><h1>我的身体评估</h1><p>身体评估由授权人员记录；学员端始终只读，不生成医疗诊断。</p></header><p v-if="!allowed" class="notice error">仅学员账号可查看身体评估。</p><template v-else><p v-if="loading" class="notice">正在读取本人身体评估…</p><p v-if="refreshing" class="notice">正在刷新，当前合法记录暂时保留。</p><p v-if="error" class="notice error" role="alert">{{error}} <button type="button" :disabled="loading||refreshing" @click="load">重试</button></p><p v-if="warning" class="notice" role="status">{{warning}} <button v-if="!ordered.length" type="button" :disabled="loading||refreshing" @click="load">重试</button></p><p v-if="!loading&&!error&&!warning&&!ordered.length" class="notice">暂时没有身体评估记录。</p><section v-if="ordered.length>=2" class="comparison"><h2>两次评估数值比较</h2><div><label>较早记录<select v-model="beforeId"><option v-for="item in ordered" :key="item.id" :value="item.id" :disabled="item.id===afterId">{{item.assess_date}}</option></select></label><label>较新记录<select v-model="afterId"><option v-for="item in ordered" :key="item.id" :value="item.id" :disabled="item.id===beforeId">{{item.assess_date}}</option></select></label></div><p>身高差异 {{difference('height')}} · 体重差异 {{difference('weight')}} · 柔韧差异 {{difference('flexibility_score')}} · 核心差异 {{difference('core_strength_score')}}</p><small>仅展示同口径数值差异，不代表改善、恶化或医疗结论。</small></section><div v-if="ordered.length" class="cards"><article v-for="item in ordered" :key="item.id"><div class="card-head"><div><time>{{item.assess_date}}</time><h2>评估记录</h2></div><span>录入：{{item.recorder.name}}</span></div><div class="scores"><p>身高<strong>{{item.height??'未记录'}}<small v-if="item.height"> cm</small></strong></p><p>体重<strong>{{item.weight??'未记录'}}<small v-if="item.weight"> kg</small></strong></p><p>柔韧<strong>{{item.flexibility_score??'未记录'}}</strong></p><p>核心<strong>{{item.core_strength_score??'未记录'}}</strong></p></div><div class="postures"><p><strong>脊柱：</strong>{{item.posture_spine||'未记录'}}</p><p><strong>骨盆：</strong>{{item.posture_pelvis||'未记录'}}</p><p><strong>肩部：</strong>{{item.posture_shoulder||'未记录'}}</p></div><div v-if="item.photos.length" class="photos"><PrivateMediaImage v-for="photo in item.photos" :key="photo" :reference="photo" expected-purpose="body_assessment" :alt="`${item.assess_date}体测照片`"/></div><p class="notes">{{item.notes||'无备注'}}</p></article></div></template></section></template>
<style scoped>
.student-assessments{width:min(100%,900px);margin:auto;padding:28px 20px calc(100px + env(safe-area-inset-bottom));overflow-x:hidden;color:#17191d;font-family:Inter,"SF Pro Display","PingFang SC","Microsoft YaHei",sans-serif}
header{padding:0 0 20px;border:0;border-bottom:1px solid #e7e9ed;background:transparent}
header span,time{color:#3778e5;font-size:12px;font-weight:800;letter-spacing:.08em}
h1{margin:7px 0 6px;color:#17191d;font-size:clamp(28px,5vw,38px);line-height:1.14;letter-spacing:-.035em}
header p,.notes{margin:0;color:#747b87;font-size:14px;line-height:1.65}
.notice{margin-top:16px;padding:14px 16px;border:1px solid #dfe5ee;border-radius:10px;background:#f7f9fc;color:#626b78;line-height:1.55}
.notice.error{border-color:#f1d0d0;color:#9d3939;background:#fff7f7}
.notice button,.comparison button{min-height:42px;border:1px solid #15171a;border-radius:8px;padding:0 13px;background:#15171a;color:#fff;font-weight:700}
.comparison{margin-top:16px;padding:18px;border:1px solid #e7e9ed;border-radius:12px;background:#fff}
.comparison>div{display:flex;gap:10px;flex-wrap:wrap;align-items:end}.comparison label{display:grid;gap:7px;color:#555e6f;font-size:13px;font-weight:600}.comparison select{min-height:44px;border:1px solid #d8dce3;border-radius:8px;padding:0 12px;background:#fff}
.cards{display:grid;gap:12px;margin-top:14px}.cards article{padding:18px;border:1px solid #e7e9ed;border-radius:12px;background:#fff;box-shadow:0 1px 2px rgba(16,24,40,.025)}
.card-head{display:flex;justify-content:space-between;gap:12px}.card-head h2{margin:3px 0 0;font-size:18px}.card-head>span{color:#7f8792;font-size:12px}
.scores{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:16px 0}.scores p{display:grid;gap:3px;margin:0;padding:12px;border:1px solid #eceef1;border-radius:8px;color:#747b87;background:#fafafa;font-size:11px}.scores strong{color:#3778e5;font-size:19px}.scores small{font-size:11px;font-weight:400}
.postures{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.photos{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-bottom:12px}.photos :deep(.private-image){aspect-ratio:1;overflow:hidden;border:1px solid #e1e6ee;border-radius:8px;object-fit:cover}
@media(max-width:520px){.student-assessments{padding:18px 14px calc(96px + env(safe-area-inset-bottom))}header{padding-bottom:16px}h1{font-size:28px}.comparison>div{display:grid;grid-template-columns:1fr}.comparison label,.comparison select,.comparison button{width:100%}.scores,.postures{grid-template-columns:repeat(2,1fr)}.cards article{padding:15px}.card-head{display:grid}}
</style>
