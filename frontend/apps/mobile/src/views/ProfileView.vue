<script setup lang="ts">
import { useRouter } from 'vue-router'; import { MobileTopBar } from '@newyoga/ui'; import { useSessionStore } from '../session';
const router=useRouter(); const session=useSessionStore(); async function logout(){await session.logout(); router.replace('/login')}
</script>
<template><section class="screen"><MobileTopBar title="我的" :can-go-back="false"/><div class="app-scroll profile-page"><div class="profile-card"><div class="avatar">{{ session.identity?.account.login.slice(0,1) }}</div><h1>{{ session.identity?.account.login }}</h1><p>{{ session.identity?.roles.join(' · ') }}</p></div><button class="settings-row" type="button">修改密码<span>›</span></button><button class="danger-button" type="button" @click="logout">退出登录</button></div></section></template>
