import { flushPromises, mount } from '@vue/test-utils';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { UserDto } from '@/features/users/model';
import UserAccountStatusActions from './UserAccountStatusActions.vue';

const mocks = vi.hoisted(() => ({
  confirm: vi.fn(),
}));

vi.mock('@/app/components', async () => ({
  ...(await vi.importActual<typeof import('@/app/components')>('@/app/components')),
  confirmAction: mocks.confirm,
}));

const user: UserDto = {
  id: 7,
  name: '张教练',
  phone: '13800000002',
  role: 'trainer',
  avatar: null,
  companyId: 1,
  storeId: 1,
  isActive: true,
};

describe('UserAccountStatusActions', () => {
  beforeEach(() => {
    mocks.confirm.mockReset();
  });

  it('confirms and stops an active user without deleting history', async () => {
    const onToggle = vi.fn().mockResolvedValue(undefined);
    mocks.confirm.mockResolvedValue(true);
    const wrapper = mount(UserAccountStatusActions, {
      props: { user, onToggle },
    });

    expect(wrapper.text()).toContain('停用后将禁止登录');
    await wrapper.get('button').trigger('click');
    await flushPromises();

    expect(mocks.confirm).toHaveBeenCalledWith(
      expect.objectContaining({ title: '停用用户', danger: true }),
    );
    expect(onToggle).toHaveBeenCalledWith(false);
  });

  it('re-enables an inactive user', async () => {
    const onToggle = vi.fn().mockResolvedValue(undefined);
    mocks.confirm.mockResolvedValue(true);
    const wrapper = mount(UserAccountStatusActions, {
      props: { user: { ...user, isActive: false }, onToggle },
    });

    await wrapper.get('button').trigger('click');
    await flushPromises();

    expect(mocks.confirm).toHaveBeenCalledWith(
      expect.objectContaining({ title: '重新启用用户', danger: false }),
    );
    expect(onToggle).toHaveBeenCalledWith(true);
  });
});
