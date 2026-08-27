<script setup lang="ts">
import { PhFunnel, PhMagnifyingGlass } from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import type { TrainerStudent } from '../../model';

const props = defineProps<{ students: TrainerStudent[] }>();
const emit = defineEmits<{ back: []; open: [id: number] }>();
const query = ref('');
const activeFilter = ref('全部');
const filters = ['全部', '正常', '关注', '即将到期', '已到期'];

function studentTags(student: TrainerStudent): string[] {
  const membership = student.days <= 0 ? '已到期' : student.days <= 14 ? '即将到期' : '会员有效';
  const focus = student.goal.split('·')[0]?.trim();
  return [
    '我的学员',
    membership,
    ...(student.needsAttention ? ['重点关注'] : []),
    ...(focus ? [focus] : []),
  ];
}

const visibleStudents = computed(() =>
  props.students.filter((student) => {
    const keyword = query.value.trim();
    const matchesQuery =
      !keyword || student.account.name.includes(keyword) || student.account.phone.includes(keyword);
    const matchesFilter =
      activeFilter.value === '全部' ||
      (activeFilter.value === '正常' && student.days > 14 && !student.needsAttention) ||
      (activeFilter.value === '关注' && student.needsAttention) ||
      (activeFilter.value === '即将到期' && student.days > 0 && student.days <= 14) ||
      (activeFilter.value === '已到期' && student.days <= 0);
    return matchesQuery && matchesFilter;
  }),
);

function resetFilters() {
  query.value = '';
  activeFilter.value = '全部';
}
</script>

<template>
  <MobileTopBar title="学员管理 · 训练师" @back="emit('back')" />
  <div class="app-scroll content-with-nav">
    <div class="search-row">
      <PhMagnifyingGlass :size="19" />
      <input v-model="query" aria-label="搜索学员" placeholder="搜索学员姓名或手机号" />
      <button type="button" @click="resetFilters"><PhFunnel :size="19" />重置</button>
    </div>
    <div class="chips">
      <button
        v-for="item in filters"
        :key="item"
        type="button"
        :class="{ 'is-active': activeFilter === item }"
        @click="activeFilter = item"
      >
        {{ item }}
      </button>
    </div>
    <p class="filter-result-note">{{ activeFilter }} · 找到 {{ visibleStudents.length }} 位学员</p>
    <div class="student-list">
      <button
        v-for="student in visibleStudents"
        :key="student.id"
        class="student-row"
        type="button"
        @click="emit('open', student.id)"
      >
        <span :class="`status-dot status-dot--${student.tone}`" />
        <img
          class="student-avatar student-avatar--md"
          :src="student.account.avatarUrl"
          :alt="`${student.account.name}头像`"
        />
        <span class="student-copy">
          <strong>{{ student.account.name }}</strong>
          <small>{{ student.goal }}</small>
          <span class="student-filter-tags">
            <em v-for="tag in studentTags(student)" :key="tag">{{ tag }}</em>
          </span>
        </span>
        <span class="student-expiry">
          <small>会员剩余</small><strong>{{ student.days }}天</strong
          ><em>最近一次 5月{{ 10 + student.id }}日</em>
        </span>
      </button>
    </div>
    <section v-if="!visibleStudents.length" class="mobile-empty-state">
      <strong>没有匹配的学员</strong><span>可以切换状态或清除搜索条件。</span>
    </section>
  </div>
</template>
