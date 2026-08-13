<script setup lang="ts">
import { PhArrowLeft, PhCheckCircle, PhMedal } from '@phosphor-icons/vue';
import type { StudentMobileProfile } from '@api-adapter';
defineProps<{ profile: StudentMobileProfile | null }>();
defineEmits<{ back: [] }>();
</script>

<template>
  <section class="student-profile-subpage">
    <header class="student-profile-page-header">
      <button type="button" aria-label="返回" @click="$emit('back')">
        <PhArrowLeft :size="24" />
      </button>
      <h1>会员权益</h1>
      <span />
    </header>
    <article class="student-membership-card">
      <PhMedal :size="32" weight="duotone" />
      <small>YUYUELIAN MEMBER</small>
      <h2>{{ profile?.membership?.typeLabel || '练习会员' }}</h2>
      <p>{{ profile?.membership?.status || '当前为体验状态' }}</p>
      <strong>{{ profile?.membership?.remainingSessions ?? 0 }} <small>节剩余课次</small></strong>
      <span v-if="profile?.membership?.expiresAt">有效期至 {{ profile.membership.expiresAt }}</span>
    </article>
    <div class="student-benefits-list">
      <h3>当前权益</h3>
      <p><PhCheckCircle :size="20" weight="fill" /> 预约门店开放课程</p>
      <p><PhCheckCircle :size="20" weight="fill" /> 查看个人训练档案与反馈</p>
      <p><PhCheckCircle :size="20" weight="fill" /> 上传训练图片与视频</p>
      <p><PhCheckCircle :size="20" weight="fill" /> 接收教练课程提醒</p>
    </div>
    <p class="student-profile-local-note">
      续费与课次购买由所属门店办理，前端不展示未经后端契约支持的支付入口。
    </p>
  </section>
</template>
