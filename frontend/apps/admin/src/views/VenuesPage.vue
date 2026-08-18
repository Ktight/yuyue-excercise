<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { PhCaretRight, PhMagnifyingGlass, PhMapPin, PhX } from '@phosphor-icons/vue'
import { venueApi, type Venue } from '@newyoga/api-client'
import PageState from '../components/PageState.vue'
import { refreshToken } from '../adminUi'
const router=useRouter(),loading=ref(true),error=ref(''),query=ref(''),filter=ref<'all'|'active'|'disabled'>('all'),items=ref<Venue[]>([])
const filtered=computed(()=>items.value.filter(item=>(filter.value==='all'||item.status===filter.value)&&(!query.value.trim()||[item.name,item.address,item.contact].some(v=>v.toLowerCase().includes(query.value.trim().toLowerCase())))))
async function load(){loading.value=true;error.value='';try{items.value=await venueApi.all()}catch{error.value='场馆资料读取失败，请稍后重试。'}finally{loading.value=false}}
onMounted(load);watch(refreshToken,load)
</script>
<template><PageState :loading="loading" :error="error" @retry="load"><div class="content"><section class="list-controls"><label class="search-box"><PhMagnifyingGlass :size="18"/><input v-model="query" placeholder="搜索场馆名称、地址或联系方式"/><button v-if="query" @click="query=''" aria-label="清除搜索"><PhX :size="15"/></button></label><div class="filter-tabs"><button v-for="x in [{k:'all',l:'全部'},{k:'active',l:'可使用'},{k:'disabled',l:'停用'}]" :key="x.k" :class="{active:filter===x.k}" @click="filter=x.k as typeof filter">{{x.l}}</button></div></section><section class="venue-grid"><article v-for="item in filtered" :key="item.id" class="venue-card"><div class="venue-map" :class="{'has-image':item.image}"><img v-if="item.image" :src="item.image" :alt="item.name"/><template v-else><PhMapPin :size="24" weight="fill"/><span>场馆 {{item.id}}</span></template></div><div class="venue-content"><div class="person-top"><h2>{{item.name}}</h2><span class="status-dot" :class="item.status">{{item.status==='active'?'可使用':'停用'}}</span></div><p>{{item.address}}</p><small>{{item.location_info||'暂无位置补充说明'}}</small><button @click="router.push(`/venues/${item.id}`)">查看场馆<PhCaretRight :size="15"/></button></div></article><p v-if="!filtered.length" class="empty grid-empty">没有找到匹配的场馆</p></section></div></PageState></template>
