<script setup lang="ts">
import {
  PhCalendarBlank,
  PhCaretRight,
  PhChartLineUp,
  PhCheckCircle,
  PhClock,
  PhTarget,
} from '@phosphor-icons/vue';
import { computed, ref } from 'vue';
import MobileTopBar from '@mobile-ui/MobileTopBar.vue';
import { findOrFirst } from '@mobile-ui/collection';
import type { TrainerRecord, TrainerStudent } from '../../model';

const props = defineProps<{
  studentId: number;
  students: TrainerStudent[];
  records: TrainerRecord[];
}>();
const emit = defineEmits<{ back: []; openRecord: [record: TrainerRecord] }>();
const tabs = ['档案', '评估与规划', '课时', '训练记录'];
const tab = ref('档案');
const student = computed(() =>
  findOrFirst(props.students, (item) => item.id === props.studentId, 'STUDENT'),
);
const studentRecords = computed(() =>
  props.records.filter((record) => record.studentId === props.studentId),
);
const genderLabel = computed(() =>
  student.value.gender === 'male' ? '男' : student.value.gender === 'female' ? '女' : '未填写',
);
const birthDateLabel = computed(() => student.value.birthDate || '未填写');
const membershipLabel: Record<string, string> = {
  count: '次卡',
  month: '月卡',
  quarter: '季卡',
  year: '年卡',
  stored: '储值卡',
};
const latestAssessment = computed(() => student.value.recentAssessment ?? null);
</script>

<template>
  <MobileTopBar title="学员档案 · 训练师" @back="emit('back')" />
  <div class="app-scroll content-with-nav detail-screen">
    <section class="profile-summary">
      <img
        class="student-avatar student-avatar--lg"
        :src="student.account.avatarUrl"
        :alt="`${student.account.name}头像`"
      />
      <div>
        <strong>{{ student.account.name }}<span class="online-dot" /></strong>
        <p>{{ genderLabel }} · {{ student.age || '年龄未填写' }}{{ student.age ? '岁' : '' }}</p>
        <small
          >会员剩余 <em>{{ student.days }} 天</em></small
        >
      </div>
    </section>
    <div class="tabs student-detail-tabs">
      <button
        v-for="item in tabs"
        :key="item"
        type="button"
        :class="{ 'is-active': tab === item }"
        @click="tab = item"
      >
        {{ item }}
      </button>
    </div>

    <div v-if="tab === '档案'" class="detail-sections">
      <section>
        <h2>基本信息</h2>
        <dl>
          <div>
            <dt>姓名</dt>
            <dd>{{ student.account.name }}</dd>
          </div>
          <div>
            <dt>性别</dt>
            <dd>{{ genderLabel }}</dd>
          </div>
          <div>
            <dt>生日</dt>
            <dd>{{ birthDateLabel }}</dd>
          </div>
          <div>
            <dt>手机号</dt>
            <dd>{{ student.account.phone }}</dd>
          </div>
        </dl>
      </section>
      <section>
        <h2>会员信息</h2>
        <dl>
          <div>
            <dt>会员类型</dt>
            <dd>{{ membershipLabel[student.membershipType || ''] || '未填写' }}</dd>
          </div>
          <div>
            <dt>会员剩余</dt>
            <dd class="orange">{{ student.days }} 天</dd>
          </div>
          <div>
            <dt>到期日期</dt>
            <dd>{{ student.membershipExpiresOn || '未填写' }}</dd>
          </div>
        </dl>
      </section>
      <section>
        <h2>训练目标</h2>
        <p>{{ student.goal || '暂未填写训练目标。' }}</p>
      </section>
    </div>

    <div v-else-if="tab === '评估与规划'" class="assessment-plan">
      <section class="assessment-summary">
        <div>
          <PhChartLineUp :size="22" /><span>最近评估</span
          ><strong>{{ latestAssessment ? '已完成评估' : '暂无评估' }}</strong>
        </div>
        <small>{{ latestAssessment?.assessedAt || '等待录入' }}</small>
      </section>
      <section class="assessment-grid">
        <article>
          <span>柔韧性</span><strong>{{ latestAssessment?.flexibilityScore ?? '—' }}</strong
          ><small>{{ latestAssessment?.shoulder || '暂无肩部评估' }}</small>
        </article>
        <article>
          <span>核心力量</span><strong>{{ latestAssessment?.coreStrengthScore ?? '—' }}</strong
          ><small>{{ latestAssessment?.spine || '暂无脊柱评估' }}</small>
        </article>
        <article>
          <span>骨盆状态</span><strong>{{ latestAssessment ? '已记录' : '—' }}</strong
          ><small>{{ latestAssessment?.pelvis || '暂无骨盆评估' }}</small>
        </article>
      </section>
      <section class="plan-card">
        <div class="section-heading">
          <div>
            <small>当前训练方向</small><strong>{{ student.goal || '待制定' }}</strong>
          </div>
          <span>{{ studentRecords.length }} 条记录</span>
        </div>
        <ul>
          <li>
            <PhCheckCircle :size="17" weight="fill" /><span
              >已完成
              {{ studentRecords.filter((record) => record.tone === 'done').length }}
              条课堂记录</span
            >
          </li>
          <li>
            <PhTarget :size="17" /><span>{{ student.goal || '等待教练制定训练目标' }}</span>
          </li>
        </ul>
      </section>
      <section class="coach-observation">
        <small>教练观察</small>
        <p>{{ studentRecords[0]?.performance || '暂无已提交的教练观察。' }}</p>
      </section>
    </div>

    <div v-else-if="tab === '课时'" class="student-lesson-list">
      <article v-for="lesson in studentRecords" :key="lesson.id">
        <PhCalendarBlank :size="20" />
        <div>
          <small>{{ lesson.date }}</small
          ><strong>{{ lesson.theme || lesson.name }}</strong>
        </div>
        <span>{{ lesson.status }}</span>
      </article>
      <section v-if="!studentRecords.length" class="personal-media-empty">
        <strong>暂无课时数据</strong><span>完成课堂记录后会显示在这里。</span>
      </section>
    </div>

    <div v-else class="student-training-records">
      <section class="student-record-summary">
        <div>
          <span>可查看记录</span><strong>{{ studentRecords.length }}次</strong>
        </div>
        <div>
          <span>已完成</span
          ><strong>{{ studentRecords.filter((record) => record.tone === 'done').length }}次</strong>
        </div>
      </section>
      <button
        v-for="record in studentRecords"
        :key="record.id"
        type="button"
        @click="emit('openRecord', record)"
      >
        <PhCheckCircle :size="21" weight="fill" />
        <div>
          <small>{{ record.date }}</small>
          <strong>{{ record.theme || record.name }}</strong>
          <p>{{ record.performance || '本次课堂记录等待教练补充。' }}</p>
          <span><PhClock :size="13" />{{ record.status }}</span>
        </div>
        <PhCaretRight :size="17" />
      </button>
      <section v-if="!studentRecords.length" class="personal-media-empty">
        <strong>暂无可查看的训练记录</strong>
        <span>完成课堂记录后会自动归入该学员档案。</span>
      </section>
    </div>
  </div>
</template>
