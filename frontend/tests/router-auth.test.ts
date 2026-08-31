import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'
import { AxiosError, type AxiosResponse } from 'axios'
import Vant from 'vant'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'

import { authApi } from '@/api/modules/auth'
import { alertsApi } from '@/api/modules/alerts'
import { apiClient, configureUnauthorizedHandler } from '@/api/client'
import { installAuthenticationFailureHandler } from '@/auth/installAuthenticationFailureHandler'
import AdminLayout from '@/layouts/AdminLayout.vue'
import StudentLayout from '@/layouts/StudentLayout.vue'
import TrainerLayout from '@/layouts/TrainerLayout.vue'
import { createAppRouter, pageComponents, redirectCurrentRouteToLogin } from '@/router'
import { adminPages } from '@/router/pageRegistry'
import { useAuthStore } from '@/stores/auth'
import { useAlertsStore } from '@/stores/alerts'

vi.mock('@/api/modules/auth', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/auth')>()
  return { ...actual, authApi: { ...actual.authApi, getProfile: vi.fn() } }
})
vi.mock('@/api/modules/alerts', async (importOriginal) => {
  const actual=await importOriginal<typeof import('@/api/modules/alerts')>()
  return {...actual,alertsApi:{...actual.alertsApi,list:vi.fn()}}
})

describe('role-aware navigation', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
    sessionStorage.clear()
    vi.mocked(alertsApi.list).mockResolvedValue({results:[],unread_count:0})
  })

  afterEach(() => configureUnauthorizedHandler(null))

  it('sends an unauthenticated visitor to login and retains the requested route', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const router = createAppRouter(pinia)

    await router.push('/trainer/home')

    expect(router.currentRoute.value.fullPath).toBe('/login?redirect=/trainer/home')
  })

  it('retains the current protected route when a running session is sent to login', async () => {
    localStorage.setItem('access_token', 'trainer-token')
    const pinia = createPinia()
    setActivePinia(pinia)
    const auth = useAuthStore(pinia)
    auth.user = {
      id:'u0', mobile:'13800000000', name:'训练师', avatar:'', role:'trainer',
      company_id:'c1', primary_store_id:'s1', status:'active',
    }
    const router = createAppRouter(pinia, createMemoryHistory())
    await router.push('/trainer/home?from=runtime')

    auth.logout()
    await redirectCurrentRouteToLogin(router)

    expect(router.currentRoute.value.fullPath).toBe('/login?redirect=/trainer/home?from=runtime')
  })

  it('clears the session and navigates to login with the source after a runtime 401', async () => {
    localStorage.setItem('access_token', 'company-token')
    const pinia = createPinia()
    setActivePinia(pinia)
    const auth = useAuthStore(pinia)
    const alerts = useAlertsStore(pinia)
    alerts.unreadCount = 5
    sessionStorage.setItem('registration_tracking:8','tracking-credential')
    auth.user = {
      id:'u-admin', mobile:'13900000000', name:'公司管理员', avatar:'', role:'company_admin',
      company_id:'c1', primary_store_id:null, status:'active',
    }
    const router = createAppRouter(pinia, createMemoryHistory())
    await router.push('/admin/users?status=active')
    installAuthenticationFailureHandler(pinia, router)

    await expect(apiClient.get('protected-admin-data/', {
      adapter: async (config) => {
        const response = { data:{}, status:401, statusText:'Unauthorized', headers:{}, config } as AxiosResponse
        throw new AxiosError('Unauthorized', 'ERR_BAD_REQUEST', config, undefined, response)
      },
    })).rejects.toBeInstanceOf(AxiosError)

    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/login?redirect=/admin/users?status=active'))
    expect(auth.user).toBeNull()
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
    expect(alerts.unreadCount).toBe(0)
    expect(sessionStorage.getItem('registration_tracking:8')).toBe('tracking-credential')
  })

  it('restores a persisted session and sends an administrator to the admin home', async () => {
    localStorage.setItem('access_token', 'persisted-token')
    vi.mocked(authApi.getProfile).mockResolvedValue({
      id: 'u1', mobile: '13900000000', name: '超级管理员', avatar: '',
      role: 'super_admin', company_id: null, primary_store_id: null, status: 'active',
    })
    const pinia = createPinia()
    setActivePinia(pinia)
    const router = createAppRouter(pinia)

    await router.push('/admin/organizations')

    expect(router.currentRoute.value.path).toBe('/admin/organizations')
    expect(useAuthStore(pinia).currentRole).toBe('super_admin')
  })

  it('prevents a trainer from entering an administrator route', async () => {
    localStorage.setItem('access_token', 'trainer-token')
    const pinia = createPinia()
    setActivePinia(pinia)
    const auth = useAuthStore(pinia)
    auth.user = {
      id: 'u2', mobile: '13800000000', name: '训练师', avatar: '',
      role: 'trainer', company_id: 'c1', primary_store_id: 's1', status: 'active',
    }
    const router = createAppRouter(pinia)

    await router.push('/admin/home')

    expect(router.currentRoute.value.path).toBe('/trainer/home')
  })

  it('allows a student to enter the live profile landing route', async () => {
    localStorage.setItem('access_token', 'student-token')
    const pinia = createPinia()
    setActivePinia(pinia)
    const auth = useAuthStore(pinia)
    auth.token = 'student-token'
    auth.user = { id:'s1', mobile:'13700000000', name:'学员', avatar:'', role:'student', company_id:'c1', primary_store_id:'st1', status:'active' }
    const router = createAppRouter(pinia)
    await router.push('/student/profile')
    expect(router.currentRoute.value.path).toBe('/student/profile')
  })

  it('publishes dedicated assessment create and detail routes', () => {
    const pinia = createPinia()
    const router = createAppRouter(pinia)
    const paths = router.getRoutes().map(route => route.path)
    expect(paths).toContain('/trainer/students/:id/assessments/new')
    expect(paths).toContain('/trainer/students/:id/assessments/:assessmentId')
    expect(paths).toContain('/admin/stores/:id')
    expect(paths).toContain('/admin/students/:id/assessments/:assessmentId')
    expect(paths).toContain('/trainer/students/:id/assessments/:assessmentId')
  })

  it('uses the frozen LIVE public registration paths',()=>{
    const router=createAppRouter(createPinia())
    const registration=router.resolve('/register/newyoga-local-preview')
    const result=router.resolve('/register/result/8')
    expect(registration.name).toBe('G03');expect(registration.meta.maturity).toBe('live')
    expect(registration.params.registrationSlug).toBe('newyoga-local-preview')
    expect(result.name).toBe('G04');expect(result.meta.maturity).toBe('live')
    expect(result.params.applicationId).toBe('8')
  })

  it('registers exactly 80 named page templates with role and maturity metadata', () => {
    const pinia = createPinia()
    const router = createAppRouter(pinia)
    const pages = router.getRoutes().filter(route => /^(G\d|ADM\d|T\d|S\d)/.test(String(route.name)))
    expect(new Set(pages.map(route => route.name)).size).toBe(80)
    expect(pages.every(route => Array.isArray(route.meta.roles) && route.meta.maturity)).toBe(true)
  })

  it('keeps profile, security and alerts inside every role workspace layout', () => {
    const router = createAppRouter(createPinia())
    const workspaces = [
      { area:'admin', layout:AdminLayout }, { area:'trainer', layout:TrainerLayout }, { area:'student', layout:StudentLayout },
    ]
    for (const { area, layout } of workspaces) {
      for (const [suffix, pageId] of [['profile','G05'], ['security','G06'], ['alerts','G07']]) {
        const resolved = router.resolve(`/${area}/${suffix}`)
        expect(resolved.matched).toHaveLength(2)
        expect(resolved.matched[0].components?.default).toBe(layout)
        expect(resolved.meta.pageId).toBe(pageId)
      }
    }
  })

  it('resolves supported compatibility aliases to their unique page IDs', () => {
    const router = createAppRouter(createPinia())
    expect(router.resolve('/admin/companies').name).toBe('ADM02')
    expect(router.resolve('/admin/courses').name).toBe('ADM23')
    expect(router.resolve('/trainer/courses').name).toBe('T02')
    expect(router.resolve('/student/schedule').name).toBe('S04')
  })

  it('resolves every static admin create URL to its editor instead of a detail route',()=>{
    const router=createAppRouter(createPinia())
    for(const [path,pageId] of [
      ['/admin/organizations/edit','ADM04'],
      ['/admin/stores/edit','ADM07'],
      ['/admin/rooms/edit','ADM10'],
      ['/admin/users/edit','ADM13'],
      ['/admin/course-templates/edit','ADM25'],
      ['/admin/schedules/edit','ADM28'],
    ]){
      const resolved=router.resolve(path)
      expect(resolved.name,path).toBe(`admin-${pageId.toLowerCase()}-create`)
      expect(resolved.meta.pageId,path).toBe(pageId)
    }
  })

  it('resolves all 40 ADM pages without the generic placeholder fallback', async () => {
    const router = createAppRouter(createPinia())
    for (const page of adminPages) {
      const route = router.getRoutes().find(item => item.name === page.id)
      expect(route?.components?.default, page.id).toBe(pageComponents[page.id])
    }

    const frozenLiveIds = new Set(['ADM26', 'ADM27', 'ADM28', 'ADM29', 'ADM30'])
    for (const id of frozenLiveIds) expect(router.getRoutes().find(item=>item.name===id)?.meta.maturity,id).toBe('live')
    const independentEntries = adminPages.filter(page => !frozenLiveIds.has(page.id))
    expect(independentEntries).toHaveLength(35)
    for (const page of independentEntries) {
      const loader = pageComponents[page.id]
      expect(typeof loader, page.id).toBe('function')
      const module = await (loader as () => Promise<{ default: unknown }>)()
      expect(module.default, page.id).toBeTruthy()
    }

    const detail = router.getRoutes().find(route => route.name === 'admin-assessment-detail')
    expect(detail?.components?.default).toBe(pageComponents.ADM21)
    expect(detail?.meta.pageId).toBe('ADM21')
  })

  it('uses admin-owned Phase 8 pages and keeps shared-template editors away from store managers',async()=>{
    const componentRouter=createAppRouter(createPinia(),createMemoryHistory())
    for(const id of ['ADM33','ADM34','ADM35','ADM36']){
      const route=componentRouter.getRoutes().find(item=>item.name===id)
      expect(route?.components?.default,id).toBe(pageComponents[id])
      const module=await (pageComponents[id] as () => Promise<{default:unknown}>)()
      expect(module.default,id).toBeTruthy()
    }
    const create=componentRouter.resolve('/admin/class-templates/new')
    const edit=componentRouter.resolve('/admin/class-templates/61/edit')
    expect(create.name).toBe('admin-class-template-create')
    expect(create.meta.pageId).toBe('ADM36')
    expect(create.matched.at(-1)?.components?.default).toBe(pageComponents.ADM36)
    expect(edit.name).toBe('ADM36')
    expect(edit.meta.roles).toEqual(['super_admin','company_admin'])

    localStorage.setItem('access_token','store-token')
    const pinia=createPinia();setActivePinia(pinia)
    const auth=useAuthStore(pinia);auth.token='store-token';auth.user={id:'m1',mobile:'13910000003',name:'门店经理',avatar:'',role:'store_manager',company_id:'1',primary_store_id:'2',status:'active'}
    const guarded=createAppRouter(pinia,createMemoryHistory())
    await guarded.push('/admin/class-templates')
    expect(guarded.currentRoute.value.name).toBe('ADM35')
    await guarded.push('/admin/class-templates/new')
    expect(guarded.currentRoute.value.path).toBe('/admin/home')
    await guarded.push('/admin/class-templates/61/edit')
    expect(guarded.currentRoute.value.path).toBe('/admin/home')
  })

  it('assembles Phase 8 trainer pages and the browser-accepted student record routes',async()=>{
    const router=createAppRouter(createPinia(),createMemoryHistory())
    for(const id of ['T11','T12','T13','T14','T15']){
      const route=router.getRoutes().find(item=>item.name===id)
      expect(route?.components?.default,id).toBe(pageComponents[id])
      expect(route?.meta.maturity,id).toBe('live')
      const module=await (pageComponents[id] as () => Promise<{default:unknown}>)()
      expect(module.default,id).toBeTruthy()
    }
    for(const [path,name,pageId] of [
      ['/trainer/records/create','trainer-record-create','T12'],
      ['/trainer/batch-record/21','trainer-batch-record','T12'],
      ['/trainer/class-templates/new','trainer-class-template-create','T15'],
    ]){
      const resolved=router.resolve(path)
      expect(resolved.name,path).toBe(name)
      expect(resolved.meta.pageId,path).toBe(pageId)
      expect(resolved.meta.roles,path).toEqual(['trainer'])
    }
    expect(router.resolve('/student/records').meta.maturity).toBe('live')
    expect(router.resolve('/student/records/91').meta.maturity).toBe('live')
  })

  it('keeps every browser-accepted student journey route LIVE',()=>{
    const router=createAppRouter(createPinia(),createMemoryHistory())
    expect(router.resolve('/student/assessments').meta.maturity).toBe('live')
    expect(router.resolve('/student/membership').meta.maturity).toBe('live')
    expect(router.resolve('/student/training-plans').meta.maturity).toBe('live')
    for(const path of ['/student/courses','/student/courses/8','/student/bookings','/student/bookings/8/check-in']){
      expect(router.resolve(path).meta.maturity,path).toBe('live')
    }
    for(const path of ['/student/records','/student/records/8','/student/schedule/8/feedback']){
      expect(router.resolve(path).meta.maturity,path).toBe('live')
    }
    for(const path of ['/student/reports','/student/reports/8','/student/data']){
      expect(router.resolve(path).meta.maturity,path).toBe('live')
    }
  })

  it('exposes registration review in admin navigation and keeps detail active',async()=>{
    localStorage.setItem('access_token','company-token')
    const pinia=createPinia();setActivePinia(pinia)
    const auth=useAuthStore(pinia);auth.token='company-token';auth.user={id:'u1',mobile:'13910000002',name:'公司管理员',avatar:'',role:'company_admin',company_id:'1',primary_store_id:null,status:'active'}
    const router=createAppRouter(pinia,createMemoryHistory())
    await router.push('/admin/registration-applications/8')
    const wrapper=mount(AdminLayout,{global:{plugins:[pinia,router,Vant],stubs:{RouterView:true}}})
    expect(wrapper.text()).toContain('注册审核')
    expect(wrapper.get('.admin-primary-links a.active').text()).toContain('注册审核')
    expect(router.currentRoute.value.name).toBe('ADM15')
  })
})
