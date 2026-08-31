<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, ref } from 'vue'
import { classRecordsApi, type ClassRecord } from '@/api/modules/training'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import StudentPageScaffold from '@/components/student/StudentPageScaffold.vue'
import { useAuthStore } from '@/stores/auth'
import { monthParams, parseRecordList } from './studentRecordFeedbackFlow'

const auth=useAuthStore()
const records=ref<ClassRecord[]>([]),loading=ref(false),refreshing=ref(false),error=ref(''),warning=ref('')
const month=ref(''),trainerId=ref(''),theme=ref('')
let generation=0
const activeKeys=new Set<string>()
const allowed=computed(()=>auth.user?.role==='student')
const trainers=computed(()=>Array.from(new Map(records.value.map(item=>[item.trainer_id,item.trainer_name])).entries()))
const themes=computed(()=>Array.from(new Set(records.value.map(item=>item.theme))))
const visible=computed(()=>records.value.filter(item=>(!trainerId.value||item.trainer_id===trainerId.value)&&(!theme.value||item.theme===theme.value)))
const attendanceText=(value:string)=>value==='late'?'迟到':'出勤'
function errorText(caught:unknown){if(!axios.isAxiosError(caught)||!caught.response)return'无法连接服务，请检查网络后重试。';return caught.response.status===403?'当前账号无权查看训练档案。':'训练档案加载失败，请稍后重试。'}
async function load(){
  if(!allowed.value)return
  const range=month.value?monthParams(month.value):{}
  if(month.value&&!range){error.value='请选择有效月份。';return}
  const requestKey=month.value||'all'
  if(activeKeys.has(requestKey))return
  activeKeys.add(requestKey)
  const request=++generation,preserve=records.value.length>0
  if(preserve)refreshing.value=true;else loading.value=true
  error.value=''
  try{const raw=await classRecordsApi.list({status:'completed',ordering:'-class_date',...range});if(request!==generation||!allowed.value)return;const parsed=parseRecordList(raw,auth.user!);records.value=parsed.records;warning.value=parsed.invalidCount?'部分档案暂时无法显示，请稍后刷新。':''}
  catch(caught){if(request===generation)error.value=errorText(caught)}
  finally{activeKeys.delete(requestKey);if(request===generation){loading.value=false;refreshing.value=false}}
}
defineExpose({load,month})
onMounted(load)
</script>

<template>
  <StudentPageScaffold page-id="S06" available title="训练档案" kicker="每课记录" description="查看本人已完成的逐课档案；每次出勤对应独立记录。">
    <section class="panel">
      <p v-if="!allowed" class="pending-note" role="alert">当前账号无法查看训练档案。</p>
      <template v-else>
        <div class="toolbar">
          <label>月份<input v-model="month" type="month" @change="load"></label>
          <label>课程<select v-model="theme"><option value="">全部课程</option><option v-for="item in themes" :key="item" :value="item">{{item}}</option></select></label>
          <label>训练师<select v-model="trainerId"><option value="">全部训练师</option><option v-for="([id,name]) in trainers" :key="id" :value="id">{{name}}</option></select></label>
          <button type="button" :disabled="loading||refreshing" @click="load">{{refreshing?'刷新中…':'刷新'}}</button>
        </div>
        <LoadingSpinner :show="loading"/><p v-if="refreshing" class="pending-note" role="status">正在更新训练档案…</p>
        <p v-if="error" class="pending-note" role="alert">{{error}} <button type="button" @click="load">重试</button></p><p v-if="warning" class="pending-note" role="status">{{warning}}</p>
        <div v-if="!loading&&!error&&visible.length" class="list" style="margin-top:14px"><router-link v-for="item in visible" :key="item.id" class="course-card" :to="`/student/records/${item.id}`"><div class="thumb"></div><div><strong>{{item.theme}}</strong><small>{{item.class_date}} · {{item.store_name}} · {{item.trainer_name}}</small><small>第 {{item.session_number??'—'}} 次 · {{attendanceText(item.attendance_status)}}</small></div><span class="status-chip">{{item.completion_rating===null?'未评分':`${item.completion_rating}/5`}}</span></router-link></div>
        <div v-else-if="!loading&&!error&&!warning" class="empty" style="margin-top:14px"><div><i></i><strong>暂无已完成档案</strong><p>训练师完成本人的课时档案后会显示在这里。</p></div></div>
        <div v-else-if="!loading&&!error&&warning&&!visible.length" class="empty"><p>档案数据暂时无法确认，请稍后刷新。</p></div>
      </template>
    </section>
  </StudentPageScaffold>
</template>
