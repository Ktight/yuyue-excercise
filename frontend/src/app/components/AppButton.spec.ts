import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import AppButton from './AppButton.vue';

describe('AppButton', () => {
  it('shows a progress indicator and disables interaction while loading', () => {
    const wrapper = mount(AppButton, {
      props: { loading: true },
      slots: { default: '保存' },
    });

    expect(wrapper.attributes('aria-busy')).toBe('true');
    expect(wrapper.attributes('disabled')).toBeDefined();
    expect(wrapper.find('.app-button__spinner').exists()).toBe(true);
    expect(wrapper.text()).toContain('处理中');
    expect(wrapper.text()).not.toContain('保存');
  });
});
