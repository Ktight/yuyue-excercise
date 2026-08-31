<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import { assessmentsApi, studentsApi, type Assessment, type StudentProfile } from '@/api/modules/members'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import { useAuthStore } from '@/stores/auth'

const route=useRoute(),auth=useAuthStore(),studentId=computed(()=>String(route.params.id))
const student=ref<StudentProfile>(),assessments=ref<Assessment[]>([])
const coreLoading=ref(false),coreRefreshing=ref(false),coreError=ref(''),timelineLoading=ref(false),timelineRefreshing=ref(false),timelineError=ref('')
let coreGeneration=0,timelineGeneration=0
const ordered=computed(()=>[...assessments.value].sort((a,b)=>b.assess_date.localeCompare(a.assess_date)))
const canCreate=computed(()=>auth.user?.role==='trainer'&&student.value?.status==='active'&&student.value.account.status==='active'&&String(student.value.primary_trainer?.id)===String(auth.user.id))
function fact(value:string|null|undefined){return value?.trim()||'未记录'}
async function loadCore(background=false){const id=studentId.value,generation=++coreGeneration;if(background)coreRefreshing.value=true;else coreLoading.value=true;coreError.value='';try{const value=await studentsApi.getDetail(id);if(generation!==coreGeneration||id!==studentId.value)return false;student.value=value;return true}catch{if(generation===coreGeneration)coreError.value='学员资料读取失败或已不可访问。';return false}finally{if(generation===coreGeneration){coreLoading.value=false;coreRefreshing.value=false}}}
async function loadTimeline(background=false){const id=studentId.value,generation=++timelineGeneration;if(background)timelineRefreshing.value=true;else timelineLoading.value=true;timelineError.value='';try{const value=await assessmentsApi.getList(id);if(generation!==timelineGeneration||id!==studentId.value)return false;assessments.value=value;return true}catch{if(generation===timelineGeneration)timelineError.value='身体评估时间线读取失败，请重试。';return false}finally{if(generation===timelineGeneration){timelineLoading.value=false;timelineRefreshing.value=false}}}
function loadRoute(){coreGeneration++;timelineGeneration++;student.value=undefined;assessments.value=[];void loadCore();void loadTimeline()}
watch(studentId,loadRoute,{immediate:true})
</script>

<template>
  <section class="assessment-page" data-page-id="T07">
    <router-link class="back" :to="`/trainer/students/${studentId}`">← 返回学员详情</router-link>
    <header><div><span>身体评估</span><h1>身体评估历史</h1><p>{{student?.account.name||'负责学员'}}的历次真实体测与同口径对比</p></div><router-link v-if="canCreate" class="primary-link" :to="`/trainer/students/${studentId}/assessments/new`">新增评估</router-link></header>
    <p v-if="coreLoading">正在读取学员资料…</p><p v-if="coreRefreshing">正在刷新学员资料…</p><p v-if="coreError" class="notice error">{{coreError}} <button type="button" @click="loadCore(true)">重试资料</button></p>
    <div class="timeline-head"><p v-if="timelineLoading">正在读取身体评估…</p><p v-if="timelineRefreshing">正在刷新身体评估…</p><button type="button" data-testid="assessment-history-refresh" :disabled="timelineLoading||timelineRefreshing" @click="loadTimeline(true)">刷新评估</button></div>
    <p v-if="timelineError" class="notice error">{{timelineError}} <button type="button" data-testid="assessment-history-retry" @click="loadTimeline(true)">重试</button></p>
    <p v-if="!timelineLoading&&!timelineError&&!ordered.length" class="notice">尚无身体评估记录。</p>
    <div v-if="ordered.length" class="timeline"><article v-for="item in ordered" :key="item.id" class="assessment-card"><div class="card-head"><div><time>{{item.assess_date}}</time><h2>身体评估</h2></div><span>录入：{{fact(item.recorder.name)}}</span></div><dl><div><dt>身高</dt><dd>{{item.height??'—'}}<small v-if="item.height"> cm</small></dd></div><div><dt>体重</dt><dd>{{item.weight??'—'}}<small v-if="item.weight"> kg</small></dd></div><div><dt>柔韧</dt><dd>{{item.flexibility_score??'—'}}</dd></div><div><dt>核心</dt><dd>{{item.core_strength_score??'—'}}</dd></div></dl><div class="postures"><p><strong>脊柱：</strong>{{fact(item.posture_spine)}}</p><p><strong>骨盆：</strong>{{fact(item.posture_pelvis)}}</p><p><strong>肩颈：</strong>{{fact(item.posture_shoulder)}}</p></div><div v-if="item.photos.length" class="photos"><PrivateMediaImage v-for="photo in item.photos" :key="photo" :reference="photo" :alt="`${item.assess_date}体测照片`"/></div><p class="notes">{{fact(item.notes)}}</p><router-link :to="`/trainer/students/${studentId}/assessments/${item.id}`">查看{{canCreate&&String(item.recorder.id)===String(auth.user?.id)?'或编辑':'（只读）'}} →</router-link></article></div>
  </section>
</template>

<style scoped>
.assessment-page{width:min(100%,980px);margin:auto;padding:28px 24px calc(96px + env(safe-area-inset-bottom));color:#111;overflow-x:hidden;font-family:Inter,"Microsoft YaHei",sans-serif}.back{display:inline-flex;min-height:44px;align-items:center;color:#111;font-weight:600}header{display:flex;align-items:end;justify-content:space-between;gap:16px;margin:8px 0 20px;padding-bottom:20px;border-bottom:1px solid #e5e7eb}header span,time{color:#6b7280;font-size:12px;font-weight:600}h1{margin:4px 0;font-size:36px;font-weight:600;letter-spacing:-.04em}.primary-link{min-height:40px;padding:10px 15px;border-radius:8px;color:#fff;background:#111}.notice{padding:20px;border:1px solid #e5e7eb;border-radius:12px;background:#f8f9fa;color:#6b7280}.notice.error{color:#991b1b;background:#fef2f2}.timeline-head{display:flex;justify-content:space-between;align-items:center}.timeline{display:grid;gap:12px}.assessment-card{padding:20px;border:1px solid #e5e7eb;border-radius:12px;background:#fff}.card-head{display:flex;justify-content:space-between;gap:12px}dl{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:16px 0}dl div,.postures p{padding:10px;border:1px solid #e5e7eb;border-radius:8px;background:#f8f9fa}.postures{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.photos{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.photos :deep(.private-image){aspect-ratio:1;overflow:hidden;border-radius:8px}@media(max-width:520px){.assessment-page{padding:18px 14px calc(96px + env(safe-area-inset-bottom))}header{align-items:start;flex-direction:column}h1{font-size:30px}dl,.postures{grid-template-columns:1fr 1fr}.primary-link{min-height:44px}}
</style>
