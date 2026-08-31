<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '@/api/modules/auth'
import { useAuthStore } from '@/stores/auth'
import { safeFormFailure } from '@/utils/profileSecurityError'
import { useUnsavedChangesGuard } from '@/composables/useUnsavedChangesGuard'

const form=reactive({current:'',next:'',confirm:''}),errors=reactive<Record<string,string>>({})
const submitting=ref(false),feedback=ref<{kind:'error'|'success';message:string}|null>(null)
const bypassDirtyGuard=ref(false),dirty=computed(()=>Boolean(form.current||form.next||form.confirm))
const auth=useAuthStore(),router=useRouter()
useUnsavedChangesGuard(dirty,bypassDirtyGuard)
function clearErrors(){for(const key of Object.keys(errors))delete errors[key]}
function clearPasswords(){form.current='';form.next='';form.confirm=''}
async function submit(){
  if(submitting.value)return
  clearErrors();feedback.value=null
  if(!form.current)errors.current='请输入当前密码'
  if(form.next.length<8)errors.next='新密码至少 8 位'
  if(form.next!==form.confirm)errors.confirm='两次输入的新密码不一致'
  if(Object.keys(errors).length)return
  submitting.value=true
  try{await authApi.changePassword(form.current,form.next);bypassDirtyGuard.value=true;clearPasswords();feedback.value={kind:'success',message:'密码已修改，请重新登录。'};auth.logout();await router.replace('/login')}
  catch(error){const failure=safeFormFailure(error,{current_password:'current',new_password:'next'} ,'密码修改失败，请检查后重试。');Object.assign(errors,failure.fields);feedback.value={kind:'error',message:failure.message}}
  finally{submitting.value=false}
}
async function logout(){bypassDirtyGuard.value=true;clearPasswords();auth.logout();await router.replace('/login')}
</script>

<template>
  <main class="common-page" data-page-id="G06"><header class="page-heading"><p class="eyebrow">账号与安全</p><h1>账号安全</h1></header>
    <form class="surface-form" @submit.prevent="submit"><fieldset :disabled="submitting"><label>当前密码<input v-model="form.current" data-testid="current-password" type="password" autocomplete="current-password"><small v-if="errors.current">{{errors.current}}</small></label><label>新密码<input v-model="form.next" data-testid="new-password" type="password" autocomplete="new-password"><small v-if="errors.next">{{errors.next}}</small></label><label>确认新密码<input v-model="form.confirm" data-testid="confirm-password" type="password" autocomplete="new-password"><small v-if="errors.confirm">{{errors.confirm}}</small></label></fieldset><p v-if="feedback" class="section-feedback" :class="feedback.kind" :role="feedback.kind==='error'?'alert':'status'">{{feedback.message}}</p><button :disabled="submitting">{{submitting?'修改中…':'修改密码'}}</button></form>
    <button data-testid="logout" class="danger secondary logout" type="button" @click="logout">退出登录</button>
  </main>
</template>

<style scoped>
.surface-form fieldset{display:grid;gap:14px;margin:0;padding:0;border:0}.surface-form label{display:grid;gap:6px}.surface-form small,.section-feedback.error{color:var(--color-danger)}.section-feedback{padding:11px;border-radius:var(--radius-md);background:var(--color-primary-lighter)}.section-feedback.success{color:#276847}
.surface-form{border-color:var(--color-border)}
</style>
