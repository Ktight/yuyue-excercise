<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { parseRegistrationFailure, registrationApi, registrationTrackingKey, type RegistrationResult } from '@/api/modules/registration'

const route=useRoute()
const applicationId=String(route.params.applicationId??'')
const storageKey=registrationTrackingKey(applicationId)
const trackingToken=ref(applicationId?sessionStorage.getItem(storageKey)??'':'')
const checking=ref(false), message=ref(''), result=ref<RegistrationResult|null>(null)
const state=ref<'loading'|'pending'|'approved'|'rejected'|'retryable'|'unrecoverable'>('loading')
const statusLabel=computed(()=>result.value?.status==='approved'?'已通过':result.value?.status==='rejected'?'已拒绝':'待审核')
const canEnterLogin=computed(()=>result.value?.status==='approved'&&result.value.can_login===true)
const unrecoverableMessage='无法恢复这次申请的查询凭证，请联系提供注册链接的机构。'

function clearTracking(){sessionStorage.removeItem(storageKey);trackingToken.value=''}
async function check(){
  if(checking.value)return
  if(!/^\d+$/.test(applicationId)||!trackingToken.value){state.value='unrecoverable';message.value=unrecoverableMessage;return}
  checking.value=true;state.value='loading';message.value='';result.value=null
  try{
    const response=await registrationApi.getResult(applicationId,trackingToken.value)
    result.value=response;state.value=response.status
    if(response.status==='approved'||response.status==='rejected')clearTracking()
  }catch(caught){
    const failure=parseRegistrationFailure(caught)
    if(failure.status===404){clearTracking();state.value='unrecoverable';message.value=unrecoverableMessage}
    else if(failure.status==='network'){state.value='retryable';message.value='无法连接服务器，请检查网络后重试。'}
    else if(typeof failure.status==='number'&&failure.status>=500){state.value='retryable';message.value='服务暂时不可用，请稍后重试。'}
    else{state.value='retryable';message.value='暂时无法查询审核状态，请稍后重试。'}
  }finally{checking.value=false}
}
onMounted(()=>void check())
</script>

<template>
  <main class="result-page"><section class="result-card" aria-labelledby="result-title">
    <header><router-link to="/login">← 返回登录</router-link><p class="eyebrow">注册申请</p><h1 id="result-title">审核状态</h1><p>申请编号由当前结果页固定，查询凭证仅保存在本次浏览器会话中。</p></header>
    <section v-if="state==='loading'" data-result-state="loading" class="query-state" aria-live="polite">正在查询审核状态…</section>
    <section v-else-if="state==='unrecoverable'" data-result-state="unrecoverable" class="query-state" role="alert"><strong>无法查询申请</strong><p>{{ message }}</p></section>
    <section v-else-if="state==='retryable'" data-result-state="retryable" class="query-state" role="alert"><p>{{ message }}</p><button data-testid="retry-result" type="button" :disabled="checking" @click="check">{{ checking?'查询中…':'重新查询' }}</button></section>
    <section v-if="result" :data-result-state="state" class="result-panel" :class="result.status" aria-live="polite"><div><span>审核状态</span><strong>{{ statusLabel }}</strong></div><dl><div><dt>申请编号</dt><dd>{{ applicationId }}</dd></div><div><dt>所属公司</dt><dd>{{ result.company_name }}</dd></div><div><dt>所属门店</dt><dd>{{ result.home_store_name }}</dd></div><div><dt>审核时间</dt><dd>{{ result.reviewed_at ? new Date(result.reviewed_at).toLocaleString('zh-CN') : '尚未审核' }}</dd></div><div v-if="result.status==='rejected'"><dt>拒绝原因</dt><dd>{{ result.rejection_reason }}</dd></div></dl><router-link v-if="canEnterLogin" to="/login" class="login-link">账号已启用，前往登录</router-link><p v-else-if="result.status==='pending'">机构尚未完成审核，请稍后回到本页查询。</p><p v-else-if="result.status==='approved'">审核已通过，但账号暂不可登录，请联系机构。</p></section>
    <section class="status-guide" aria-label="审核流程说明"><h2>审核流程</h2><ol><li><strong>待审核</strong><span>机构核对身份、归属与会员初始信息</span></li><li><strong>已通过或已拒绝</strong><span>终态会结束本次浏览器会话中的查询凭证</span></li><li><strong>账号启用</strong><span>仅审核通过且服务端确认可登录后进入登录页</span></li></ol></section>
    <p class="support-note">查询凭证不会出现在网址中；如果凭证遗失，请联系提供注册链接的机构。</p>
  </section></main>
</template>

<style scoped>
.result-page{min-height:100vh;display:grid;place-items:center;padding:24px;background:linear-gradient(145deg,#fff,var(--color-primary-lighter))}.result-card{width:min(100%,620px);display:grid;gap:24px;padding:clamp(24px,5vw,40px);border:1px solid var(--color-border-light);border-radius:var(--radius-xl);background:#fff;box-shadow:var(--shadow-lg)}header{display:grid;gap:8px}header>a{width:max-content;margin-bottom:10px;color:var(--color-text-secondary)}h1,h2,p{margin:0}header>p:last-child,.support-note{color:var(--color-text-secondary)}.query-state{display:grid;gap:12px;padding:18px;border:1px solid var(--color-border);border-radius:var(--radius-lg);background:#f7f9fc}.query-state button{width:max-content;padding:10px 16px;border:0;border-radius:99px;color:#fff;background:var(--color-primary);font-weight:700}.result-panel{display:grid;gap:14px;padding:20px;border:1px solid var(--color-border);border-radius:var(--radius-lg);background:#f7f9fc}.result-panel>div:first-child{display:flex;align-items:center;justify-content:space-between}.result-panel>div:first-child span{color:var(--color-text-secondary)}.result-panel.pending strong{color:#855b16}.result-panel.approved strong{color:#276847}.result-panel.rejected strong{color:#a33030}.result-panel dl{display:grid;gap:9px;margin:0}.result-panel dl>div{display:flex;justify-content:space-between;gap:14px}.result-panel dt{color:var(--color-text-secondary)}.result-panel dd{margin:0;text-align:right}.login-link{padding:11px;border-radius:99px;color:#fff;background:var(--color-primary);text-align:center}.status-guide{display:grid;gap:14px;padding:20px;border-radius:var(--radius-lg);background:var(--color-bg)}.status-guide h2{font-size:17px}.status-guide ol{display:grid;gap:16px;margin:0;padding:0;list-style:none;counter-reset:steps}.status-guide li{display:grid;grid-template-columns:28px 1fr;column-gap:10px;counter-increment:steps}.status-guide li:before{content:counter(steps);grid-row:1/3;display:grid;place-items:center;width:28px;height:28px;border-radius:9px;color:var(--color-primary);background:#fff;font-weight:800}.status-guide span{color:var(--color-text-secondary);font-size:13px}@media(max-width:560px){.result-page{padding:0}.result-card{min-height:100vh;border:0;border-radius:0}}
.result-page{background:var(--color-bg)}
.result-card{border-color:var(--color-border);box-shadow:var(--shadow-sm)}
.query-state button,.login-link{border-radius:var(--radius-md)}
</style>
