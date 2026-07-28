import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import BatchOperationResult from './BatchOperationResult.vue';

describe('BatchOperationResult', () => {
  it('emits only retryable domain keys', async () => {
    const wrapper = mount(BatchOperationResult, {
      props: {
        total: 3,
        succeeded: 1,
        failures: [
          { key: 'a', label: '学员 A', code: 'CONFLICT', message: '记录已存在', retryable: false },
          { key: 'b', label: '学员 B', code: 'TEMPORARY', message: '服务繁忙', retryable: true },
        ],
      },
    });
    await wrapper.get('button').trigger('click');
    expect(wrapper.emitted('retry')).toEqual([[['b']]]);
  });
});
