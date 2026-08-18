<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import AdminSidebar from '../components/AdminSidebar.vue'
import EntityDrawer from '../components/EntityDrawer.vue'
import PageHeader from '../components/PageHeader.vue'
import { openEntityDrawer, pageSubtitleOverride, pageTitleOverride, setPageIdentity, type EntityKind } from '../adminUi'

const route = useRoute()
const titles: Record<string, [string, string]> = {
  workbench: ['工作台', '一览今日运营状态与近期课程安排'],
  courses: ['课程记录', '查看所有课程的时间、人员、场馆与课程状态'],
  members: ['会员管理', '维护会员档案与教练归属关系'],
  coaches: ['教练团队', '查看教练状态、个人资料与课程记录'],
  venues: ['场馆管理', '管理可用场馆、地址信息与使用记录'],
  settings: ['系统设置', '查看后台工作空间、显示和账户安全设置'],
  registrations: ['注册申请', '审核会员提交的账号注册申请'],
}
const section = computed(() => String(route.meta.section || 'workbench'))
const page = computed(() => titles[section.value])
const createLabel = computed(() => route.meta.createKind ? '新建' : undefined)
watch(() => route.path, () => setPageIdentity('',''), { immediate: true })
</script>

<template>
  <main class="admin-shell">
    <AdminSidebar />
    <section class="workspace">
      <PageHeader :title="pageTitleOverride || page[0]" :subtitle="pageSubtitleOverride || page[1]" :create-label="createLabel" @create="openEntityDrawer(route.meta.createKind as EntityKind)" />
      <div class="workspace-body"><RouterView v-slot="{ Component, route: viewRoute }"><Transition name="page"><component :is="Component" :key="viewRoute.fullPath" /></Transition></RouterView></div>
    </section>
    <EntityDrawer />
  </main>
</template>
