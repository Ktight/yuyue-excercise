import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant from 'vant'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { companiesApi, roomsApi, storesApi } from '@/api/modules/companies'
import { courseTemplatesApi } from '@/api/modules/courses'
import { usersApi } from '@/api/modules/auth'
import { useAuthStore } from '@/stores/auth'
import OrganizationsView from '@/views/admin/Organizations.vue'
import CourseTemplatesView from '@/views/admin/CourseTemplates.vue'
import UsersView from '@/views/admin/Users.vue'

vi.mock('@/api/modules/companies', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/companies')>()
  return {
    ...actual,
    companiesApi: { ...actual.companiesApi, getList: vi.fn() },
    storesApi: { ...actual.storesApi, getList: vi.fn() },
    roomsApi: { ...actual.roomsApi, getList: vi.fn() },
  }
})
vi.mock('@/api/modules/courses', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/courses')>()
  return { ...actual, courseTemplatesApi: { ...actual.courseTemplatesApi, getList: vi.fn() } }
})
vi.mock('@/api/modules/auth', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/auth')>()
  return { ...actual, usersApi: { ...actual.usersApi, getList: vi.fn() } }
})

let pinia: ReturnType<typeof createPinia>

describe('Phase 3–5 frozen page contract', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(companiesApi.getList).mockResolvedValue([])
    vi.mocked(storesApi.getList).mockResolvedValue([])
    vi.mocked(roomsApi.getList).mockResolvedValue([])
    vi.mocked(courseTemplatesApi.getList).mockResolvedValue([])
    vi.mocked(usersApi.getList).mockResolvedValue([])
    pinia = createPinia()
    setActivePinia(pinia)
    useAuthStore(pinia).user = { id:'1',mobile:'13900000000',name:'平台管理员',avatar:'',role:'super_admin',company_id:null,primary_store_id:null,status:'active' }
  })

  it('creates companies disabled and edits weekly hours structurally', async () => {
    const wrapper = mount(OrganizationsView, {
      global: { plugins: [pinia, Vant], stubs: { 'van-tabs': { template:'<div><slot /></div>' }, 'van-tab': { template:'<div><slot /></div>' }, RouterLink: true } },
    })
    await flushPromises()
    expect(wrapper.text()).toContain('新公司固定以停用状态创建')
    expect(wrapper.text()).toContain('每周营业时间')
    expect(wrapper.find('input[placeholder="营业时间"]').exists()).toBe(false)
  })

  it('does not accept permanent cover URLs and requires positive course costs', async () => {
    const wrapper = mount(CourseTemplatesView, {
      global: {
        plugins: [pinia, Vant],
        stubs: { 'van-dialog': { props: ['show'], template: '<div v-if="show"><slot /></div>' } },
      },
    })
    await flushPromises()
    await wrapper.findAll('button').find(button => button.text() === '新建课程模板')!.trigger('click')
    expect(wrapper.find('input[type="url"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('JPEG / PNG / WebP，单张不超过 10 MiB')
    const costs = wrapper.findAll('input[type="number"]').filter(input => ['次卡扣次','储值扣费'].some(value => (input.attributes('placeholder') ?? '').startsWith(value)))
    expect(costs).toHaveLength(2)
    expect(costs.every(input => input.attributes('min') === '1')).toBe(true)
  })

  it('requests company scope and initial membership fields for student accounts', async () => {
    const wrapper = mount(UsersView, { global: { plugins: [pinia, Vant], stubs: { 'van-dialog': { props:['show'], template:'<div v-if="show"><slot /></div>' } } } })
    await flushPromises()
    await wrapper.get('button').trigger('click')
    expect(wrapper.text()).toContain('选择公司')
    const roleSelect = wrapper.findAll('select').find(select => select.element.value === 'trainer')
    await roleSelect!.setValue('student')
    expect(wrapper.find('input[placeholder="初始余额"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('选择主门店')
  })
})
