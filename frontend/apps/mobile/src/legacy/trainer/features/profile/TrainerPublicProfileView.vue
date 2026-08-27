<script setup lang="ts">
import { PhArrowLeft, PhDotsThree, PhMapPin, PhShareNetwork } from '@phosphor-icons/vue';
import { ref } from 'vue';
import FeaturePendingBadge from '@mobile-ui/FeaturePendingBadge.vue';
import type { TrainerRecord } from '../../model';
import type { TrainerProfileCard } from './profile.types';

defineProps<{ card: TrainerProfileCard; records: TrainerRecord[] }>();
const emit = defineEmits<{ back: []; edit: []; openRecord: [id: number] }>();
const page = ref<InstanceType<typeof globalThis.HTMLElement> | null>(null);
const pullStart = ref<number | null>(null);
const pullDistance = ref(0);
const expanded = ref(false);
const scrollOffset = ref(0);
const scrollProgress = ref(0);
const menuOpen = ref(false);
const copied = ref(false);

function beginPull(event: globalThis.PointerEvent) {
  if ((page.value?.scrollTop ?? 0) > 0) return;
  scrollOffset.value = 0;
  scrollProgress.value = 0;
  pullStart.value = event.clientY;
}
function updatePull(event: globalThis.PointerEvent) {
  if (pullStart.value === null || expanded.value) return;
  pullDistance.value = Math.min(144, Math.max(0, event.clientY - pullStart.value));
}
function finishPull() {
  if (pullDistance.value >= 56) expanded.value = true;
  pullDistance.value = 0;
  pullStart.value = null;
}
async function share() {
  await globalThis.navigator.clipboard?.writeText('瑜悦练教练主页');
  copied.value = true;
  globalThis.setTimeout(() => (copied.value = false), 1600);
}
function handleScroll(event: globalThis.Event) {
  const target = event.currentTarget as InstanceType<typeof globalThis.HTMLElement>;
  if (expanded.value && target.scrollTop > 4) expanded.value = false;
  if (target.scrollTop > 6) {
    scrollOffset.value = 168;
    scrollProgress.value = 1;
  }
}
</script>

<template>
  <section
    ref="page"
    class="student-public-profile trainer-public-profile"
    :class="{ 'is-cover-expanded': expanded }"
    :style="{
      '--profile-cover-pull': `${pullDistance}px`,
      '--profile-cover-collapse': `${scrollOffset}px`,
      '--profile-cover-fade': String(scrollProgress),
    }"
    @scroll.passive="handleScroll"
    @pointerdown="beginPull"
    @pointermove="updatePull"
    @pointerup="finishPull"
    @pointercancel="finishPull"
  >
    <div class="student-profile-cover">
      <img :src="card.coverUrl" alt="" />
      <img
        v-if="scrollProgress > 0.78"
        class="student-profile-collapsed-avatar"
        :src="card.avatarUrl"
        alt=""
      />
      <button type="button" aria-label="返回" @click="emit('back')">
        <PhArrowLeft :size="24" />
      </button>
      <button type="button" aria-label="分享主页" @click="share">
        <PhShareNetwork :size="23" />
      </button>
      <button
        v-if="expanded"
        class="student-profile-cover-collapse"
        type="button"
        @click="expanded = false"
      >
        收起封面
      </button>
      <span v-else class="student-profile-cover-hint">下拉查看完整封面</span>
      <strong v-if="scrollProgress > 0.78" class="student-profile-collapsed-title">
        {{ card.nickname }}
      </strong>
    </div>
    <div class="student-public-body">
      <img class="student-public-avatar" :src="card.avatarUrl" alt="" />
      <div class="student-public-stats">
        <span
          ><strong>{{ card.studentCount }}</strong
          ><small>服务学员</small></span
        >
        <span
          ><strong>{{ card.courseCount }}</strong
          ><small>本月课程</small></span
        >
        <span
          ><strong>{{ card.praiseCount }}</strong
          ><small>收到好评</small></span
        >
      </div>
      <div class="student-public-title">
        <h1>{{ card.nickname }}</h1>
        <button type="button" @click="emit('edit')">编辑主页</button>
        <button type="button" aria-label="更多" @click="menuOpen = !menuOpen">
          <PhDotsThree :size="24" weight="bold" />
        </button>
      </div>
      <div v-if="menuOpen" class="student-profile-popover">
        <button type="button" @click="share">复制主页信息</button>
        <button type="button" @click="emit('edit')">编辑展示内容</button>
      </div>
      <p class="student-public-bio">{{ card.bio }}</p>
      <p class="student-public-city"><PhMapPin :size="16" /> {{ card.city }}</p>
      <div v-if="card.showAchievements" class="student-profile-badges">
        <span>全职瑜伽教练</span><span>肩颈理疗</span><span>团课与私教</span>
      </div>
      <article v-if="card.showData" class="student-profile-chart-card">
        <div>
          <span>教学数据</span><strong>{{ card.courseCount }}<small> 节</small></strong>
          <p>本月完成</p>
        </div>
        <div class="trainer-profile-data-bars" aria-label="本月教学趋势">
          <i
            v-for="height in [28, 44, 36, 60, 48, 68, 54]"
            :key="height"
            :style="{ height: `${height}%` }"
          />
        </div>
      </article>
      <div class="student-public-tabs">
        <button class="is-active" type="button">教学动态</button
        ><button type="button" disabled title="教练资质接口尚未交付">
          资质 <FeaturePendingBadge /></button
        ><button type="button" disabled title="教练评价接口尚未交付">
          评价 <FeaturePendingBadge />
        </button>
      </div>
      <div class="student-public-records">
        <button
          v-for="record in records"
          :key="record.id"
          type="button"
          @click="emit('openRecord', record.id)"
        >
          <strong>{{ record.name }}</strong
          ><span>{{ record.date }} · {{ record.status }}</span>
        </button>
      </div>
    </div>
    <p v-if="copied" class="student-profile-toast">主页信息已复制</p>
  </section>
</template>
