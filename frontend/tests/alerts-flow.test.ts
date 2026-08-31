import { createPinia, setActivePinia } from 'pinia'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'

import { alertsApi, type AlertListResponse, type OperationalAlert } from '@/api/modules/alerts'
import AdminLayout from '@/layouts/AdminLayout.vue'
import StudentLayout from '@/layouts/StudentLayout.vue'
import TrainerLayout from '@/layouts/TrainerLayout.vue'
import { createAppRouter } from '@/router'
import { useAlertsStore } from '@/stores/alerts'
import { useAuthStore } from '@/stores/auth'
import AlertsView from '@/views/common/AlertsView.vue'

vi.mock('@/api/modules/alerts', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/alerts')>()
  return {
    ...actual,
    alertsApi: {
      ...actual.alertsApi,
      list: vi.fn(), read: vi.fn(), ignore: vi.fn(), readAll: vi.fn(),
    },
  }
})

const unread = (overrides: Partial<OperationalAlert> = {}): OperationalAlert => ({
  key:'membership:1', type:'membership_expiring', severity:'warning',
  subject:{ type:'student', id:'1' }, trigger_window:'2026-08-31',
  message:'会员权益即将到期', link:'/student/membership', disposition:'unread', ...overrides,
})
const response = (results: OperationalAlert[], unreadCount = results.filter(item => item.disposition === 'unread').length): AlertListResponse =>
  ({ results, unread_count: unreadCount })
const mounted: ReturnType<typeof mount>[] = []

async function mountPage(results = response([unread()])) {
  vi.mocked(alertsApi.list).mockResolvedValue(results)
  const pinia = createPinia(); setActivePinia(pinia)
  const auth = useAuthStore(pinia)
  auth.token = 'student-token'
  auth.user = { id:'u1',mobile:'13700000000',name:'学员',avatar:'',role:'student',company_id:'1',primary_store_id:'2',status:'active' }
  const router = createAppRouter(pinia, createMemoryHistory())
  await router.push('/student/alerts')
  const wrapper = mount(AlertsView, { global:{ plugins:[pinia,router], stubs:{ VanLoading:true } } })
  mounted.push(wrapper)
  await flushPromises()
  return { wrapper, router, pinia }
}

function httpError(status?: number, data: unknown = {}) {
  return new AxiosError('technical failure', 'BACKEND_CODE', undefined, undefined,
    status ? { data, status, statusText:'Failure', headers:{}, config:{} as never } : undefined)
}

describe('operational alert disposition flow', () => {
  beforeEach(() => vi.resetAllMocks())
  afterEach(()=>{for(const wrapper of mounted.splice(0))if(wrapper.exists())wrapper.unmount()})

  it('renders messages as text, maps severity, and only exposes a registered safe internal link', async () => {
    const { wrapper } = await mountPage(response([
      unread({ message:'<img src=x onerror=alert(1)>', severity:'danger' }),
      unread({ key:'bad:2', message:'链接不可用但内容可读', link:'https://evil.example' }),
    ], 8))

    expect(wrapper.text()).toContain('<img src=x onerror=alert(1)>')
    expect(wrapper.find('img').exists()).toBe(false)
    expect(wrapper.get('[data-severity="danger"]').text()).toContain('紧急')
    expect(wrapper.findAll('[data-testid="alert-detail"]')).toHaveLength(1)
    expect(wrapper.text()).not.toContain('membership:1')
    expect(wrapper.text()).not.toContain('membership_expiring')
  })

  it('passes only all, unread, and read while distinguishing list and filtered empty states', async () => {
    const { wrapper } = await mountPage(response([], 0))
    expect(wrapper.text()).toContain('暂无提醒')
    expect(alertsApi.list).toHaveBeenLastCalledWith('all')

    vi.mocked(alertsApi.list).mockResolvedValueOnce(response([], 2))
    await wrapper.findAll('.alert-filters button').find(button=>button.text()==='未读')!.trigger('click')
    await flushPromises()
    expect(alertsApi.list).toHaveBeenLastCalledWith('unread')
    expect(wrapper.text()).toContain('未读提醒为空')

    vi.mocked(alertsApi.list).mockResolvedValueOnce(response([], 2))
    await wrapper.findAll('.alert-filters button').find(button=>button.text()==='已读')!.trigger('click')
    await flushPromises()
    expect(alertsApi.list).toHaveBeenLastCalledWith('read')
    expect(wrapper.text()).toContain('已读提醒为空')
  })

  it('keeps the server list and count unchanged until read succeeds, then supports read to ignore', async () => {
    let releaseRead!: () => void
    let releaseIgnore!: () => void
    vi.mocked(alertsApi.read).mockReturnValue(new Promise(resolve=>{releaseRead=()=>resolve({alert_key:'membership:1',status:'read',disposed_at:'2026-08-26T08:00:00Z'})}))
    vi.mocked(alertsApi.ignore).mockReturnValue(new Promise(resolve=>{releaseIgnore=()=>resolve({alert_key:'membership:1',status:'ignored',disposed_at:'2026-08-26T08:01:00Z'})}))
    vi.mocked(alertsApi.list)
      .mockResolvedValueOnce(response([unread()],9))
      .mockResolvedValueOnce(response([unread({disposition:'read'})],8))
      .mockResolvedValueOnce(response([],8))
    const { wrapper, pinia } = await mountPage()
    const readButton=wrapper.findAll('button').find(button=>button.text()==='标为已读')!

    await readButton.trigger('click');await readButton.trigger('click')
    expect(alertsApi.read).toHaveBeenCalledOnce()
    expect(wrapper.text()).toContain('会员权益即将到期')
    expect(useAlertsStore(pinia).unreadCount).toBe(9)

    releaseRead();await flushPromises()
    expect(wrapper.get('.alert-card').text()).not.toContain('标为已读')
    expect(wrapper.text()).toContain('忽略')
    expect(useAlertsStore(pinia).unreadCount).toBe(8)

    const ignoreButton=wrapper.findAll('button').find(button=>button.text()==='忽略')!
    await ignoreButton.trigger('click');await ignoreButton.trigger('click')
    expect(alertsApi.ignore).toHaveBeenCalledOnce()
    expect(wrapper.text()).toContain('会员权益即将到期')
    releaseIgnore()
    await flushPromises()
    expect(alertsApi.ignore).toHaveBeenCalledOnce()
    expect(wrapper.text()).toContain('暂无提醒')
  })

  it('makes read and ignore mutually exclusive for one key and blocks read-all while it is pending',async()=>{
    let releaseRead!:()=>void
    vi.mocked(alertsApi.read).mockReturnValue(new Promise(resolve=>{releaseRead=()=>resolve({alert_key:'membership:1',status:'read',disposed_at:'2026-08-26T08:00:00Z'})}))
    vi.mocked(alertsApi.list).mockResolvedValueOnce(response([unread()],5)).mockResolvedValueOnce(response([unread({disposition:'read'})],4))
    const {wrapper}=await mountPage()
    const card=wrapper.get('.alert-card')
    const read=card.findAll('button').find(button=>button.text()==='标为已读')!
    const ignore=card.findAll('button').find(button=>button.text()==='忽略')!
    const readAll=wrapper.get('[data-testid="read-all"]')

    const first=read.trigger('click');const cross=ignore.trigger('click');const bulk=readAll.trigger('click')
    await Promise.all([first,cross,bulk]);await wrapper.vm.$nextTick()
    expect(alertsApi.read).toHaveBeenCalledOnce()
    expect(alertsApi.ignore).not.toHaveBeenCalled()
    expect(alertsApi.readAll).not.toHaveBeenCalled()
    expect(read.attributes()).toHaveProperty('disabled')
    expect(ignore.attributes()).toHaveProperty('disabled')
    expect(readAll.attributes()).toHaveProperty('disabled')

    releaseRead();await flushPromises()
  })

  it('blocks every single-alert action while read-all is pending',async()=>{
    let releaseAll!:()=>void
    vi.mocked(alertsApi.readAll).mockReturnValue(new Promise(resolve=>{releaseAll=()=>resolve({results:[unread({disposition:'read'})],unread_count:0,updated_count:1})}))
    const {wrapper}=await mountPage(response([unread()],1))
    const card=wrapper.get('.alert-card')
    const read=card.findAll('button').find(button=>button.text()==='标为已读')!
    const ignore=card.findAll('button').find(button=>button.text()==='忽略')!
    const readAll=wrapper.get('[data-testid="read-all"]')

    const bulk=readAll.trigger('click');const one=read.trigger('click');const other=ignore.trigger('click')
    await Promise.all([bulk,one,other]);await wrapper.vm.$nextTick()
    expect(alertsApi.readAll).toHaveBeenCalledOnce()
    expect(alertsApi.read).not.toHaveBeenCalled()
    expect(alertsApi.ignore).not.toHaveBeenCalled()
    expect(read.attributes()).toHaveProperty('disabled')
    expect(ignore.attributes()).toHaveProperty('disabled')

    releaseAll();await flushPromises()
  })

  it('still allows actions for different alert keys to run in parallel',async()=>{
    let releaseRead!:()=>void;let releaseIgnore!:()=>void
    vi.mocked(alertsApi.read).mockReturnValue(new Promise(resolve=>{releaseRead=()=>resolve({alert_key:'membership:1',status:'read',disposed_at:'2026-08-26T08:00:00Z'})}))
    vi.mocked(alertsApi.ignore).mockReturnValue(new Promise(resolve=>{releaseIgnore=()=>resolve({alert_key:'plan:2',status:'ignored',disposed_at:'2026-08-26T08:00:00Z'})}))
    const twoAlerts=response([
      unread(),unread({key:'plan:2',message:'第二条提醒',link:'/student/training-plans'}),
    ],2)
    const {wrapper}=await mountPage(twoAlerts)
    const cards=wrapper.findAll('.alert-card')
    const firstRead=cards[0].findAll('button').find(button=>button.text()==='标为已读')!
    const secondIgnore=cards[1].findAll('button').find(button=>button.text()==='忽略')!

    const first=firstRead.trigger('click');const second=secondIgnore.trigger('click')
    await Promise.all([first,second])
    expect(alertsApi.read).toHaveBeenCalledWith('membership:1')
    expect(alertsApi.ignore).toHaveBeenCalledWith('plan:2')

    releaseRead();releaseIgnore();await flushPromises()
  })

  it('isolates an action failure to one alert and never renders backend details', async () => {
    vi.mocked(alertsApi.ignore).mockRejectedValue(httpError(503,{error:{code:'storage_down',message:'raw backend failure'}}))
    const { wrapper } = await mountPage(response([
      unread(), unread({key:'plan:2',message:'第二条提醒',link:'/student/training-plans'}),
    ],4))
    await wrapper.findAll('button').find(button=>button.text()==='忽略')!.trigger('click')
    await flushPromises()

    expect(alertsApi.list).toHaveBeenCalledOnce()
    expect(wrapper.findAll('.alert-card')).toHaveLength(2)
    expect(wrapper.findAll('.item-error')).toHaveLength(1)
    expect(wrapper.findAll('.alert-card')[1].findAll('button').some(button=>button.text()==='忽略')).toBe(true)
    expect(wrapper.text()).toContain('提醒服务暂时不可用')
    expect(wrapper.text()).not.toContain('storage_down')
    expect(wrapper.text()).not.toContain('raw backend failure')
  })

  it('re-reads after a 404 or 409 disposition race and converges to server facts', async () => {
    for (const status of [404,409]) {
      vi.clearAllMocks()
      vi.mocked(alertsApi.read).mockRejectedValue(httpError(status,{error:{code:'alert_ignored'}}))
      vi.mocked(alertsApi.list).mockResolvedValueOnce(response([unread()],1)).mockResolvedValueOnce(response([],0))
      const { wrapper } = await mountPage()
      await wrapper.findAll('button').find(button=>button.text()==='标为已读')!.trigger('click')
      await flushPromises()
      expect(alertsApi.list).toHaveBeenCalledTimes(2)
      expect(wrapper.text()).toContain('提醒状态已变化')
      expect(wrapper.text()).toContain('暂无提醒')
      expect(wrapper.text()).not.toContain('alert_ignored')
      wrapper.unmount()
    }
  })

  it('keeps the original server facts and shows retry when a race re-read fails',async()=>{
    vi.mocked(alertsApi.read).mockRejectedValue(httpError(409,{error:{code:'alert_ignored',message:'raw'}}))
    vi.mocked(alertsApi.list).mockResolvedValueOnce(response([unread()],7)).mockRejectedValueOnce(httpError(503,{error:{code:'down',message:'raw'}}))
    const {wrapper,pinia}=await mountPage()
    await wrapper.findAll('button').find(button=>button.text()==='标为已读')!.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('会员权益即将到期')
    expect(useAlertsStore(pinia).unreadCount).toBe(7)
    expect(wrapper.text()).toContain('提醒服务暂时不可用')
    expect(wrapper.text()).toContain('重试')
    expect(wrapper.text()).not.toContain('列表已刷新')
    expect(wrapper.text()).not.toContain('列表已同步')
  })

  it('single-flights read-all and consumes its complete server response and count', async () => {
    let release!: () => void
    vi.mocked(alertsApi.readAll).mockReturnValue(new Promise(resolve=>{release=()=>resolve({
      results:[unread({disposition:'read'})],unread_count:0,updated_count:10,
    })}))
    const { wrapper, pinia } = await mountPage(response([unread()],10))
    const button=wrapper.get('[data-testid="read-all"]')
    await button.trigger('click');await button.trigger('click')
    expect(alertsApi.readAll).toHaveBeenCalledOnce()
    expect(useAlertsStore(pinia).unreadCount).toBe(10)

    release();await flushPromises()
    expect(useAlertsStore(pinia).unreadCount).toBe(0)
    expect(wrapper.text()).toContain('已将 10 条提醒标为已读')
    expect(wrapper.text()).toContain('会员权益即将到期')
    expect(wrapper.find('[data-testid="read-all"]').exists()).toBe(false)
  })

  it('rejects every unsafe or unregistered backend link while retaining the alert', async () => {
    const links=['//evil.example/x','https://evil.example','/student\\profile','/student/\u0001profile','/not-a-real-route']
    const { wrapper }=await mountPage(response(links.map((link,index)=>unread({key:`unsafe:${index}`,message:`提醒 ${index}`,link})),5))
    expect(wrapper.findAll('.alert-card')).toHaveLength(5)
    expect(wrapper.findAll('[data-testid="alert-detail"]')).toHaveLength(0)
    expect(wrapper.findAll('.alert-actions button').length).toBe(10)
  })

  it('keeps existing results during a failed background refresh and offers retry',async()=>{
    const {wrapper}=await mountPage(response([unread()],3))
    vi.mocked(alertsApi.list).mockRejectedValueOnce(httpError(503,{error:{code:'raw',message:'raw'}}))
    await wrapper.findAll('.alert-filters button').find(button=>button.text()==='刷新')!.trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.alert-card')).toHaveLength(1)
    expect(wrapper.text()).toContain('提醒服务暂时不可用')
    expect(wrapper.text()).toContain('重试')
  })

  it.each([
    ['super_admin','/admin/alerts'],['company_admin','/admin/alerts'],['store_manager','/admin/alerts'],
    ['trainer','/trainer/alerts'],['student','/student/alerts'],
  ] as const)('keeps %s inside its guarded LIVE alert route',async(role,path)=>{
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia)
    auth.token='token';auth.user={id:'u',mobile:'13700000000',name:'用户',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:null,status:'active'}
    const router=createAppRouter(pinia,createMemoryHistory());await router.push(path)
    expect(router.currentRoute.value.meta.pageId).toBe('G07')
    expect(router.currentRoute.value.meta.maturity).toBe('live')
    const wrong=role==='student'?'/trainer/alerts':'/student/alerts';await router.push(wrong)
    expect(router.currentRoute.value.path).not.toBe(wrong)
  })

  it.each([
    [undefined,'无法连接服务器，请检查网络后重试。'],[400,'提醒筛选无效，请重新选择。'],
    [403,'你没有权限查看或处置这些提醒。'],[500,'提醒服务暂时不可用，请稍后重试。'],
  ])('shows a retryable safe first-load failure for %s',async(status,message)=>{
    vi.mocked(alertsApi.list).mockRejectedValueOnce(httpError(status as number|undefined,{error:{code:'technical',message:'raw'}}))
    const {wrapper}=await mountPage()
    expect(wrapper.get('[data-state="error"]').text()).toContain(message)
    expect(wrapper.text()).not.toContain('technical')
    expect(wrapper.text()).not.toContain('raw')
  })

  it('shares the server count and unread banner across all three workspace layouts', async () => {
    vi.mocked(alertsApi.list).mockResolvedValue(response([unread()], 6))
    for (const [role, path, Layout] of [
      ['company_admin','/admin/users',AdminLayout],
      ['trainer','/trainer/students',TrainerLayout],
      ['student','/student/profile',StudentLayout],
    ] as const) {
      const pinia=createPinia();setActivePinia(pinia)
      const auth=useAuthStore(pinia)
      auth.token='token';auth.user={id:'u1',mobile:'13700000000',name:'用户',avatar:'',role,company_id:'1',primary_store_id:'2',status:'active'}
      const router=createAppRouter(pinia,createMemoryHistory());await router.push(path)
      const alerts=useAlertsStore(pinia);alerts.synchronize(6,[unread()])
      const wrapper=mount(Layout,{global:{plugins:[pinia,router],stubs:{RouterView:true,VanSidebar:true,VanSidebarItem:true,VanTabbar:true,VanTabbarItem:true}}})

      expect(wrapper.get('[data-testid="alert-unread-badge"]').text()).toBe('6')
      expect(wrapper.get('[data-testid="alert-banner"]').text()).toContain('会员权益即将到期')
      expect(wrapper.get('[data-testid="alert-banner"]').attributes('data-severity')).toBe('warning')
      await wrapper.get('[data-testid="dismiss-alert-banner"]').trigger('click')
      expect(wrapper.find('[data-testid="alert-banner"]').exists()).toBe(false)
      expect(wrapper.get('[data-testid="alert-unread-badge"]').text()).toBe('6')
      alerts.synchronize(0,[]);await wrapper.vm.$nextTick()
      expect(wrapper.find('[data-testid="alert-unread-badge"]').exists()).toBe(false)
      wrapper.unmount()
    }
  })
})
