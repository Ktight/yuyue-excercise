<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { PhCheck, PhClock, PhUserPlus, PhX } from '@phosphor-icons/vue'
import {
  ApiError,
  registrationApi,
  type MemberRegistrationApplication,
} from '@newyoga/api-client'
import PageState from '../components/PageState.vue'

const loading = ref(true)
const error = ref('')
const busyId = ref('')
const items = ref<MemberRegistrationApplication[]>([])
const filter = ref<'pending' | 'all'>('pending')
const visible = computed(() => filter.value === 'all'
  ? items.value
  : items.value.filter((item) => item.status === 'pending'))

const statusText = {
  pending: '待审核',
  approved: '已通过',
  rejected: '已拒绝',
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = (await registrationApi.all()).data
  } catch {
    error.value = '注册申请读取失败，请稍后重试。'
  } finally {
    loading.value = false
  }
}

async function review(item: MemberRegistrationApplication, action: 'approve' | 'reject') {
  busyId.value = item.id
  error.value = ''
  try {
    const result = action === 'approve'
      ? await registrationApi.approve(item.id)
      : await registrationApi.reject(item.id)
    items.value = items.value.map((entry) => entry.id === item.id ? result.data : entry)
  } catch (caught) {
    error.value = caught instanceof ApiError ? caught.body.message : '审核失败，请稍后重试。'
  } finally {
    busyId.value = ''
  }
}

onMounted(load)
</script>

<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <div class="content registration-page">
      <section class="list-controls">
        <div class="filter-tabs">
          <button :class="{ active: filter === 'pending' }" @click="filter = 'pending'">待审核</button>
          <button :class="{ active: filter === 'all' }" @click="filter = 'all'">全部记录</button>
        </div>
        <span class="registration-count"><PhClock :size="16" />{{ items.filter(item => item.status === 'pending').length }} 条待处理</span>
      </section>

      <section class="registration-list">
        <article v-for="item in visible" :key="item.id" class="registration-card">
          <span class="registration-avatar"><PhUserPlus :size="22" /></span>
          <div class="registration-copy">
            <div><h2>{{ item.name }}</h2><span :class="['review-status', item.status]">{{ statusText[item.status] }}</span></div>
            <p>{{ item.mobile }}</p>
            <small>申请时间 {{ new Date(item.created_at).toLocaleString('zh-CN') }}</small>
          </div>
          <div v-if="item.status === 'pending'" class="registration-actions">
            <button class="secondary-button" :disabled="busyId === item.id" @click="review(item, 'reject')"><PhX :size="16" />拒绝</button>
            <button class="primary-button" :disabled="busyId === item.id" @click="review(item, 'approve')"><PhCheck :size="16" />通过并创建会员</button>
          </div>
        </article>
        <div v-if="!visible.length" class="empty registration-empty">当前没有{{ filter === 'pending' ? '待审核的' : '' }}注册申请</div>
      </section>
    </div>
  </PageState>
</template>
