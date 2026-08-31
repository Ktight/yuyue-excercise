<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { parseRegistrationFailure, registrationApi, registrationErrorMessage, registrationTrackingKey, type RegistrationEntry } from '@/api/modules/registration'

const route=useRoute(), router=useRouter()
const form=reactive({registration_code:String(route.params.registrationSlug??''),home_store_id:'',mobile:'',name:'',password:'',confirm:'',agreement:false})
const errors=reactive<Record<string,string>>({}), submitting=ref(false), resolving=ref(false), submitError=ref('')
const entry=ref<RegistrationEntry|null>(null)
const entryState=ref<'loading'|'ready'|'empty'|'unavailable'>('loading')
const entryMessage=ref('')
const formRoot=ref<HTMLFormElement|null>(null)
const contextLabel=computed(()=>entry.value?.company_name??'尚未确认所属机构')
const isPreview=computed(()=>route.query.preview==='1')
const fieldOrder=['registration_code','home_store_id','mobile','name','password','confirm','agreement'] as const

async function focusFirstError(){
  const field=fieldOrder.find(name=>Boolean(errors[name]))
  if(!field)return
  await nextTick()
  const control=formRoot.value?.querySelector<HTMLElement>(`[data-registration-field="${field}"]`)
  control?.focus()
  control?.scrollIntoView({behavior:'smooth',block:'center'})
}

async function resolveContext(){
  if(resolving.value)return
  entry.value=null;form.home_store_id='';submitError.value=''
  entryMessage.value='';entryState.value='loading'
  if(!form.registration_code.trim()){entryState.value='unavailable';entryMessage.value='注册链接不存在或已失效，请联系机构获取最新链接。';return}
  resolving.value=true
  try{
    entry.value=await registrationApi.getEntry(form.registration_code.trim());delete errors.registration_code
    entryState.value=entry.value.stores.length?'ready':'empty'
    if(entryState.value==='empty')entryMessage.value='当前机构暂无可用于注册的门店，请联系机构。'
  }
  catch(caught){
    const failure=parseRegistrationFailure(caught)
    entryState.value='unavailable'
    entryMessage.value=failure.status===404
      ?'注册链接不存在或已失效，请联系机构获取最新链接。'
      :failure.code==='company_not_operational'
        ?'注册入口当前不可用，请联系机构。'
        :registrationErrorMessage(caught,'无法确认注册链接，请稍后重试。')
  }
  finally{resolving.value=false}
}
function validate(){
  for(const key of Object.keys(errors)) delete errors[key]
  if(!form.registration_code.trim())errors.registration_code='请输入机构提供的注册链接代码'
  else if(!entry.value||entry.value.registration_slug!==form.registration_code.trim())errors.registration_code='请先确认注册链接'
  if(!form.home_store_id)errors.home_store_id='请选择所属门店'
  if(!/^1\d{10}$/.test(form.mobile))errors.mobile='请输入11位手机号'
  if(!form.name.trim())errors.name='请输入姓名'
  if(form.password.length<8)errors.password='密码至少8位'
  if(form.confirm!==form.password)errors.confirm='两次输入的密码不一致'
  if(!form.agreement)errors.agreement='请确认申请信息真实有效'
  return Object.keys(errors).length===0
}
async function submit(){
  if(submitting.value||entryState.value!=='ready'||isPreview.value)return
  submitError.value='';if(!validate()){await focusFirstError();return}submitting.value=true
  try{
    const result=await registrationApi.submit({registration_slug:entry.value!.registration_slug,home_store_id:Number(form.home_store_id),mobile:form.mobile,name:form.name.trim(),password:form.password})
    sessionStorage.setItem(registrationTrackingKey(result.id),result.tracking_token)
    form.password='';form.confirm=''
    await router.push(`/register/result/${result.id}`)
  }catch(caught){
    const failure=parseRegistrationFailure(caught)
    Object.assign(errors,failure.fields)
    await focusFirstError()
    if(['home_store_disabled','home_store_not_operational','company_not_operational'].includes(failure.code??'')){
      entry.value=null;entryState.value='unavailable'
      entryMessage.value=failure.code==='company_not_operational'
        ?'所属公司当前不可运营，请联系机构。'
        :failure.code==='home_store_not_operational'
          ?'所选门店当前不可运营，请联系机构。'
          :'所选门店当前不可用于注册，请联系机构。'
    }
    submitError.value=failure.code==='account_already_exists'
      ?'该手机号已经注册，请直接登录或联系机构。'
      :failure.code==='registration_already_pending'
        ?'该手机号已有待审核申请，请使用原查询凭证查看结果。'
          :failure.code==='home_store_disabled'
          ?'所选门店当前不可用于注册，请联系机构。'
          :registrationErrorMessage(caught,'注册申请提交失败，请核对信息后重试。')
  }
  finally{submitting.value=false}
}
onMounted(resolveContext)
</script>

<template>
  <main class="registration-page">
    <section class="registration-shell" aria-labelledby="registration-title">
      <header class="registration-heading">
        <router-link to="/login" class="back-link">← 返回登录</router-link>
        <p class="eyebrow">学员注册申请</p>
        <h1 id="registration-title">加入你的瑜伽<span data-testid="registration-title-tail" class="registration-title-tail">训练空间</span></h1>
        <p>提交申请后由所属机构审核。审核通过前不会创建可登录账号。</p>
      </header>

      <section v-if="entryState==='loading'" data-entry-state="loading" class="entry-state" aria-live="polite">正在确认注册入口…</section>
      <section v-else-if="entryState==='empty'" data-entry-state="empty" class="entry-state" role="status">
        <strong>暂无可用于注册的门店</strong><p>{{ entryMessage }}</p>
        <button data-testid="retry-entry" type="button" :disabled="resolving" @click="resolveContext">重新确认</button>
      </section>
      <section v-else-if="entryState==='unavailable'" data-entry-state="unavailable" class="entry-state" role="alert">
        <strong>{{ entryMessage }}</strong>
        <button data-testid="retry-entry" type="button" :disabled="resolving" @click="resolveContext">{{ resolving?'确认中…':'重新确认' }}</button>
      </section>

      <section v-else data-entry-state="ready">
      <form ref="formRoot" data-testid="registration-form" novalidate @submit.prevent="submit">
        <p v-if="isPreview" data-preview-mode="readonly" class="preview-notice">管理员只读预览：当前入口使用真实机构信息，但不能提交申请。</p>
        <fieldset :disabled="isPreview">
        <section class="form-section">
          <div><span class="step">01</span><h2>确认所属机构</h2></div>
          <p class="section-note">公司与门店由机构注册链接确定，不能手工选择，避免账号绑定到错误组织。</p>
          <label>注册链接代码
            <span class="code-input"><input :value="form.registration_code" data-registration-field="registration_code" readonly aria-readonly="true" :aria-invalid="errors.registration_code?'true':undefined" :aria-describedby="errors.registration_code?'registration-code-error':undefined"><button type="button" :disabled="resolving" @click="resolveContext">{{ resolving?'确认中…':'重新确认' }}</button></span>
            <small v-if="errors.registration_code" id="registration-code-error" class="field-error">{{ errors.registration_code }}</small>
          </label>
          <div class="context-card"><span>所属公司</span><strong>{{ contextLabel }}</strong><small v-if="!entry">确认注册链接后可选择已启用门店。</small><label v-else>所属门店<select v-model="form.home_store_id" data-testid="registration-store" data-registration-field="home_store_id" :aria-invalid="errors.home_store_id?'true':undefined" :aria-describedby="errors.home_store_id?'registration-home-store-error':undefined"><option value="">请选择门店</option><option v-for="store in entry.stores" :key="store.id" :value="store.id">{{ store.name }}</option></select><small v-if="errors.home_store_id" id="registration-home-store-error" class="field-error">{{ errors.home_store_id }}</small></label></div>
        </section>

        <section class="form-section">
          <div><span class="step">02</span><h2>填写账号资料</h2></div>
          <div class="two-columns">
            <label>手机号<input v-model.trim="form.mobile" data-testid="registration-mobile" data-registration-field="mobile" type="tel" maxlength="11" autocomplete="username" placeholder="11位手机号" :aria-invalid="errors.mobile?'true':undefined" :aria-describedby="errors.mobile?'registration-mobile-error':undefined"><small v-if="errors.mobile" id="registration-mobile-error" class="field-error">{{ errors.mobile }}</small></label>
            <label>姓名<input v-model.trim="form.name" data-testid="registration-name" data-registration-field="name" autocomplete="name" placeholder="请输入真实姓名" :aria-invalid="errors.name?'true':undefined" :aria-describedby="errors.name?'registration-name-error':undefined"><small v-if="errors.name" id="registration-name-error" class="field-error">{{ errors.name }}</small></label>
            <label>设置密码<input v-model="form.password" data-testid="registration-password" data-registration-field="password" type="password" autocomplete="new-password" placeholder="至少8位" :aria-invalid="errors.password?'true':undefined" :aria-describedby="errors.password?'registration-password-error':undefined"><small v-if="errors.password" id="registration-password-error" class="field-error">{{ errors.password }}</small></label>
            <label>确认密码<input v-model="form.confirm" data-testid="registration-confirm" data-registration-field="confirm" type="password" autocomplete="new-password" placeholder="再次输入密码" :aria-invalid="errors.confirm?'true':undefined" :aria-describedby="errors.confirm?'registration-confirm-error':undefined"><small v-if="errors.confirm" id="registration-confirm-error" class="field-error">{{ errors.confirm }}</small></label>
          </div>
        </section>

        <section class="form-section membership-section">
          <div><span class="step">03</span><h2>初始会员信息</h2></div>
          <p>会员类型、有效期和余额将在机构审核后确定，申请时无需填写。</p>
          <span class="contract-badge">等待机构审核确认</span>
        </section>

        <label class="agreement"><input v-model="form.agreement" data-registration-field="agreement" type="checkbox" :aria-invalid="errors.agreement?'true':undefined" :aria-describedby="errors.agreement?'registration-agreement-error':undefined"> 我确认以上申请信息真实有效</label>
        <small v-if="errors.agreement" id="registration-agreement-error" class="field-error">{{ errors.agreement }}</small>
        </fieldset>
        <p v-if="submitError" class="submit-error" role="alert">{{ submitError }}</p>
        <button v-if="!isPreview" class="submit-button" :disabled="submitting">{{ submitting?'正在提交…':'提交注册申请' }}</button>
      </form>
      </section>
    </section>
  </main>
</template>

<style scoped>
.preview-notice{padding:12px;border-radius:var(--radius-md);color:#5b4a17;background:#fff6d9}.registration-page fieldset{display:grid;gap:20px;margin:0;padding:0;border:0;min-width:0}
.registration-page{--auth-muted:#5f6677;--auth-placeholder:#667085;min-height:100vh;overflow-x:hidden;padding:32px 18px;background:linear-gradient(145deg,#fff,var(--color-primary-lighter))}.registration-shell{width:min(100%,760px);margin:auto;padding:clamp(24px,5vw,44px);border:1px solid var(--color-border-light);border-radius:var(--radius-xl);background:#fff;box-shadow:var(--shadow-lg)}.registration-heading{display:grid;gap:8px;margin-bottom:30px}.registration-heading h1,.registration-heading p{margin:0}.registration-heading h1{max-width:100%;line-height:1.18;overflow-wrap:normal}.registration-title-tail{white-space:nowrap}.registration-heading>p:last-child{color:var(--auth-muted)}.back-link{width:max-content;margin-bottom:12px;color:var(--auth-muted)}.entry-state{display:grid;gap:12px;padding:24px;border:1px solid var(--color-border-light);border-radius:var(--radius-lg);background:var(--color-surface)}.entry-state p{margin:0;color:var(--auth-muted)}.entry-state button{width:max-content;padding:9px 16px;border:0;border-radius:99px;color:#fff;background:var(--color-primary)}form{display:grid;gap:20px}.form-section{display:grid;gap:14px;padding:20px;border:1px solid var(--color-border-light);border-radius:var(--radius-lg);background:var(--color-surface)}.form-section>div:first-child{display:flex;align-items:center;gap:10px}.form-section h2{margin:0;font-size:18px}.step{display:grid;place-items:center;width:30px;height:30px;border-radius:10px;color:var(--color-primary);background:var(--color-primary-lighter);font-size:11px;font-weight:800}.section-note,.membership-section p{margin:0;color:var(--auth-muted);font-size:13px}.two-columns{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px!important;align-items:start!important}label{display:grid;gap:7px;color:var(--color-text);font-size:13px;font-weight:600}input:not([type=checkbox]),select{width:100%;padding:12px;border:1px solid var(--color-border);border-radius:var(--radius-md);background:#fff;font:inherit;font-weight:400}input::placeholder{color:var(--auth-placeholder);opacity:1}input:focus,select:focus{outline:2px solid var(--color-primary-light);border-color:var(--color-primary)}.code-input{display:grid;grid-template-columns:1fr auto}.code-input input{border-radius:var(--radius-md) 0 0 var(--radius-md)}.code-input button{padding:0 16px;border:0;border-radius:0 var(--radius-md) var(--radius-md) 0;color:#fff;background:var(--color-primary)}.context-card{display:grid!important;gap:8px!important;padding:14px;border-radius:var(--radius-md);background:var(--color-primary-lighter)}.context-card span,.context-card small{color:var(--auth-muted);font-size:12px}.contract-badge{width:max-content;padding:6px 10px;border-radius:99px;color:#855b16;background:#fff4d6;font-size:12px}.agreement{display:flex;min-height:44px;align-items:center;gap:9px;padding:8px 0;cursor:pointer}.agreement input{flex:none}.field-error,.submit-error{color:#b93838;font-size:12px}.submit-error{margin:0;padding:12px;border-radius:var(--radius-md);background:#fff0f0}.submit-button{min-height:46px;border:0;border-radius:99px;color:#fff;background:var(--color-primary);font-weight:700}.submit-button:disabled{opacity:.6}@media(max-width:600px){.two-columns{grid-template-columns:1fr}.registration-page{padding:0}.registration-shell{min-height:100vh;border:0;border-radius:0;box-shadow:none}.registration-heading h1{font-size:clamp(26px,8vw,30px);letter-spacing:-.035em}}
.registration-page{background:var(--color-bg)}
.registration-shell{border-color:var(--color-border);box-shadow:var(--shadow-sm)}
.entry-state button,.submit-button{border-radius:var(--radius-md)}
</style>
