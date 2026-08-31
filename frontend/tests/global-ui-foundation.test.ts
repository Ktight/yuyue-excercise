/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import Vant from 'vant'
import { createMemoryHistory } from 'vue-router'

import AsyncPageState from '@/components/common/AsyncPageState.vue'
import { authApi } from '@/api/modules/auth'
import { alertsApi } from '@/api/modules/alerts'
import LifecycleStatusBadge from '@/components/common/LifecycleStatusBadge.vue'
import RoleScopedAction from '@/components/common/RoleScopedAction.vue'
import SplashView from '@/views/common/SplashView.vue'
import { createAppRouter, roleHome } from '@/router'
import { ROUTE_MOTION, routeTransitionName } from '@/router/motion'
import { allPageDefinitions } from '@/router/pageRegistry'
import { useAuthStore } from '@/stores/auth'
import trainerLayoutSource from '@/layouts/TrainerLayout.vue?raw'
import studentLayoutSource from '@/layouts/StudentLayout.vue?raw'
import profileViewSource from '@/views/common/ProfileView.vue?raw'
import securityViewSource from '@/views/common/SecurityView.vue?raw'
import alertsViewSource from '@/views/common/AlertsView.vue?raw'
import adminLayoutSource from '@/layouts/AdminLayout.vue?raw'
import AdminLayout from '@/layouts/AdminLayout.vue'
import alertsPageSource from '@/views/common/AlertsView.vue?raw'
import placeholderPageSource from '@/views/common/PlaceholderView.vue?raw'
import pendingNoticeSource from '@/components/common/FeaturePendingNotice.vue?raw'
import registrationPageSource from '@/views/auth/RegistrationView.vue?raw'

const globalStylesSource=readFileSync('src/styles.css','utf8')

vi.mock('@/api/modules/alerts', async(importOriginal)=>{
  const actual=await importOriginal<typeof import('@/api/modules/alerts')>()
  return {...actual,alertsApi:{...actual.alertsApi,list:vi.fn()}}
})

describe('global UI foundation', () => {
  beforeEach(()=>vi.mocked(alertsApi.list).mockResolvedValue({results:[],unread_count:0}))
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks() })
  it('freezes the complete 80-page inventory and all five roles', () => {
    expect(allPageDefinitions).toHaveLength(80)
    expect(new Set(allPageDefinitions.map(page => page.id)).size).toBe(80)
    expect(new Set(allPageDefinitions.flatMap(page => page.roles))).toEqual(new Set([
      'super_admin', 'company_admin', 'store_manager', 'trainer', 'student',
    ]))
  })

  it('uses restrained directional route motion', () => {
    expect(ROUTE_MOTION.durationMs).toBeGreaterThanOrEqual(180)
    expect(ROUTE_MOTION.durationMs).toBeLessThanOrEqual(240)
    expect(ROUTE_MOTION.reducedDurationMs).toBeLessThanOrEqual(1)
    expect(routeTransitionName(2, 1)).toBe('route-forward')
    expect(routeTransitionName(1, 2)).toBe('route-back')
    expect(routeTransitionName(1, 1)).toBe('route-fade')
  })

  it('keeps maturity badges as bounded horizontal navigation chips',()=>{
    for(const source of [trainerLayoutSource,studentLayoutSource]){
      expect(source).toContain('white-space:nowrap')
      expect(source).toContain('writing-mode:horizontal-tb')
      expect(source).toContain('word-break:keep-all')
      expect(source).toContain('max-width:36px')
      expect(source).toContain('position:relative')
    }
  })

  it('does not label API-backed trainer and student primary navigation as development-only',()=>{
    expect(trainerLayoutSource).not.toContain('badge="开发中"')
    expect(studentLayoutSource).not.toContain('badge="开发中"')
  })

  it('keeps internal common-page IDs as data while showing natural eyebrows',()=>{
    for(const [source,id,label] of [
      [profileViewSource,'G05','个人中心'],[securityViewSource,'G06','账号与安全'],[alertsViewSource,'G07','消息中心'],
    ]){
      expect(source).toContain(`data-page-id="${id}"`)
      expect(source).toContain(`<p class="eyebrow">${label}</p>`)
      expect(source).not.toContain(`<p class="eyebrow">${id}</p>`)
    }
  })

  it('keeps accepted alert entries free of development wording',()=>{
    expect(adminLayoutSource).toContain("['/admin/alerts', '提醒中心', 'bell']")
    expect(trainerLayoutSource).toContain('to="/trainer/alerts">提醒中心')
    expect(studentLayoutSource).toContain('to="/student/alerts">提醒中心')
    for(const source of [adminLayoutSource,trainerLayoutSource,studentLayoutSource]){
      expect(source).toContain('AlertWorkspaceNotice')
      expect(source).not.toContain('提醒中心 · 开发中')
    }
  })

  it('uses reference tokens instead of legacy green-gray hardcoded colors',()=>{
    const normalized=globalStylesSource.toLowerCase()
    for(const legacyColor of ['#d9dfdb','#728078','#66736c','#22382e0d']){
      expect(normalized).not.toContain(legacyColor)
    }
    expect(globalStylesSource).toContain('border: 1px solid var(--color-border)')
    expect(globalStylesSource).toContain('color: var(--color-text-secondary)')
    expect(globalStylesSource).toContain('box-shadow: var(--shadow-xs)')
  })

  it('keeps technical acceptance wording out of shared and public page DOM copy',()=>{
    const publicSources=[pendingNoticeSource,placeholderPageSource,alertsPageSource,registrationPageSource]
    const forbidden=['V1','V2','REST','OpenAPI','接口尚未发布','假数据','假成功','模拟提醒','假已读','后端合同','合同确定']
    for(const source of publicSources){
      for(const phrase of forbidden) expect(source).not.toContain(phrase)
    }
    expect(pendingNoticeSource).toContain('该功能正在建设中，暂不可操作。')
    expect(alertsPageSource).toContain('查看需要关注的运营事项')
    expect(registrationPageSource).toContain('会员类型、有效期和余额将在机构审核后确定')
  })

  it('provides an accessible narrow-screen admin menu that closes by backdrop, Escape and navigation',async()=>{
    localStorage.setItem('access_token','company-token')
    const pinia=createPinia();setActivePinia(pinia)
    const auth=useAuthStore(pinia)
    auth.token='company-token'
    auth.user={id:'u1',mobile:'13910000002',name:'公司管理员',avatar:'',role:'company_admin',company_id:'1',primary_store_id:null,status:'active'}
    const router=createAppRouter(pinia,createMemoryHistory())
    await router.push('/admin/users')
    const pushSpy=vi.spyOn(router,'push')
    const wrapper=mount(AdminLayout,{global:{plugins:[pinia,router,Vant],stubs:{RouterView:true}}})
    const menuButton=wrapper.get('.admin-menu-button')
    expect(menuButton.attributes('aria-expanded')).toBe('false')
    expect(menuButton.attributes('aria-label')).toBe('打开管理端导航')

    await menuButton.trigger('click')
    expect(menuButton.attributes('aria-expanded')).toBe('true')
    expect(wrapper.get('#admin-mobile-menu').attributes('role')).toBe('dialog')
    expect(wrapper.get('#admin-mobile-menu').text()).toContain('注册审核')
    expect(wrapper.get('#admin-mobile-menu').text()).toContain('提醒中心')
    window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))
    await wrapper.vm.$nextTick()
    expect(wrapper.find('#admin-mobile-menu').exists()).toBe(false)

    await menuButton.trigger('click')
    await wrapper.get('.admin-menu-backdrop').trigger('click')
    expect(wrapper.find('#admin-mobile-menu').exists()).toBe(false)

    await menuButton.trigger('click')
    expect(wrapper.get('.mobile-account-links a[href="/admin/profile"]').text()).toBe('我的资料')
    const registrationButton=wrapper.findAll('.mobile-primary-links button').find(button=>button.text()==='注册审核')
    expect(registrationButton).toBeTruthy()
    await registrationButton!.trigger('click')
    await flushPromises()
    expect(pushSpy).toHaveBeenCalledWith('/admin/registration-applications')
    await vi.waitFor(()=>{
      expect(router.currentRoute.value.path).toBe('/admin/registration-applications')
      expect(wrapper.find('#admin-mobile-menu').exists()).toBe(false)
    })
    wrapper.unmount()

    expect(adminLayoutSource).toContain('@media (max-width:720px)')
    expect(adminLayoutSource).toContain('width:min(88vw,340px)')
    expect(adminLayoutSource).toContain('max-width:100%')
  })

  it('freezes all five current LIVE landing routes', () => {
    expect(roleHome('super_admin')).toBe('/admin/home')
    expect(roleHome('company_admin')).toBe('/admin/home')
    expect(roleHome('store_manager')).toBe('/admin/home')
    expect(roleHome('trainer')).toBe('/trainer/home')
    expect(roleHome('student')).toBe('/student/home')
  })

  it('leaves the splash buffer for login when no session can be restored', async () => {
    vi.useFakeTimers()
    const pinia=createPinia(); setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory())
    await router.push('/splash')
    mount(SplashView,{global:{plugins:[pinia,router]}})
    await vi.advanceTimersByTimeAsync(180)
    await flushPromises()
    vi.useRealTimers()
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe('/login'))
  })

  it('opens the role home after the splash restores a persisted session', async () => {
    vi.useFakeTimers()
    localStorage.setItem('access_token','persisted-trainer-token')
    vi.spyOn(authApi,'getProfile').mockResolvedValue({
      id:'u2',mobile:'13800000000',name:'训练师',avatar:'',role:'trainer',
      company_id:'c1',primary_store_id:'s1',status:'active',
    })
    const pinia=createPinia(); setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory())
    await router.push('/splash')
    mount(SplashView,{global:{plugins:[pinia,router]}})

    await vi.advanceTimersByTimeAsync(180)
    await flushPromises()

    await vi.waitFor(()=>expect(router.currentRoute.value.path).toBe('/trainer/home'))
  })

  it('distinguishes loading, empty, error and forbidden page states', async () => {
    const wrapper = mount(AsyncPageState, { props:{ state:'loading' }, global:{ plugins:[Vant] } })
    expect(wrapper.attributes('data-state')).toBe('loading')
    await wrapper.setProps({ state:'empty' })
    expect(wrapper.text()).toContain('暂无内容')
    await wrapper.setProps({ state:'error' })
    expect(wrapper.attributes('role')).toBe('alert')
    await wrapper.setProps({ state:'forbidden' })
    expect(wrapper.text()).toContain('无权访问')
  })

  it('renders lifecycle state with text instead of color alone', () => {
    const wrapper = mount(LifecycleStatusBadge, { props:{ status:'disabled' } })
    expect(wrapper.text()).toBe('停用')
    expect(wrapper.find('i').exists()).toBe(true)
  })

  it('only exposes a role-scoped action to an allowed signed-in role', () => {
    const pinia = createPinia(); setActivePinia(pinia)
    const auth = useAuthStore(pinia)
    auth.user = { id:'u1', mobile:'13800000000', name:'训练师', avatar:'', role:'trainer', company_id:'c1', primary_store_id:null, status:'active' }
    const wrapper = mount(RoleScopedAction, { props:{ roles:['trainer'] }, slots:{ default:'可执行' }, global:{ plugins:[pinia] } })
    expect(wrapper.text()).toContain('可执行')
  })
})
