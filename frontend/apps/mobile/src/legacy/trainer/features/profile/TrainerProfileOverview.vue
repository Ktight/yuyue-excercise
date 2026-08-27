<script setup lang="ts">
import {
  PhBookOpenText,
  PhCaretRight,
  PhChalkboardTeacher,
  PhGearSix,
  PhIdentificationCard,
} from '@phosphor-icons/vue';
import type { TrainerProfileCard, TrainerProfilePage } from './profile.types';

defineProps<{
  card: TrainerProfileCard;
  pendingRecords: number;
}>();
const emit = defineEmits<{ open: [page: TrainerProfilePage] }>();

const menus: Array<{
  page: TrainerProfilePage;
  label: string;
  description: string;
  icon: typeof PhBookOpenText;
}> = [
  { page: 'teaching', label: '教学动态', description: '课后记录与课堂反馈', icon: PhBookOpenText },
  {
    page: 'courses',
    label: '我的课程',
    description: '后台分配的课程安排',
    icon: PhChalkboardTeacher,
  },
  {
    page: 'professional',
    label: '专业档案',
    description: '资历、专长与教学数据',
    icon: PhIdentificationCard,
  },
  { page: 'settings', label: '通用设置', description: '账号、安全与偏好', icon: PhGearSix },
];
</script>

<template>
  <section class="student-profile-overview trainer-profile-overview">
    <button class="student-profile-identity" type="button" @click="emit('open', 'public')">
      <img class="student-profile-avatar" :src="card.avatarUrl" alt="" />
      <span class="student-profile-identity-copy">
        <strong>{{ card.nickname }}</strong>
        <span>{{ card.bio }}</span>
        <small
          >{{ card.studentCount }} 位学员 · {{ card.courseCount }} 节课程 ·
          {{ card.praiseCount }} 次好评</small
        >
      </span>
      <PhCaretRight :size="20" weight="bold" />
    </button>

    <div class="student-profile-badges">
      <span>全职教练</span><span>擅长肩颈理疗</span><span>朝阳店</span>
    </div>
    <div class="student-profile-metrics">
      <article>
        <span>本月课程</span><strong>{{ card.courseCount }}<small> 节</small></strong>
        <p>后台已排课</p>
      </article>
      <article>
        <span>待写记录</span><strong>{{ pendingRecords }}<small> 条</small></strong>
        <p>需要课后完成</p>
      </article>
    </div>
    <button
      class="student-membership-banner trainer-professional-banner"
      type="button"
      @click="emit('open', 'professional')"
    >
      <span><small>YUYUELIAN · COACH</small><strong>专业教学档案</strong></span>
      <span>查看资历 <PhCaretRight :size="18" /></span>
    </button>
    <nav class="student-profile-menu" aria-label="教练我的功能">
      <button v-for="item in menus" :key="item.page" type="button" @click="emit('open', item.page)">
        <span class="student-profile-menu-icon"><component :is="item.icon" :size="22" /></span>
        <span
          ><strong>{{ item.label }}</strong
          ><small>{{ item.description }}</small></span
        >
        <PhCaretRight :size="18" />
      </button>
    </nav>
  </section>
</template>
