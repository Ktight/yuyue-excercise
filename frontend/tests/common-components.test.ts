import { mount } from '@vue/test-utils'
import Vant from 'vant'
import { describe, expect, it } from 'vitest'

import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ImageUploader from '@/components/common/ImageUploader.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import WeeklyBusinessHoursEditor from '@/components/domain/WeeklyBusinessHoursEditor.vue'
import { emptyWeeklyBusinessHours } from '@/api/modules/companies'

const global = { plugins: [Vant] }

describe('common interface states', () => {
  it('only renders the loading state while show is true', async () => {
    const wrapper = mount(LoadingSpinner, { props: { show: false, text: '正在加载课程' }, global })
    expect(wrapper.text()).not.toContain('正在加载课程')
    await wrapper.setProps({ show: true })
    expect(wrapper.text()).toContain('正在加载课程')
  })

  it('renders an actionable empty state', async () => {
    const wrapper = mount(EmptyState, {
      props: { title: '暂无课程', description: '先创建一个课程模板', actionText: '创建课程' }, global,
    })
    await wrapper.get('button').trigger('click')
    expect(wrapper.text()).toContain('暂无课程')
    expect(wrapper.emitted('action')).toHaveLength(1)
  })

  it('requires an explicit confirmation before emitting the destructive action', async () => {
    const wrapper = mount(ConfirmDialog, {
      props: { modelValue: true, title: '取消场次', message: '此操作会取消全部预约。' }, global,
    })
    expect(wrapper.text()).toContain('此操作会取消全部预约。')
    await wrapper.get('[data-testid="confirm-action"]').trigger('click')
    expect(wrapper.emitted('confirm')).toHaveLength(1)
    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual([false])
  })

  it('accepts images and emits the selected files', async () => {
    const wrapper = mount(ImageUploader, { props: { maxCount: 2 }, global })
    const input = wrapper.get('input[type="file"]')
    const file = new File(['image'], 'pose.jpg', { type: 'image/jpeg' })
    Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
    await input.trigger('change')

    expect(input.attributes('accept')).toBe('image/*')
    expect(wrapper.emitted('select')?.[0]).toEqual([[file]])
  })

  it('emits structured non-overlapping weekly business hours', async () => {
    const wrapper = mount(WeeklyBusinessHoursEditor, { props: { modelValue: emptyWeeklyBusinessHours() } })
    const monday = wrapper.get('[data-day="mon"]')
    await monday.get('.add-interval').trigger('click')
    let inputs = monday.findAll('input[type="time"]')
    await inputs[0].setValue('09:00')
    await inputs[1].setValue('12:00')
    await monday.get('.add-interval').trigger('click')
    inputs = monday.findAll('input[type="time"]')
    await inputs[2].setValue('13:00')
    await inputs[3].setValue('18:00')
    expect(wrapper.emitted('update:modelValue')?.at(-1)?.[0]).toMatchObject({
      mon: [{ start: '09:00', end: '12:00' }, { start: '13:00', end: '18:00' }],
    })
    await inputs[2].setValue('11:00')
    expect(wrapper.text()).toContain('不能重叠')
  })
})
