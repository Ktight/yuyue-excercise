<script setup lang="ts">
import { computed, ref } from 'vue';

export interface StudentCourseFilterValue {
  storeId?: number;
  courseType?: 'private' | 'small_group' | 'group';
  dateFrom: string;
  dateTo: string;
}

export interface StudentCourseStoreOption {
  id: number;
  name: string;
}

const props = defineProps<{
  modelValue: StudentCourseFilterValue;
  stores: StudentCourseStoreOption[];
  disabled?: boolean;
}>();

const emit = defineEmits<{
  'update:modelValue': [StudentCourseFilterValue];
  submit: [];
  reset: [];
}>();

const mobileOpen = ref(false);
const activeFilterCount = computed(
  () => Number(Boolean(props.modelValue.storeId)) + Number(Boolean(props.modelValue.courseType)),
);

function update(patch: Partial<StudentCourseFilterValue>) {
  emit('update:modelValue', { ...props.modelValue, ...patch });
}

function submit() {
  emit('submit');
  mobileOpen.value = false;
}

function reset() {
  emit('reset');
  mobileOpen.value = false;
}
</script>

<template>
  <button
    type="button"
    class="filters-toggle"
    :aria-expanded="mobileOpen"
    aria-controls="student-course-filters"
    @click="mobileOpen = !mobileOpen"
  >
    <span>筛选课程</span>
    <small v-if="activeFilterCount">{{ activeFilterCount }} 项条件</small>
    <span aria-hidden="true">{{ mobileOpen ? '收起' : '展开' }}</span>
  </button>
  <form
    id="student-course-filters"
    class="filters"
    :class="{ 'is-mobile-open': mobileOpen }"
    aria-label="课程筛选"
    @submit.prevent="submit"
  >
    <label>
      门店
      <select
        :value="modelValue.storeId ?? ''"
        :disabled="disabled"
        @change="
          update({ storeId: Number(($event.target as HTMLSelectElement).value) || undefined })
        "
      >
        <option value="">全部门店</option>
        <option v-for="store in stores" :key="store.id" :value="store.id">{{ store.name }}</option>
      </select>
    </label>
    <label>
      课程类型
      <select
        :value="modelValue.courseType ?? ''"
        :disabled="disabled"
        @change="
          update({
            courseType:
              (($event.target as HTMLSelectElement).value as
                StudentCourseFilterValue['courseType'] | '') || undefined,
          })
        "
      >
        <option value="">全部类型</option>
        <option value="private">私教</option>
        <option value="small_group">小班课</option>
        <option value="group">团课</option>
      </select>
    </label>
    <label>
      开始日期
      <input
        type="date"
        :value="modelValue.dateFrom"
        :disabled="disabled"
        @input="update({ dateFrom: ($event.target as HTMLInputElement).value })"
      />
    </label>
    <label>
      结束日期
      <input
        type="date"
        :value="modelValue.dateTo"
        :min="modelValue.dateFrom"
        :disabled="disabled"
        @input="update({ dateTo: ($event.target as HTMLInputElement).value })"
      />
    </label>
    <div class="filters__actions">
      <button :disabled="disabled">查询课程</button>
      <button type="button" class="secondary" :disabled="disabled" @click="reset">重置</button>
    </div>
  </form>
</template>

<style scoped>
.filters {
  display: grid;
  grid-template-columns: repeat(4, minmax(140px, 1fr)) auto;
  gap: var(--space-3);
  align-items: end;
  padding: var(--space-4);
  margin-bottom: var(--space-5);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-card);
}
label {
  display: grid;
  gap: var(--space-1);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}
select,
input,
button {
  min-height: var(--mobile-control-height);
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-input);
}
button {
  color: var(--color-text-inverse);
  background: var(--color-brand);
}
.secondary {
  color: var(--color-text-primary);
  background: var(--color-surface);
}
.filters__actions {
  display: flex;
  gap: var(--space-2);
}
.filters-toggle {
  display: none;
}
@media (max-width: 900px) {
  .filters {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 640px) {
  .filters-toggle {
    display: grid;
    grid-template-columns: 1fr auto auto;
    gap: var(--space-2);
    align-items: center;
    width: calc(100% - var(--space-8));
    min-height: var(--mobile-control-height);
    padding: var(--space-2) var(--space-3);
    margin: 0 var(--space-4) var(--space-3);
    color: var(--mobile-text);
    text-align: left;
    background: var(--mobile-surface);
    border: 1px solid var(--mobile-border);
    border-radius: var(--radius-input);
  }
  .filters-toggle small {
    color: var(--color-brand);
  }
  .filters-toggle + .filters:not(.is-mobile-open) {
    display: none;
  }
  .filters {
    grid-template-columns: 1fr;
    margin: 0 var(--space-4) var(--space-4);
  }
  .filters.is-mobile-open {
    display: grid;
  }
  .filters__actions {
    width: 100%;
  }
  .filters__actions button {
    flex: 1;
    white-space: nowrap;
  }
}
</style>
