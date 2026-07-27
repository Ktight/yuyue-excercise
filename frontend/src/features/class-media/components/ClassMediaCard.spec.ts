import { mount } from '@vue/test-utils';
import { describe, expect, it } from 'vitest';
import ClassMediaCard from './ClassMediaCard.vue';

const video = {
  id: 7,
  classRecordId: 3,
  mediaType: 'video' as const,
  fileUrl: 'https://cdn.example.com/lesson.mp4',
  thumbnailUrl: 'https://cdn.example.com/lesson.jpg',
  caption: '动作复盘',
  sortOrder: 1,
};

describe('ClassMediaCard', () => {
  it('renders videos inline instead of exposing only an external link', () => {
    const wrapper = mount(ClassMediaCard, { props: { item: video } });
    expect(wrapper.get('video').attributes('controls')).toBeDefined();
    expect(wrapper.text()).toContain('动作复盘');
  });

  it('emits normalized edit values', async () => {
    const wrapper = mount(ClassMediaCard, { props: { item: video } });
    await wrapper.get('button').trigger('click');
    await wrapper.get('input:not([type])').setValue('  修正后的说明  ');
    await wrapper.get('input[type="number"]').setValue('-2');
    await wrapper.get('form').trigger('submit');
    expect(wrapper.emitted('save')).toEqual([[7, { caption: '修正后的说明', sortOrder: 0 }]]);
  });

  it('does not show management actions in readonly mode', () => {
    const wrapper = mount(ClassMediaCard, { props: { item: video, readonly: true } });
    expect(wrapper.findAll('button')).toHaveLength(0);
  });
});
