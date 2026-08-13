<script setup lang="ts">
import { PhCaretRight, PhGearSix, PhImages, PhMedal, PhPlayCircle } from '@phosphor-icons/vue';
import type { StudentMobileProfile } from '@api-adapter';
import type { StudentProfileCard, StudentProfilePage } from './profile.types';

defineProps<{
  card: StudentProfileCard;
  profile: StudentMobileProfile | null;
  courseCount: number;
  activityCount: number;
  totalMinutes: number;
}>();

const emit = defineEmits<{
  open: [page: StudentProfilePage];
}>();

const menus: Array<{
  page: StudentProfilePage;
  label: string;
  description: string;
  icon: typeof PhImages;
}> = [
  { page: 'activity', label: '我的动态', description: '训练记录与影像', icon: PhImages },
  { page: 'courses', label: '我的课程', description: '预约与历史课程', icon: PhPlayCircle },
  { page: 'membership', label: '会员权益', description: '课次与专属服务', icon: PhMedal },
  { page: 'settings', label: '通用设置', description: '账号、安全与偏好', icon: PhGearSix },
];
</script>

<template>
  <section class="student-profile-overview">
    <button class="student-profile-identity" type="button" @click="emit('open', 'public')">
      <img class="student-profile-avatar" :src="card.avatarUrl" alt="" />
      <span class="student-profile-identity-copy">
        <strong>{{ card.nickname }}</strong>
        <span>{{ card.bio }}</span>
        <small
          >{{ card.followingCount }} 关注 · {{ card.followerCount }} 粉丝 ·
          {{ card.encouragementCount }} 次鼓励</small
        >
      </span>
      <PhCaretRight :size="20" weight="bold" aria-hidden="true" />
    </button>

    <div class="student-profile-badges" aria-label="个人成就">
      <span>练习 {{ activityCount }} 次</span>
      <span>累计 {{ totalMinutes }} 分钟</span>
      <span>加入于 {{ profile?.joinedAt || '2026' }}</span>
    </div>

    <div class="student-profile-metrics">
      <article>
        <span>我的数据</span>
        <strong>{{ totalMinutes }}<small> 分钟</small></strong>
        <p>累计训练</p>
      </article>
      <article>
        <span>课程进度</span>
        <strong>{{ courseCount }}<small> 节</small></strong>
        <p>已加入课程</p>
      </article>
    </div>

    <button class="student-membership-banner" type="button" @click="emit('open', 'membership')">
      <span>
        <small>瑜悦练 · MEMBER</small>
        <strong>{{ profile?.membership?.typeLabel || '练习会员' }}</strong>
      </span>
      <span>
        {{ profile?.membership?.remainingSessions ?? 0 }} 节可用
        <PhCaretRight :size="18" aria-hidden="true" />
      </span>
    </button>

    <nav class="student-profile-menu" aria-label="我的功能">
      <button v-for="item in menus" :key="item.page" type="button" @click="emit('open', item.page)">
        <span class="student-profile-menu-icon"><component :is="item.icon" :size="22" /></span>
        <span>
          <strong>{{ item.label }}</strong>
          <small>{{ item.description }}</small>
        </span>
        <PhCaretRight :size="18" aria-hidden="true" />
      </button>
    </nav>
  </section>
</template>
