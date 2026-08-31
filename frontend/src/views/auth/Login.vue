<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { showToast } from 'vant'
import axios from 'axios'
import { useRoute, useRouter } from 'vue-router'

import { postLoginDestination } from '@/router'
import { useAuthStore } from '@/stores/auth'

const mobile = ref('')
const password = ref('')
const error = ref('')
const errorField = ref<'mobile' | 'password' | null>(null)
const submitting = ref(false)
type LoginFieldHandle = { $el:HTMLElement; focus:()=>void }
const mobileField = ref<LoginFieldHandle | null>(null)
const passwordField = ref<LoginFieldHandle | null>(null)
const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

function loginErrorCode(data: unknown) {
  if (!data || typeof data !== 'object') return null
  const error = (data as { error?: unknown }).error
  if (!error || typeof error !== 'object') return null
  const code = (error as { code?: unknown }).code
  return typeof code === 'string' ? code : null
}

function loginErrorMessage(caught: unknown) {
  if (!axios.isAxiosError(caught)) return '登录请求失败，请稍后重试'
  if (!caught.response) return '无法连接服务器，请检查网络后重试'
  if (caught.response.status === 401) {
    const code = loginErrorCode(caught.response.data)
    if (code === 'account_disabled') return '账号已停用，请联系管理员'
    if (code === 'invalid_credentials') return '手机号或密码错误'
    return '登录请求失败，请稍后重试'
  }
  if (caught.response.status === 403) return '账号已停用或无权登录，请联系管理员'
  if (caught.response.status >= 500) return '服务暂时不可用，请稍后重试'
  return '登录请求失败，请稍后重试'
}

function syncFieldAccessibility() {
  for (const [name,field] of [['mobile',mobileField],['password',passwordField]] as const) {
    const input=field.value?.$el.querySelector('input')
    if (!input) continue
    if (errorField.value===name) {
      input.setAttribute('aria-invalid','true')
      input.setAttribute('aria-describedby','login-field-error')
    } else {
      input.removeAttribute('aria-invalid')
      input.removeAttribute('aria-describedby')
    }
  }
}

function clearFieldError() {
  errorField.value=null
  error.value=''
  syncFieldAccessibility()
}

async function showFieldError(field:'mobile'|'password',message:string) {
  errorField.value=field
  error.value=message
  await nextTick()
  syncFieldAccessibility()
  ;(field==='mobile'?mobileField.value:passwordField.value)?.focus()
}

async function submit() {
  if (submitting.value) return
  clearFieldError()
  if (!/^1\d{10}$/.test(mobile.value)) {
    await showFieldError('mobile','请输入11位手机号')
    return
  }
  if (!password.value) {
    await showFieldError('password','请输入密码')
    return
  }
  submitting.value = true
  try {
    await auth.login(mobile.value, password.value)
    if (auth.user) await router.replace(postLoginDestination(router, route.query.redirect, auth.user.role))
  } catch (caught) {
    errorField.value=null
    error.value = loginErrorMessage(caught)
    syncFieldAccessibility()
    showToast(error.value)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="login-page">
    <section class="login-card" aria-labelledby="login-title">
      <div class="brand-lockup"><div class="brand-mark">N</div><div><strong>NewYoga</strong><small>TRAINING OPERATIONS</small></div></div>
      <p class="eyebrow">欢迎回来</p>
      <h1 id="login-title">登录训练工作区</h1>
      <p class="subtitle">使用手机号与密码继续。系统会根据唯一角色进入当前已开放模块。</p>
      <form novalidate @submit.prevent="submit">
        <van-field
          ref="mobileField"
          v-model="mobile"
          data-testid="mobile-input"
          name="mobile"
          type="tel"
          maxlength="11"
          label="手机号"
          placeholder="请输入11位手机号"
          autocomplete="username"
          :error="errorField==='mobile'"
        />
        <van-field
          ref="passwordField"
          v-model="password"
          data-testid="password-input"
          name="password"
          type="password"
          label="密码"
          placeholder="请输入密码"
          autocomplete="current-password"
          :error="errorField==='password'"
        />
        <p v-if="error" :id="errorField?'login-field-error':'login-general-error'" class="form-error" role="alert">{{ error }}</p>
        <van-button block type="primary" native-type="submit" :loading="submitting" :disabled="submitting">登录</van-button>
      </form>
      <p class="register-note">还没有学员账号？请使用所属机构提供的专属注册链接提交申请。</p>
    </section>
  </main>
</template>

<style scoped>
.login-page { --auth-muted:#5f6677; --auth-placeholder:#667085; min-height:100vh; display:grid; place-items:center; padding:24px; background:var(--color-bg); }
.login-card { width:min(100%,430px); padding:36px; border:1px solid var(--color-border); border-radius:var(--radius-xl); background:#fff; box-shadow:var(--shadow-sm); }
.brand-lockup { display:flex; align-items:center; gap:12px; margin-bottom:34px; }.brand-lockup div:last-child { display:grid; }.brand-lockup small { color:var(--auth-muted); font-size:11px; letter-spacing:.12em; }
.brand-mark { display:grid; place-items:center; width:48px; height:48px; border-radius:var(--radius-lg); color:white; background:var(--color-primary); font-weight:800; box-shadow:var(--shadow-xs); }
h1 { margin:4px 0 8px; color:var(--color-text); font-size:28px; font-weight:600; letter-spacing:-.04em; }
.eyebrow { margin:0; color:var(--auth-muted); font-size:12px; font-weight:600; letter-spacing:.08em; text-transform:uppercase; }
.subtitle { margin:0 0 26px; color:var(--auth-muted); font-size:14px; }
form { display: grid; gap: 16px; }
.login-card :deep(.van-field__control::placeholder){color:var(--auth-placeholder);opacity:1}
.form-error { margin: -4px 16px 0; color: #c43d3d; font-size: 14px; }
.register-note { margin:22px 0 0; color:var(--auth-muted); text-align:center; font-size:13px; }
@media(max-width:520px){.login-page{padding:0}.login-card{min-height:100vh;padding:28px 22px;border:0;border-radius:0;box-shadow:none}.brand-lockup{margin-bottom:48px}}
</style>
