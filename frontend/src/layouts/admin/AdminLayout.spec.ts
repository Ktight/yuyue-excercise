import { mount } from '@vue/test-utils';
import { beforeEach, describe, expect, it } from 'vitest';
import { publishSession } from '@/shared/session';
import AdminLayout from './AdminLayout.vue';

describe('AdminLayout', () => {
  const global = {
    stubs: {
      RouterLink: { template: '<a><slot /></a>' },
      RouterView: { template: '<div data-test="router-view" />' },
      AccountActions: { template: '<div data-test="account-actions" />' },
    },
  };

  beforeEach(() => {
    publishSession({ name: '管理员', role: 'super_admin' });
  });

  it('renders brand name', () => {
    const wrapper = mount(AdminLayout, { global });
    expect(wrapper.text()).toContain('瑜悦练 · 平台总控');
    expect(wrapper.text()).toContain('平台运营中心');
  });

  it('renders a company-specific shell', () => {
    publishSession({ name: '公司管理员', role: 'company_admin' });
    const wrapper = mount(AdminLayout, { global });
    expect(wrapper.text()).toContain('瑜悦练 · 企业运营');
    expect(wrapper.text()).toContain('本公司视角');
  });

  it('renders a store-specific shell', () => {
    publishSession({ name: '店长', role: 'store_manager' });
    const wrapper = mount(AdminLayout, { global });
    expect(wrapper.text()).toContain('瑜悦练 · 门店工作台');
    expect(wrapper.text()).toContain('门店经营中心');
  });

  it('renders navigation items', () => {
    const wrapper = mount(AdminLayout, { global });
    expect(wrapper.text()).toContain('用户治理');
    expect(wrapper.text()).toContain('数据看板');
  });

  it('renders nested route outlet', () => {
    const wrapper = mount(AdminLayout, { global });
    expect(wrapper.find('[data-test="router-view"]').exists()).toBe(true);
  });

  it('renders header-extra slot', () => {
    const wrapper = mount(AdminLayout, {
      global,
      slots: { 'header-extra': '<span>用户头像</span>' },
    });
    expect(wrapper.html()).toContain('<span>用户头像</span>');
  });
});
