import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant from 'vant'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'

import { authApi } from '@/api/modules/auth'
import type { UserRole } from '@/api/modules/auth'
import { createAppRouter } from '@/router'
import LoginView from '@/views/auth/Login.vue'

describe('login page', () => {
  afterEach(() => vi.restoreAllMocks())

  it('validates the mobile number before sending credentials', async () => {
    const login = vi.spyOn(authApi, 'login')
    const pinia = createPinia()
    setActivePinia(pinia)
    const router = createAppRouter(pinia, createMemoryHistory())
    await router.push('/login')
    const wrapper = mount(LoginView, { attachTo:document.body, global: { plugins: [pinia, router, Vant] } })

    await wrapper.get('[data-testid="mobile-input"] input').setValue('123')
    const submit = wrapper.get('button[type="submit"]')
    ;(submit.element as HTMLButtonElement).focus()
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(login).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('请输入11位手机号')
    const mobile = wrapper.get('[data-testid="mobile-input"] input')
    expect(document.activeElement).toBe(mobile.element)
    expect(mobile.attributes('aria-invalid')).toBe('true')
    expect(mobile.attributes('aria-describedby')).toBe('login-field-error')
    expect(wrapper.get('#login-field-error').attributes('role')).toBe('alert')
    wrapper.unmount()
  })

  it('focuses and describes the empty password without marking the valid mobile field', async()=>{
    const login=vi.spyOn(authApi,'login'),pinia=createPinia();setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory());await router.push('/login')
    const wrapper=mount(LoginView,{attachTo:document.body,global:{plugins:[pinia,router,Vant]}})
    const mobile=wrapper.get('[data-testid="mobile-input"] input'),password=wrapper.get('[data-testid="password-input"] input')
    await mobile.setValue('13700000000');(wrapper.get('button[type="submit"]').element as HTMLButtonElement).focus()
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(login).not.toHaveBeenCalled();expect(document.activeElement).toBe(password.element)
    expect(password.attributes('aria-invalid')).toBe('true');expect(password.attributes('aria-describedby')).toBe('login-field-error')
    expect(mobile.attributes('aria-invalid')).toBeUndefined();expect(mobile.attributes('aria-describedby')).toBeUndefined()
    expect(wrapper.get('#login-field-error').text()).toBe('请输入密码');wrapper.unmount()
  })

  it.each<[UserRole, string]>([
    ['super_admin', '/admin/home'],
    ['company_admin', '/admin/home'],
    ['store_manager', '/admin/home'],
    ['trainer', '/trainer/home'],
    ['student', '/student/home'],
  ])('logs a %s in to its live role home', async (role, expectedPath) => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      access: 'access', refresh: 'refresh',
      user: {
        id: 'u3', mobile: '13700000000', name: '登录用户', avatar: '', role,
        company_id: role === 'super_admin' ? null : 'c1', primary_store_id: role === 'super_admin' ? null : 's1', status: 'active',
      },
    })
    const pinia = createPinia()
    setActivePinia(pinia)
    const router = createAppRouter(pinia, createMemoryHistory())
    await router.push('/login')
    const wrapper = mount(LoginView, { global: { plugins: [pinia, router, Vant] } })

    await wrapper.get('[data-testid="mobile-input"] input').setValue('13700000000')
    await wrapper.get('[data-testid="password-input"] input').setValue('correct-password')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe(expectedPath), { timeout: 5000 })
  })

  it('returns to the requested route after login when the role is still allowed', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      access: 'access', refresh: 'refresh',
      user: { id:'u4', mobile:'13700000000', name:'训练师', avatar:'', role:'trainer', company_id:'c1', primary_store_id:'s1', status:'active' },
    })
    const pinia=createPinia(); setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory())
    await router.push('/trainer/home')
    expect(router.currentRoute.value.fullPath).toBe('/login?redirect=/trainer/home')
    const wrapper=mount(LoginView,{global:{plugins:[pinia,router,Vant]}})
    await wrapper.get('[data-testid="mobile-input"] input').setValue('13700000000')
    await wrapper.get('[data-testid="password-input"] input').setValue('password')
    await wrapper.get('form').trigger('submit'); await flushPromises()
    await vi.waitFor(()=>expect(router.currentRoute.value.path).toBe('/trainer/home'))
  })

  it('falls back to the role home when the requested route is not allowed', async () => {
    vi.spyOn(authApi, 'login').mockResolvedValue({
      access: 'access', refresh: 'refresh',
      user: { id:'u5', mobile:'13700000000', name:'训练师', avatar:'', role:'trainer', company_id:'c1', primary_store_id:'s1', status:'active' },
    })
    const pinia=createPinia(); setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory())
    await router.push('/admin/organizations')
    expect(router.currentRoute.value.fullPath).toBe('/login?redirect=/admin/organizations')
    const wrapper=mount(LoginView,{global:{plugins:[pinia,router,Vant]}})
    await wrapper.get('[data-testid="mobile-input"] input').setValue('13700000000')
    await wrapper.get('[data-testid="password-input"] input').setValue('password')
    await wrapper.get('form').trigger('submit'); await flushPromises()
    await vi.waitFor(()=>expect(router.currentRoute.value.path).toBe('/trainer/home'))
  })

  it('submits credentials only once while a login request is pending', async () => {
    const login = vi.spyOn(authApi, 'login').mockReturnValue(new Promise(() => {}))
    const pinia = createPinia()
    setActivePinia(pinia)
    const router = createAppRouter(pinia, createMemoryHistory())
    await router.push('/login')
    const wrapper = mount(LoginView, { global: { plugins: [pinia, router, Vant] } })
    await wrapper.get('[data-testid="mobile-input"] input').setValue('13700000000')
    await wrapper.get('[data-testid="password-input"] input').setValue('correct-password')

    await Promise.all([
      wrapper.get('form').trigger('submit'),
      wrapper.get('form').trigger('submit'),
    ])

    expect(login).toHaveBeenCalledOnce()
    expect(wrapper.get('button[type="submit"]').attributes()).toHaveProperty('disabled')
  })

  it.each([
    ['account_disabled', '账号已停用，请联系管理员'],
    ['invalid_credentials', '手机号或密码错误'],
    ['future_login_error', '登录请求失败，请稍后重试'],
  ])('maps the 401 error code %s to a safe login message', async (code, message) => {
    vi.spyOn(authApi, 'login').mockRejectedValue({
      isAxiosError:true,
      response:{ status:401, data:{ error:{ code } } },
    })
    const pinia=createPinia(); setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory()); await router.push('/login')
    const wrapper=mount(LoginView,{global:{plugins:[pinia,router,Vant]}})
    await wrapper.get('[data-testid="mobile-input"] input').setValue('13700000000')
    await wrapper.get('[data-testid="password-input"] input').setValue('password')
    await wrapper.get('form').trigger('submit'); await flushPromises()
    expect(wrapper.get('[role="alert"]').text()).toBe(message)
    expect(wrapper.text()).not.toContain(code)
  })

  it.each([
    [403, '账号已停用或无权登录，请联系管理员'],
    [500, '服务暂时不可用，请稍后重试'],
  ])('reports HTTP %s with the existing login semantics', async (status, message) => {
    vi.spyOn(authApi, 'login').mockRejectedValue({ isAxiosError:true, response:{ status } })
    const pinia=createPinia(); setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory()); await router.push('/login')
    const wrapper=mount(LoginView,{global:{plugins:[pinia,router,Vant]}})
    await wrapper.get('[data-testid="mobile-input"] input').setValue('13700000000')
    await wrapper.get('[data-testid="password-input"] input').setValue('password')
    await wrapper.get('form').trigger('submit'); await flushPromises()
    expect(wrapper.get('[role="alert"]').text()).toBe(message)
  })

  it('does not misreport an unreachable backend as invalid credentials', async () => {
    vi.spyOn(authApi, 'login').mockRejectedValue({ isAxiosError:true, request:{} })
    const pinia=createPinia(); setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory()); await router.push('/login')
    const wrapper=mount(LoginView,{global:{plugins:[pinia,router,Vant]}})
    await wrapper.get('[data-testid="mobile-input"] input').setValue('13700000000')
    await wrapper.get('[data-testid="password-input"] input').setValue('password')
    await wrapper.get('form').trigger('submit'); await flushPromises()
    expect(wrapper.get('[role="alert"]').text()).toBe('无法连接服务器，请检查网络后重试')
    expect(wrapper.get('[role="alert"]').attributes('id')).toBe('login-general-error')
    for(const selector of ['[data-testid="mobile-input"] input','[data-testid="password-input"] input']){
      expect(wrapper.get(selector).attributes('aria-invalid')).toBeUndefined()
      expect(wrapper.get(selector).attributes('aria-describedby')).toBeUndefined()
    }
  })
})
