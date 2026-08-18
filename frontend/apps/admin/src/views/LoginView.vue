<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  PhArrowRight as ArrowRight, PhCalendarBlank as CalendarBlank,
  PhCheck as Check, PhSparkle as Sparkle, PhSpinnerGap as SpinnerGap,
} from '@phosphor-icons/vue'
import { ApiError } from '@newyoga/api-client'
import { useSessionStore } from '../session'

const login = ref('')
const password = ref('')
const route = useRoute()
const error = ref(route.query.reason === 'expired' ? '登录状态已失效，请重新登录。' : '')
const busy = ref(false)
const session = useSessionStore()
const router = useRouter()

async function submit() {
  busy.value = true
  error.value = ''
  try {
    await session.login(login.value, password.value)
    if (!session.identity?.roles.includes('owner')) {
      await session.logout()
      error.value = '该账号没有后台管理权限'
      return
    }
    router.replace('/workbench')
  } catch (exception) {
    error.value = exception instanceof ApiError ? exception.message : '暂时无法登录'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="admin-login">
    <section class="login-story">
      <div class="login-brand"><span><Sparkle :size="20" weight="fill" /></span><strong>NewYoga</strong></div>
      <div class="story-copy"><p class="eyebrow">STUDIO OPERATIONS</p><h1>让每一次排课，<br>都清晰而从容。</h1><p>人员、场馆、课程与训练记录，在一个安静、专注的工作空间里有序流转。</p><ul><li><Check :size="15" weight="bold" />统一管理会员与教练档案</li><li><Check :size="15" weight="bold" />快速掌握课程与场馆状态</li></ul></div>
      <div class="story-calendar"><div><CalendarBlank :size="20" /><span>今日课程</span><strong>6</strong></div><div class="calendar-bars"><i></i><i></i><i></i></div></div>
      <small>NEWYOGA · PRIVATE STUDIO</small>
    </section>
    <section class="login-panel">
      <form @submit.prevent="submit">
        <span class="mobile-login-brand"><Sparkle :size="18" weight="fill" />NewYoga</span>
        <p class="eyebrow">管理后台</p><h2>欢迎回来</h2><p class="login-hint">请输入管理员账号进入工作空间。</p>
        <label>手机号<input v-model.trim="login" required autocomplete="username" placeholder="请输入手机号" /></label>
        <label>密码<input v-model="password" type="password" required autocomplete="current-password" placeholder="请输入密码" /></label>
        <p v-if="error" class="form-error" role="alert">{{ error }}</p>
        <button class="login-submit" :disabled="busy"><SpinnerGap v-if="busy" :size="17" class="spin" /><template v-else>进入后台<ArrowRight :size="17" /></template></button>
        <small>仅限已授权的工作室管理员访问</small>
      </form>
    </section>
  </main>
</template>
