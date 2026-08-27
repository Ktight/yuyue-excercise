<script setup lang="ts">
import { useRouter, useRoute } from 'vue-router'
import {
  PhCalendarBlank, PhCaretRight, PhGearSix, PhHouse, PhMapPin,
  PhBellRinging, PhSignOut, PhSparkle, PhUserCircle, PhUsersThree,
} from '@phosphor-icons/vue'
import { useSessionStore } from '../session'

const router = useRouter()
const route = useRoute()
const session = useSessionStore()
const nav = [
  { key: 'workbench', label: '工作台', icon: PhHouse },
  { key: 'courses', label: '课程记录', icon: PhCalendarBlank },
  { key: 'members', label: '会员管理', icon: PhUsersThree },
  { key: 'registration-applications', label: '注册申请', icon: PhBellRinging },
  { key: 'coaches', label: '教练团队', icon: PhUserCircle },
  { key: 'venues', label: '场馆管理', icon: PhMapPin },
]

function active(key: string) {
  return route.path === `/${key}` || route.path.startsWith(`/${key}/`)
}

async function logout() {
  await session.logout()
  await router.replace('/login')
}
</script>

<template>
  <aside class="sidebar">
    <div class="admin-brand">
      <span class="brand-symbol"><PhSparkle :size="19" weight="fill" /></span>
      <div><strong>NewYoga</strong><span>Studio Admin</span></div>
    </div>
    <p class="nav-label">工作空间</p>
    <nav class="side-nav" aria-label="后台导航">
      <button v-for="item in nav" :key="item.key" :class="{ active: active(item.key) }" @click="router.push('/' + item.key)">
        <component :is="item.icon" :size="18" />
        <span>{{ item.label }}</span>
        <PhCaretRight v-if="active(item.key)" :size="14" />
      </button>
    </nav>
    <div class="sidebar-bottom">
      <button class="settings-link" :class="{ active: route.path === '/settings' }" @click="router.push('/settings')">
        <PhGearSix :size="18" /><span class="settings-text">系统设置</span><PhCaretRight :size="14" />
      </button>
      <div class="account-card">
        <span class="account-avatar">{{ session.identity?.account.login.slice(-2) }}</span>
        <div><strong>管理员</strong><span>{{ session.identity?.account.login }}</span></div>
        <button aria-label="退出登录" title="退出登录" @click="logout"><PhSignOut :size="17" /></button>
      </div>
    </div>
  </aside>
</template>
