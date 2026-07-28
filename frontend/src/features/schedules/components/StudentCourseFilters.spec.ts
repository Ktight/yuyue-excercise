import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import StudentCourseFilters, { type StudentCourseFilterValue } from './StudentCourseFilters.vue';

describe('StudentCourseFilters', () => {
  const value: StudentCourseFilterValue = {
    dateFrom: '2026-07-28',
    dateTo: '',
  };

  it('exposes contract-backed store, type and date filters', () => {
    const wrapper = mount(StudentCourseFilters, {
      props: {
        modelValue: value,
        stores: [{ id: 1, name: '门店 1' }],
      },
    });

    expect(wrapper.get('form').attributes('aria-label')).toBe('课程筛选');
    expect(wrapper.text()).toContain('私教');
    expect(wrapper.text()).toContain('小班课');
    expect(wrapper.text()).toContain('团课');
    expect(wrapper.findAll('input[type="date"]')).toHaveLength(2);
  });

  it('emits a complete filter value when a field changes', async () => {
    const wrapper = mount(StudentCourseFilters, {
      props: {
        modelValue: value,
        stores: [{ id: 3, name: '门店 3' }],
      },
    });

    await wrapper.find('select').setValue('3');

    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual([
      { dateFrom: '2026-07-28', dateTo: '', storeId: 3 },
    ]);
  });
});
