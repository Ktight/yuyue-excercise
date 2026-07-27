import { mount } from '@vue/test-utils';
import { describe, expect, it, vi } from 'vitest';
import DemoAccountPicker from './DemoAccountPicker.vue';

describe('DemoAccountPicker', () => {
  it('exposes all five demo roles and submits the selected account', async () => {
    const onSelect = vi.fn().mockResolvedValue(undefined);
    const wrapper = mount(DemoAccountPicker, { props: { onSelect } });
    expect(wrapper.findAll('button')).toHaveLength(5);
    await wrapper.get('button.demo-accounts__item--trainer').trigger('click');
    expect(onSelect).toHaveBeenCalledWith('13800000002', '12345678');
  });
});
