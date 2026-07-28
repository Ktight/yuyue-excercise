import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import ReportDeliveryPanel from './ReportDeliveryPanel.vue';

describe('ReportDeliveryPanel', () => {
  it('keeps unavailable server capabilities disabled without inventing delivery results', async () => {
    const wrapper = mount(ReportDeliveryPanel);
    const buttons = wrapper.findAll('button');
    expect(buttons[0]?.attributes('disabled')).toBeUndefined();
    expect(buttons[1]?.attributes('disabled')).toBeDefined();
    expect(buttons[2]?.attributes('disabled')).toBeDefined();
    await buttons[0]?.trigger('click');
    expect(wrapper.emitted('print')).toHaveLength(1);
    expect(wrapper.emitted('export')).toBeUndefined();
    expect(wrapper.emitted('share')).toBeUndefined();
  });
});
