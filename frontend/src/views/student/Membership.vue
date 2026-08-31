<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { membershipChangesApi, studentsApi, type MembershipChange, type StudentProfile } from '@/api/modules/members'
import MembershipChangeTimeline from '@/components/domain/MembershipChangeTimeline.vue'
import { useAuthStore } from '@/stores/auth'
import { actorIdentity, parseActor, parseMembershipChanges, parseStudent } from '@/utils/profileMembershipRuntime'

type State='idle'|'loading'|'ready'|'error'
const auth=useAuthStore(),student=ref<StudentProfile|null>(null),changes=ref<MembershipChange[]>([])
const profileState=ref<State>('idle'),auditState=ref<State>('idle'),profileError=ref(''),auditError=ref(''),auditWarning=ref('')
const profileRefreshing=ref(false),auditRefreshing=ref(false)
let profileGeneration=0,auditGeneration=0,profileFlight:Promise<void>|null=null,auditFlight:Promise<void>|null=null,loadedIdentity='',auditMembershipKey='',auditFlightIdentity=''
const kindLabel:Record<string,string>={count:'次卡',month:'月卡',quarter:'季卡',year:'年卡',stored_value:'储值卡'}
const validityLabel:Record<string,string>={not_started:'未生效',active:'有效',expiring:'即将到期',expired:'已到期'}
const balanceText=computed(()=>{const value=student.value?.membership;if(!value)return '—';if(value.kind==='count')return `${value.balance} 次`;if(value.kind==='stored_value')return new Intl.NumberFormat('zh-CN',{style:'currency',currency:'CNY'}).format(value.balance/100);return '按有效期使用'})
function currentActor(){const actor=parseActor(auth.user);return actor?.role==='student'?actor:null}
function membershipKey(value:StudentProfile['membership']){return `${value.kind}|${value.starts_on}|${value.expires_on}|${value.balance}|${value.validity_status}`}
function reset(){profileGeneration++;auditGeneration++;profileFlight=null;auditFlight=null;auditFlightIdentity='';profileRefreshing.value=false;auditRefreshing.value=false;student.value=null;changes.value=[];auditMembershipKey='';profileState.value='idle';auditState.value='idle';profileError.value='';auditError.value='';auditWarning.value=''}
async function loadAudit(profile:StudentProfile){
  const actor=currentActor();if(!actor||profile.account.id!==actor.id)return
  const requestIdentity=`${profile.id}|${membershipKey(profile.membership)}`
  if(auditFlight&&auditFlightIdentity===requestIdentity)return auditFlight
  const generation=++auditGeneration;auditFlightIdentity=requestIdentity;auditRefreshing.value=changes.value.length>0;auditState.value=changes.value.length?'ready':'loading';auditError.value='';auditWarning.value=''
  const isCurrent=()=>generation===auditGeneration&&auditFlightIdentity===requestIdentity&&actorIdentity(auth.user)===loadedIdentity&&Boolean(student.value)&&`${student.value!.id}|${membershipKey(student.value!.membership)}`===requestIdentity
  const task=(async()=>{try{const raw=await membershipChangesApi.getList(profile.id);if(!isCurrent())return
    const parsed=parseMembershipChanges(raw,profile.membership)
    if(parsed.rawEmpty){changes.value=[];auditMembershipKey=membershipKey(profile.membership);auditState.value='ready';return}
    if(!parsed.items.length){auditState.value=changes.value.length?'ready':'error';auditError.value='变更记录数据暂时无法确认，请重试。';return}
    if(!parsed.converged){auditState.value='error';auditError.value='当前权益与最新审计无法相互确认，请稍后重试。';return}
    changes.value=parsed.items;auditMembershipKey=membershipKey(profile.membership);auditWarning.value=parsed.invalidCount?'部分异常记录已安全隐藏。':'';auditState.value='ready'
  }catch{if(isCurrent()){auditState.value=changes.value.length?'ready':'error';auditError.value='变更记录暂时无法读取，请稍后重试。'}}finally{if(generation===auditGeneration&&auditFlightIdentity===requestIdentity){auditRefreshing.value=false;auditFlight=null;auditFlightIdentity=''}}})()
  auditFlight=task;return task
}
async function loadProfile(){
  const actor=currentActor();if(!actor){reset();profileState.value='error';profileError.value='仅学员本人可查看会员权益。';return}
  if(profileFlight)return profileFlight
  const identity=actorIdentity(actor),generation=++profileGeneration;loadedIdentity=identity;profileRefreshing.value=Boolean(student.value);profileState.value=student.value?'ready':'loading';profileError.value=''
  const task=(async()=>{try{const rows=await studentsApi.getList();if(generation!==profileGeneration||actorIdentity(auth.user)!==identity)return
    if(rows.length!==1){profileState.value='error';profileError.value='无法确认本人学员档案，请联系机构处理。';return}
    const parsed=parseStudent(rows[0],actor);if(!parsed){profileState.value='error';profileError.value='无法确认本人学员档案，请联系机构处理。';return}
    if(auditMembershipKey&&auditMembershipKey!==membershipKey(parsed.membership)){changes.value=[];auditMembershipKey=''}
    student.value=parsed;profileState.value='ready';void loadAudit(parsed)
  }catch{if(generation===profileGeneration){profileState.value=student.value?'ready':'error';profileError.value='本人权益暂时无法读取，请稍后重试。'}}finally{if(generation===profileGeneration){profileRefreshing.value=false;profileFlight=null}}})()
  profileFlight=task;return task
}
onMounted(loadProfile)
watch(()=>actorIdentity(auth.user),(identity)=>{if(loadedIdentity&&identity!==loadedIdentity){reset();void loadProfile()}})
</script>

<template>
  <section class="membership-page" data-page-id="S13">
    <header><span>会员权益</span><h1>我的会员权益</h1><p>当前权益与审计记录只读；不提供购买、续费、转赠或退款。</p></header>
    <section class="profile-facts" :data-state="profileState"><p v-if="profileState==='loading'||profileRefreshing" class="notice" role="status">{{profileRefreshing?'正在刷新当前权益…':'正在读取当前权益…'}}</p><div v-if="profileError" class="notice error" role="alert"><p>{{profileError}}</p><button v-if="currentActor()" data-testid="retry-membership-profile" type="button" @click="loadProfile">重新读取权益</button></div><section v-if="student" class="membership-card"><div class="card-top"><div><small>{{kindLabel[student.membership.kind]}}</small><strong>{{balanceText}}</strong></div><span :class="student.membership.validity_status">{{validityLabel[student.membership.validity_status]}}</span></div><dl><div><dt>开始日期</dt><dd>{{student.membership.starts_on}}</dd></div><div><dt>到期日期</dt><dd>{{student.membership.expires_on}}</dd></div></dl><p>当前权益数据不包含预约预占信息，本页不会推算或展示预占余额。</p><button data-testid="refresh-membership-profile" type="button" :disabled="profileRefreshing" @click="loadProfile">刷新当前权益</button></section></section>
    <section v-if="student" class="audit-card" :data-state="auditState"><h2>权益变更记录</h2><p>以下记录只增不改，包含原因、操作人、时间和前后快照。</p><button v-if="auditState==='ready'" data-testid="refresh-membership-audit" type="button" :disabled="auditRefreshing" @click="loadAudit(student)">刷新变更记录</button><p v-if="auditState==='loading'||auditRefreshing" class="notice" role="status">{{auditRefreshing?'正在刷新变更记录…':'正在读取变更记录…'}}</p><div v-if="auditError" class="notice error" role="alert"><p>{{auditError}}</p><button data-testid="retry-membership-audit" type="button" @click="loadAudit(student)">重试变更记录</button></div><p v-if="auditWarning" class="notice warning">{{auditWarning}}</p><MembershipChangeTimeline v-if="changes.length||auditState==='ready'&&!auditError" :items="changes" /></section>
  </section>
</template>

<style scoped>
.membership-page{width:min(100%,900px);margin:auto;padding:28px 20px calc(100px + env(safe-area-inset-bottom));overflow-x:hidden;color:#17191d;font-family:Inter,"SF Pro Display","PingFang SC","Microsoft YaHei",sans-serif}
header{padding:0 0 20px;border:0;border-bottom:1px solid #e7e9ed;background:transparent}header>span{color:#3778e5;font-size:12px;font-weight:800;letter-spacing:.1em;text-transform:uppercase}
h1{margin:7px 0 6px;color:#17191d;font-size:clamp(28px,5vw,38px);line-height:1.14;letter-spacing:-.035em}
header p,.membership-card p,.audit-card>p{margin:0;color:#747b87;font-size:14px;line-height:1.65}
.notice{margin-top:16px;padding:14px 16px;border:1px solid #dfe5ee;border-radius:10px;background:#f7f9fc;color:#626b78;line-height:1.55}.notice.error{border-color:#f1d0d0;color:#9d3939;background:#fff7f7}.notice.warning{border-color:#eedda9;color:#74521b;background:#fffaf0}.notice p{margin:0 0 8px}.notice button{min-height:42px;border:1px solid #15171a;border-radius:8px;padding:0 13px;background:#15171a;color:#fff;font-weight:700}
.membership-card,.audit-card{margin-top:14px;padding:20px;border:1px solid #e7e9ed;border-radius:12px;background:#fff;box-shadow:0 1px 2px rgba(16,24,40,.025)}
.card-top{display:flex;align-items:start;justify-content:space-between;gap:16px}.card-top>div{display:grid;gap:5px}.card-top small{color:#7f8792}.card-top strong{font-size:30px;line-height:1.15}.card-top>span{padding:6px 11px;border:1px solid currentColor;border-radius:999px;font-size:12px;font-weight:700}
.active{color:#2f8054;background:#eef8f2}.expiring{color:#8a5d17;background:#fffaf0}.expired{color:#9d3939;background:#fff7f7}.not_started{color:#315fa8;background:#f1f5fc}
dl{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin:18px 0}dl div{padding:13px;border:1px solid #eceef1;border-radius:8px;background:#fafafa}dt{color:#747b87;font-size:11px}dd{margin:5px 0 0;font-weight:700;overflow-wrap:anywhere}.audit-card h2{margin:0 0 4px;font-size:18px}
@media(max-width:520px){.membership-page{padding:18px 14px calc(96px + env(safe-area-inset-bottom))}header{padding-bottom:16px}h1{font-size:28px}.membership-card,.audit-card{padding:16px}.card-top{display:grid}.card-top>span{justify-self:start}dl{grid-template-columns:1fr}}
</style>
