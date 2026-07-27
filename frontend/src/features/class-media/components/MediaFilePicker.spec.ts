import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import MediaFilePicker from './MediaFilePicker.vue';

describe('MediaFilePicker', () => {
  it('emits all selected files and resets the native input', async () => {
    const wrapper = mount(MediaFilePicker);
    const input = wrapper.get('input[type="file"]');
    const files = [
      new File(['image'], 'pose.jpg', { type: 'image/jpeg' }),
      new File(['video'], 'lesson.mp4', { type: 'video/mp4' }),
    ];
    Object.defineProperty(input.element, 'files', { value: files });

    await input.trigger('change');

    expect(wrapper.emitted('select')).toEqual([[files]]);
    expect((input.element as HTMLInputElement).value).toBe('');
  });

  it('disables file selection while an upload is active', () => {
    const wrapper = mount(MediaFilePicker, { props: { disabled: true } });
    expect(wrapper.get('input[type="file"]').attributes('disabled')).toBeDefined();
  });
});
