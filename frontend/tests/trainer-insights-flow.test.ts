import { flushPromises, mount } from '@vue/test-utils'
import type { AxiosError } from 'axios'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { nextTick } from 'vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { UserRole } from '@/api/modules/auth'
import { dashboardApi, type DashboardParams, type TrainerDashboard } from '@/api/modules/dashboard'
import { useAuthStore } from '@/stores/auth'
import TrainerInsights from '@/views/trainer/TrainerInsights.vue'

vi.mock('@/api/modules/dashboard', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/dashboard')>()
  return { ...actual, dashboardApi: { get: vi.fn() } }
})

const trainerId = '7'
const companyId = '1'
const dashboard = (overrides: Partial<TrainerDashboard> = {}): TrainerDashboard => ({
  kind: 'trainer',
  role: 'trainer',
  scope: { type: 'trainer', trainer_id: trainerId, company_id: companyId },
  period: { start_date: '2026-08-01', end_date: '2026-08-27' },
  summary: { course_count: 2, service_student_count: 3, responsible_student_count: 4, average_rating: 4.5 },
  rating_trend: [{ week_start: '2026-08-03', average_rating: 4.5 }],
  student_attendance: [{ student_id: '31', name: '林同学', attendance_total: 2, attendance_rate: 50 }],
  today_courses: [],
  recent_records: [],
  ...overrides,
})

function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (reason?: unknown) => void
  const promise = new Promise<T>((yes, no) => { resolve = yes; reject = no })
  return { promise, resolve, reject }
}

const responseError = (status: number, code: string, message = 'technical-secret<script>') => ({
  isAxiosError: true,
  response: { status, data: { error: { code, message, details: { internal_id: '991' } } } },
}) as unknown as AxiosError

type InsightsVm = {
  start: string
  end: string
  applyRange: () => Promise<boolean>
  load: (params?: DashboardParams) => Promise<boolean>
  retry: () => Promise<boolean> | boolean
}

describe('T20 trainer personal teaching data', () => {
  let pinia: Pinia

  beforeEach(() => {
    vi.clearAllMocks()
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-08-27T04:00:00Z'))
    pinia = createPinia()
    setActivePinia(pinia)
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard())
  })

  function setUser(role: UserRole) {
    useAuthStore(pinia).user = {
      id: trainerId,
      mobile: '13800000000',
      name: role === 'trainer' ? '林教练' : '测试账号',
      avatar: '',
      role,
      company_id: role === 'super_admin' ? null : companyId,
      primary_store_id: role === 'super_admin' ? null : '11',
      status: 'active',
    }
  }

  function render(role: UserRole = 'trainer') {
    setUser(role)
    return mount(TrainerInsights, {
      global: { plugins: [pinia], stubs: { RouterLink: true, 'van-loading': true } },
    })
  }

  it('enforces the five-role matrix at the component boundary', async () => {
    for (const role of ['super_admin', 'company_admin', 'store_manager', 'student'] as const) {
      vi.mocked(dashboardApi.get).mockClear()
      const wrapper = render(role)
      await flushPromises()
      expect(dashboardApi.get, role).not.toHaveBeenCalled()
      expect(wrapper.text(), role).toContain('仅训练师可查看个人教学数据')
      wrapper.unmount()
    }

    vi.mocked(dashboardApi.get).mockClear()
    const trainer = render('trainer')
    await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledTimes(1)
    expect(dashboardApi.get).toHaveBeenCalledWith()
    expect(trainer.text()).toContain('区间授课2')
  })

  it('renders all four server metrics and the returned period without fake performance language', async () => {
    const wrapper = render()
    await flushPromises()

    for (const text of ['2026-08-01 至 2026-08-27', '区间授课2', '服务学员3', '负责学员4', '平均评分4.5']) {
      expect(wrapper.text()).toContain(text)
    }
    for (const forbidden of ['完成课时', '教练绩效：', '排行榜', '收入', '提成']) expect(wrapper.text()).not.toContain(forbidden)
  })

  it('submits only an exact valid Shanghai date range and rejects injected or invalid ranges before requesting', async () => {
    const wrapper = render()
    await flushPromises()
    vi.mocked(dashboardApi.get).mockClear()
    const vm = wrapper.vm as unknown as InsightsVm

    for (const [start, end, message] of [
      ['2026-02-30', '2026-03-01', '真实有效的开始日期'],
      ['2026-08-20', '2026-08-19', '结束日期不能早于开始日期'],
      ['2026-08-20', '2026-08-28', '结束日期不能晚于今天'],
      ['2025-08-26', '2026-08-27', '最多为 366 个自然日'],
      ['', '2026-08-27', '真实有效的开始日期'],
    ] as const) {
      vm.start = start
      vm.end = end
      await vm.applyRange()
      expect(wrapper.text()).toContain(message)
    }
    await vm.load({ start_date: '2026-08-01', end_date: '2026-08-27', trainer_id: '99' } as never)
    expect(dashboardApi.get).not.toHaveBeenCalled()

    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({ period: { start_date: '2026-08-01', end_date: '2026-08-27' } }))
    vm.start = '2026-08-01'
    vm.end = '2026-08-27'
    await vm.applyRange()
    expect(dashboardApi.get).toHaveBeenCalledOnce()
    expect(dashboardApi.get).toHaveBeenCalledWith({ start_date: '2026-08-01', end_date: '2026-08-27' })
  })

  it('single-flights the same range and keeps only the latest distinct range result', async () => {
    const wrapper = render()
    await flushPromises()
    vi.mocked(dashboardApi.get).mockReset()
    const first = deferred<TrainerDashboard>(), second = deferred<TrainerDashboard>()
    vi.mocked(dashboardApi.get).mockImplementationOnce(() => first.promise).mockImplementationOnce(() => second.promise)
    const vm = wrapper.vm as unknown as InsightsVm

    vm.start = '2026-08-01'; vm.end = '2026-08-10'
    const firstRun = vm.applyRange()
    const duplicate = vm.applyRange()
    await nextTick()
    expect(dashboardApi.get).toHaveBeenCalledTimes(1)
    expect(wrapper.text()).toContain('正在刷新当前区间')
    expect(wrapper.text()).toContain('区间授课2')
    expect(wrapper.get('[data-testid="insights-start"]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('button[type="submit"]').attributes('disabled')).toBeDefined()

    vm.start = '2026-08-11'; vm.end = '2026-08-20'
    const secondRun = vm.applyRange()
    expect(dashboardApi.get).toHaveBeenCalledTimes(2)
    second.resolve(dashboard({ period: { start_date: '2026-08-11', end_date: '2026-08-20' }, summary: { course_count: 9, service_student_count: 2, responsible_student_count: 2, average_rating: 5 } }))
    await secondRun
    first.reject(responseError(500, 'technical-code'))
    await firstRun
    await duplicate
    expect(wrapper.text()).toContain('2026-08-11 至 2026-08-20')
    expect(wrapper.text()).toContain('区间授课9')
    expect(wrapper.text()).not.toContain('暂不可用')
  })

  it('does not let a late successful range replace a newer successful range', async () => {
    const wrapper = render()
    await flushPromises()
    vi.mocked(dashboardApi.get).mockReset()
    const first = deferred<TrainerDashboard>(), second = deferred<TrainerDashboard>()
    vi.mocked(dashboardApi.get).mockImplementationOnce(() => first.promise).mockImplementationOnce(() => second.promise)
    const vm = wrapper.vm as unknown as InsightsVm
    vm.start = '2026-08-01'; vm.end = '2026-08-10'; const firstRun = vm.applyRange()
    vm.start = '2026-08-11'; vm.end = '2026-08-20'; const secondRun = vm.applyRange()
    second.resolve(dashboard({ period: { start_date: '2026-08-11', end_date: '2026-08-20' }, summary: { course_count: 8, service_student_count: 1, responsible_student_count: 1, average_rating: 4 } }))
    await secondRun
    first.resolve(dashboard({ period: { start_date: '2026-08-01', end_date: '2026-08-10' }, summary: { course_count: 3, service_student_count: 1, responsible_student_count: 1, average_rating: 3 } }))
    await firstRun
    expect(wrapper.text()).toContain('区间授课8')
    expect(wrapper.text()).toContain('2026-08-11 至 2026-08-20')
    expect(wrapper.text()).not.toContain('区间授课3')
  })

  it('rejects wrong dashboard identities, periods and summaries without rendering normal facts', async () => {
    const variants: unknown[] = [
      { ...dashboard(), kind: 'management' },
      { ...dashboard(), role: 'company_admin' },
      { ...dashboard(), scope: { type: 'trainer', trainer_id: '88', company_id: companyId } },
      { ...dashboard(), scope: { type: 'trainer', trainer_id: trainerId, company_id: '99' } },
      { ...dashboard(), period: { start_date: '2026-07-01', end_date: '2026-08-27' } },
      { ...dashboard(), summary: { course_count: -1, service_student_count: 1, responsible_student_count: 1, average_rating: 4 } },
      { ...dashboard(), summary: { course_count: 1, service_student_count: 1, responsible_student_count: 1, average_rating: Number.POSITIVE_INFINITY } },
    ]
    for (const value of variants) {
      pinia = createPinia(); setActivePinia(pinia)
      vi.mocked(dashboardApi.get).mockReset().mockResolvedValue(value as never)
      const wrapper = render()
      await flushPromises()
      expect(wrapper.find('.metric-grid').exists()).toBe(false)
      expect(wrapper.text()).toContain('教学数据返回异常，请重试')
      wrapper.unmount()
    }
  })

  it('isolates malformed, duplicate and unordered trend or attendance rows with stable warnings', async () => {
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({
      rating_trend: [
        { week_start: '2026-08-03', average_rating: 4 },
        { week_start: '2026-08-03', average_rating: 5 },
        { week_start: '2026-08-04', average_rating: 2 },
        { week_start: '2026-07-27', average_rating: 3 },
        { week_start: 'not-a-date', average_rating: 99 },
      ],
      student_attendance: [
        { student_id: '31', name: '合法学员', attendance_total: 3, attendance_rate: null },
        { student_id: '31', name: '重复学员', attendance_total: 4, attendance_rate: 100 },
        { student_id: '0', name: '<img onerror=technical-secret>', attendance_total: -1, attendance_rate: 101 },
      ],
    }))
    const wrapper = render()
    await flushPromises()

    expect(wrapper.text()).toContain('部分评分趋势数据异常，已隐藏')
    expect(wrapper.text()).toContain('部分学员出勤数据异常，已隐藏')
    expect(wrapper.text()).toContain('2026-08-03')
    expect(wrapper.text()).toContain('合法学员')
    expect(wrapper.text()).toContain('暂无口径数据')
    for (const hidden of ['2026-08-04', '2026-07-27', 'not-a-date', '重复学员', 'technical-secret', '<img', '31']) expect(wrapper.text()).not.toContain(hidden)
  })

  it('distinguishes default and filtered empty data while preserving null metric meaning', async () => {
    const empty = dashboard({
      summary: { course_count: 0, service_student_count: 0, responsible_student_count: 0, average_rating: null },
      rating_trend: [], student_attendance: [],
    })
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(empty)
    const wrapper = render()
    await flushPromises()
    expect(wrapper.text()).toContain('本月暂无教学数据')
    expect(wrapper.text()).toContain('平均评分暂无口径数据')

    vi.mocked(dashboardApi.get).mockResolvedValueOnce({ ...empty, period: { start_date: '2026-08-10', end_date: '2026-08-20' } })
    const vm = wrapper.vm as unknown as InsightsVm
    vm.start = '2026-08-10'; vm.end = '2026-08-20'
    await vm.applyRange()
    expect(wrapper.text()).toContain('所选区间暂无教学数据')
  })

  it('does not report an all-invalid default response as genuinely empty', async () => {
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({
      summary: { course_count: 0, service_student_count: 0, responsible_student_count: 0, average_rating: null },
      rating_trend: [{ week_start: 'not-a-week', average_rating: 99 }],
      student_attendance: [{ student_id: '0', name: '异常学员', attendance_total: -1, attendance_rate: 101 }],
    }))
    const wrapper = render()
    await flushPromises()

    expect(wrapper.text()).toContain('部分评分趋势数据异常，已隐藏')
    expect(wrapper.text()).toContain('评分趋势数据无法确认，异常项已隐藏')
    expect(wrapper.text()).toContain('部分学员出勤数据异常，已隐藏')
    expect(wrapper.text()).toContain('学员出勤数据无法确认，异常项已隐藏')
    for (const falseEmpty of ['本月暂无教学数据', '该区间暂无评分', '暂无正式出勤统计']) expect(wrapper.text()).not.toContain(falseEmpty)
  })

  it('does not report an all-invalid filtered response as genuinely empty', async () => {
    const wrapper = render()
    await flushPromises()
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard({
      period: { start_date: '2026-08-10', end_date: '2026-08-20' },
      summary: { course_count: 0, service_student_count: 0, responsible_student_count: 0, average_rating: null },
      rating_trend: [{ week_start: '2026-08-04', average_rating: 2 }],
      student_attendance: [{ student_id: '31', name: '', attendance_total: 1, attendance_rate: 100 }],
    }))
    const vm = wrapper.vm as unknown as InsightsVm
    vm.start = '2026-08-10'; vm.end = '2026-08-20'
    await vm.applyRange()

    expect(wrapper.text()).toContain('评分趋势数据无法确认，异常项已隐藏')
    expect(wrapper.text()).toContain('学员出勤数据无法确认，异常项已隐藏')
    for (const falseEmpty of ['所选区间暂无教学数据', '该区间暂无评分', '暂无正式出勤统计']) expect(wrapper.text()).not.toContain(falseEmpty)
  })

  it('keeps local date errors separate from request retry state', async () => {
    const wrapper = render()
    await flushPromises()
    vi.mocked(dashboardApi.get).mockClear()
    const vm = wrapper.vm as unknown as InsightsVm
    vm.start = '2026-08-20'; vm.end = '2026-08-19'
    await vm.applyRange()

    expect(wrapper.text()).toContain('请先修正日期范围')
    expect(wrapper.text()).not.toContain('重试当前区间')
    await vm.retry()
    expect(dashboardApi.get).not.toHaveBeenCalled()
  })

  it('keeps old success on a safe background error and retries the same current range', async () => {
    const wrapper = render()
    await flushPromises()
    const vm = wrapper.vm as unknown as InsightsVm
    vi.mocked(dashboardApi.get).mockRejectedValueOnce(responseError(400, 'date_order'))
    vm.start = '2026-08-10'; vm.end = '2026-08-20'
    await vm.applyRange()
    expect(wrapper.text()).toContain('结束日期不能早于开始日期')
    expect(wrapper.text()).toContain('已保留上次成功数据')
    expect(wrapper.text()).toContain('区间授课2')

    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard({ period: { start_date: '2026-08-10', end_date: '2026-08-20' }, summary: { course_count: 6, service_student_count: 2, responsible_student_count: 2, average_rating: 4 } }))
    await wrapper.get('button[type="button"]').trigger('click')
    await flushPromises()
    expect(dashboardApi.get).toHaveBeenLastCalledWith({ start_date: '2026-08-10', end_date: '2026-08-20' })
    expect(wrapper.text()).toContain('区间授课6')
    expect(wrapper.text()).not.toContain('已保留上次成功数据')
  })

  it.each([
    [401, 'unknown-login-code', '登录状态已失效，请重新登录'],
    [403, 'unknown-permission-code', '当前账号无权查看个人教学数据'],
    [400, 'future_end_date', '结束日期不能晚于今天'],
    [400, 'date_range_too_large', '统计区间最多为 366 个自然日'],
    [500, 'unknown-server-code', '个人教学数据暂不可用'],
  ])('maps HTTP %s safely without exposing backend details', async (status, code, expected) => {
    vi.mocked(dashboardApi.get).mockRejectedValue(responseError(status, code))
    const wrapper = render()
    await flushPromises()
    expect(wrapper.text()).toContain(expected)
    for (const hidden of [code, 'technical-secret', 'script', 'internal_id', '991', 'HTTP', 'API', 'OpenAPI']) expect(wrapper.text()).not.toContain(hidden)
  })

  it('maps a network failure safely and offers retry without displaying a fake empty dashboard', async () => {
    vi.mocked(dashboardApi.get).mockRejectedValue({ isAxiosError: true, request: {} })
    const wrapper = render()
    await flushPromises()
    expect(wrapper.text()).toContain('无法连接服务器，请检查网络后重试')
    expect(wrapper.find('.metric-grid').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('本月暂无教学数据')
    expect(wrapper.text()).toContain('重试当前区间')
  })
})
