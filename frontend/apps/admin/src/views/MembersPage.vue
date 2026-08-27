<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { PhCaretRight, PhMagnifyingGlass, PhX } from '@phosphor-icons/vue'
import { accountApi, peopleApi, type Account, type Member } from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import { refreshToken } from '../adminUi'
const router=useRouter(),loading=ref(true),error=ref(''),query=ref(''),filter=ref<'all'|'active'|'disabled'>('all'),items=ref<Member[]>([]),accounts=ref<Account[]>([])
const loginMobile=(item:Member)=>accounts.value.find(account=>account.id===item.account_id)?.mobile||''
const filtered=computed(()=>items.value.filter(item=>(filter.value==='all'||item.status===filter.value)&&(!query.value.trim()||[item.name,loginMobile(item),item.contact,item.training_goal].some(v=>v.toLowerCase().includes(query.value.trim().toLowerCase())))))
async function load(){loading.value=true;error.value='';try{[items.value,accounts.value]=await Promise.all([peopleApi.allMembers(),accountApi.all()])}catch{error.value='会员资料读取失败，请稍后重试。'}finally{loading.value=false}}
onMounted(load);watch(refreshToken,load)
</script>
<template><PageState :loading="loading" :error="error" @retry="load"><div class="content"><section class="list-controls"><label class="search-box"><PhMagnifyingGlass :size="18"/><input v-model="query" placeholder="搜索姓名、登录手机号或训练目标"/><button v-if="query" @click="query=''" aria-label="清除搜索"><PhX :size="15"/></button></label><div class="filter-tabs"><button v-for="x in [{k:'all',l:'全部'},{k:'active',l:'正常'},{k:'disabled',l:'停用'}]" :key="x.k" :class="{active:filter===x.k}" @click="filter=x.k as typeof filter">{{x.l}}</button></div></section><section class="people-grid"><article v-for="item in filtered" :key="item.id" class="person-card"><div class="person-top"><span class="avatar members"><img v-if="item.avatar" :src="item.avatar" alt=""/> <template v-else>{{item.name.slice(0,1)}}</template></span><span class="status-dot" :class="item.status">{{item.status==='active'?'正常':'停用'}}</span></div><h2>{{item.name}}</h2><p>{{loginMobile(item)||'未绑定登录账号'}}</p><div class="card-divider"></div><small>{{item.training_goal||'尚未填写训练目标'}}</small><button @click="router.push(`/members/${item.id}`)">查看资料<PhCaretRight :size="15"/></button></article><p v-if="!filtered.length" class="empty grid-empty">没有找到匹配的会员</p></section></div></PageState></template>
