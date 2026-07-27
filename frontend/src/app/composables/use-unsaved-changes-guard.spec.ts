import { defineComponent, h, reactive } from 'vue';
import { mount } from '@vue/test-utils';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { useUnsavedChangesGuard } from './use-unsaved-changes-guard';

const mocks = vi.hoisted(() => ({
  leaveGuard: undefined as undefined | ((to: { fullPath: string }) => boolean | Promise<boolean>),
  confirm: vi.fn(),
  push: vi.fn(),
}));

vi.mock('vue-router', () => ({
  onBeforeRouteLeave: (guard: (to: { fullPath: string }) => boolean | Promise<boolean>) => {
    mocks.leaveGuard = guard;
  },
  useRouter: () => ({ push: mocks.push }),
}));

vi.mock('../components/confirm.service', () => ({
  confirmAction: mocks.confirm,
}));

let form: { name: string };
let protection: ReturnType<typeof useUnsavedChangesGuard>;

const TestHarness = defineComponent({
  setup() {
    form = reactive({ name: '' });
    protection = useUnsavedChangesGuard({ source: () => form });
    return () => h('div');
  },
});

describe('useUnsavedChangesGuard', () => {
  beforeEach(() => {
    mocks.leaveGuard = undefined;
    mocks.confirm.mockReset();
    mocks.push.mockReset();
  });

  it('allows clean navigation and confirms dirty navigation', async () => {
    const wrapper = mount(TestHarness);

    expect(await mocks.leaveGuard?.({ fullPath: '/clean' })).toBe(true);
    form.name = 'new name';
    mocks.confirm.mockResolvedValueOnce(false);
    expect(await mocks.leaveGuard?.({ fullPath: '/other' })).toBe(false);
    expect(mocks.confirm).toHaveBeenCalledWith(expect.objectContaining({ danger: true }));

    wrapper.unmount();
  });

  it('defers navigation during a save and replays it only after success', async () => {
    const wrapper = mount(TestHarness);
    form.name = 'saved name';

    await protection.runGuardedSubmit(async () => {
      expect(protection.dirty.value).toBe(true);
      expect(await mocks.leaveGuard?.({ fullPath: '/saved' })).toBe(false);
    });

    expect(protection.dirty.value).toBe(false);
    expect(mocks.confirm).not.toHaveBeenCalled();
    expect(mocks.push).toHaveBeenCalledWith('/saved');
    wrapper.unmount();
  });

  it('keeps failed submissions dirty and cancels deferred navigation', async () => {
    const wrapper = mount(TestHarness);
    form.name = 'unsaved name';

    await expect(
      protection.runGuardedSubmit(async () => {
        expect(await mocks.leaveGuard?.({ fullPath: '/must-not-leave' })).toBe(false);
        throw new Error('save failed');
      }),
    ).rejects.toThrow('save failed');
    expect(protection.dirty.value).toBe(true);
    expect(mocks.push).not.toHaveBeenCalled();
    wrapper.unmount();
  });
});
