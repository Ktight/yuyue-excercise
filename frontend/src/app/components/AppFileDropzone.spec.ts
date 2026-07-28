import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import AppFileDropzone from './AppFileDropzone.vue';

describe('AppFileDropzone', () => {
  it('emits selected files without interpreting business rules', async () => {
    const wrapper = mount(AppFileDropzone);
    const input = wrapper.get('input[type="file"]');
    const files = [new File(['content'], 'sample.bin')];
    Object.defineProperty(input.element, 'files', { value: files });
    await input.trigger('change');
    expect(wrapper.emitted('select')).toEqual([[files]]);
  });

  it('supports single-file and disabled modes', () => {
    const wrapper = mount(AppFileDropzone, {
      props: { multiple: false, disabled: true },
    });
    const input = wrapper.get('input');
    expect(input.attributes('multiple')).toBeUndefined();
    expect(input.attributes('disabled')).toBeDefined();
  });
});
