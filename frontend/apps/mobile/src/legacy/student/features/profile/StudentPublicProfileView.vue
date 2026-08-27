<script setup lang="ts">
import { PhArrowLeft, PhDotsThree, PhMapPin, PhShareNetwork } from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
import FeaturePendingBadge from '@mobile-ui/FeaturePendingBadge.vue';
import type { TrainingRecord } from '../../model';
import type { StudentProfileCard } from './profile.types';

const props = defineProps<{
  card: StudentProfileCard;
  records: TrainingRecord[];
  totalMinutes: number;
}>();

const emit = defineEmits<{
  back: [];
  edit: [];
  openRecord: [id: number];
}>();

type Filter = 'all' | 'video' | 'image';
const filter = ref<Filter>('all');
const menuOpen = ref(false);
const copied = ref(false);
const profilePage = ref<InstanceType<typeof globalThis.HTMLElement> | null>(null);
const pullStart = ref<number | null>(null);
const pullDistance = ref(0);
const coverExpanded = ref(false);
const scrollOffset = ref(0);
const scrollProgress = ref(0);
const filteredRecords = computed(() => {
  const selected = filter.value;
  return selected === 'all'
    ? props.records
    : props.records.filter((record) => record.mediaKinds.includes(selected));
});

async function shareProfile() {
  const text = `${props.card.nickname}的瑜悦练主页`;
  try {
    await globalThis.navigator.clipboard?.writeText(text);
  } finally {
    copied.value = true;
    globalThis.setTimeout(() => (copied.value = false), 1600);
  }
}

function beginPull(event: globalThis.PointerEvent) {
  if ((profilePage.value?.scrollTop ?? 0) > 0) return;
  scrollOffset.value = 0;
  scrollProgress.value = 0;
  pullStart.value = event.clientY;
}

function updatePull(event: globalThis.PointerEvent) {
  if (pullStart.value === null || coverExpanded.value) return;
  pullDistance.value = Math.min(144, Math.max(0, event.clientY - pullStart.value));
}

function finishPull() {
  if (pullDistance.value >= 56) coverExpanded.value = true;
  pullDistance.value = 0;
  pullStart.value = null;
}

function collapseCover() {
  coverExpanded.value = false;
}

function handleScroll(event: globalThis.Event) {
  const target = event.currentTarget as InstanceType<typeof globalThis.HTMLElement>;
  if (coverExpanded.value && target.scrollTop > 4) coverExpanded.value = false;
  if (target.scrollTop > 6) {
    scrollOffset.value = 168;
    scrollProgress.value = 1;
  }
}
</script>

<template>
  <section
    ref="profilePage"
    class="student-public-profile"
    :class="{ 'is-cover-expanded': coverExpanded }"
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
      <button type="button" aria-label="分享主页" @click="shareProfile">
        <PhShareNetwork :size="23" />
      </button>
      <button
        v-if="coverExpanded"
        class="student-profile-cover-collapse"
        type="button"
        @click="collapseCover"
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
          ><strong>{{ card.followingCount }}</strong
          ><small>关注</small></span
        >
        <span
          ><strong>{{ card.followerCount }}</strong
          ><small>粉丝</small></span
        >
        <span
          ><strong>{{ card.encouragementCount }}</strong
          ><small>收到鼓励</small></span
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
        <button type="button" @click="shareProfile">复制主页信息</button>
        <button type="button" @click="emit('edit')">编辑展示内容</button>
      </div>
      <p class="student-public-bio">{{ card.bio }}</p>
      <p class="student-public-city"><PhMapPin :size="16" /> {{ card.city }}</p>
      <div v-if="card.showAchievements" class="student-profile-badges">
        <span>连续练习 6 天</span><span>完成 {{ records.length }} 次</span><span>瑜悦练学员</span>
      </div>

      <article v-if="card.showData" class="student-profile-chart-card">
        <div>
          <span>总运动数据</span>
          <strong>{{ totalMinutes }}<small> 分钟</small></strong>
          <p>近 12 个月</p>
        </div>
        <svg viewBox="0 0 160 72" role="img" aria-label="近十二个月运动趋势">
          <polyline points="4,62 24,60 42,32 58,46 76,18 94,50 112,58 132,57 156,61" />
          <circle
            v-for="(point, index) in [
              [4, 62],
              [24, 60],
              [42, 32],
              [58, 46],
              [76, 18],
              [94, 50],
              [112, 58],
              [132, 57],
              [156, 61],
            ]"
            :key="index"
            :cx="point[0]"
            :cy="point[1]"
            r="3"
          />
        </svg>
      </article>

      <div class="student-public-tabs">
        <button class="is-active" type="button">动态</button>
        <button type="button" disabled title="相册尚未进入当前正式接口范围">
          相册 <FeaturePendingBadge />
        </button>
        <button type="button" disabled title="练习圈尚未进入当前正式接口范围">
          练习圈 <FeaturePendingBadge />
        </button>
      </div>
      <div class="student-public-filters">
        <button :class="{ 'is-active': filter === 'all' }" type="button" @click="filter = 'all'">
          全部 {{ records.length }}
        </button>
        <button
          :class="{ 'is-active': filter === 'video' }"
          type="button"
          @click="filter = 'video'"
        >
          视频
        </button>
        <button
          :class="{ 'is-active': filter === 'image' }"
          type="button"
          @click="filter = 'image'"
        >
          图片
        </button>
      </div>
      <div v-if="filteredRecords.length" class="student-public-records">
        <button
          v-for="record in filteredRecords"
          :key="record.id"
          type="button"
          @click="emit('openRecord', record.id)"
        >
          <strong>{{ record.name }}</strong
          ><span>{{ record.date }} · {{ record.duration }} 分钟</span>
        </button>
      </div>
      <p v-else class="student-profile-empty">当前筛选下还没有训练动态</p>
    </div>
    <p v-if="copied" class="student-profile-toast" role="status">主页信息已复制</p>
  </section>
</template>
