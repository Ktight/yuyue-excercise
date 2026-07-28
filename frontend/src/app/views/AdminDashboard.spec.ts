import { mount } from '@vue/test-utils';
import { beforeEach, describe, expect, it } from 'vitest';
import { publishSession } from '@/shared/session';
import AdminDashboard from './AdminDashboard.vue';

describe('AdminDashboard', () => {
  const global = {
    stubs: {
      RouterLink: { template: '<a><slot /></a>' },
    },
  };

  beforeEach(() => {
    publishSession(null);
  });

  it.each([
    ['super_admin', '平台总控台', '公司管理'],
    ['company_admin', '企业运营台', '团队管理'],
    ['store_manager', '今日门店工作台', '今日排课'],
  ])('renders role-specific content for %s', (role, title, shortcut) => {
    publishSession({ name: '演示用户', role });
    const wrapper = mount(AdminDashboard, { global });

    expect(wrapper.text()).toContain(title);
    expect(wrapper.text()).toContain(shortcut);
  });
});
