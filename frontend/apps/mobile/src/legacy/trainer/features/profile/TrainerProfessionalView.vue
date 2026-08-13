<script setup lang="ts">
import {
  PhArrowLeft,
  PhCertificate,
  PhCheckCircle,
  PhIdentificationCard,
} from '@phosphor-icons/vue';
import type { TrainerProfileCard } from './profile.types';
defineProps<{ card: TrainerProfileCard }>();
defineEmits<{ back: [] }>();
</script>

<template>
  <section class="student-profile-subpage">
    <header class="student-profile-page-header">
      <button type="button" aria-label="返回" @click="$emit('back')">
        <PhArrowLeft :size="24" />
      </button>
      <h1>专业档案</h1>
      <span />
    </header>
    <article class="student-membership-card trainer-professional-card">
      <PhIdentificationCard :size="34" weight="duotone" /><small>YUYUELIAN COACH</small>
      <h2>{{ card.nickname }}</h2>
      <p>全职瑜伽教练 · 朝阳店</p>
      <strong>{{ card.courseCount }} <small>节本月课程</small></strong>
    </article>
    <div class="student-benefits-list">
      <h3><PhCertificate :size="22" /> 教学资历</h3>
      <p><PhCheckCircle :size="20" weight="fill" /> 瑜悦练内部教学认证</p>
      <p><PhCheckCircle :size="20" weight="fill" /> 哈他瑜伽与肩颈理疗方向</p>
      <p><PhCheckCircle :size="20" weight="fill" /> 团课、私教与课后跟进</p>
      <p><PhCheckCircle :size="20" weight="fill" /> 当前账号状态正常</p>
    </div>
    <p class="student-profile-local-note">
      认证与门店任职信息以后台管理资料为准，教练端不提供自行修改入口。
    </p>
  </section>
</template>
