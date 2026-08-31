import { mount } from '@vue/test-utils'
import { createPinia } from 'pinia'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'

import { createAppRouter, pageComponents } from '@/router'
import { registrationApi, registrationTrackingKey } from '@/api/modules/registration'
import RegistrationResultView from '@/views/auth/RegistrationResultView.vue'
import RegistrationView from '@/views/auth/RegistrationView.vue'
import loginSource from '@/views/auth/Login.vue?raw'
import registrationSource from '@/views/auth/RegistrationView.vue?raw'

function relativeLuminance(hex:string){
  const channels=hex.slice(1).match(/.{2}/g)!.map(value=>parseInt(value,16)/255).map(value=>value<=.04045?value/12.92:((value+.055)/1.055)**2.4)
  return .2126*channels[0]+.7152*channels[1]+.0722*channels[2]
}

function contrast(left:string,right:string){
  const [bright,dark]=[relativeLuminance(left),relativeLuminance(right)].sort((a,b)=>b-a)
  return (bright+.05)/(dark+.05)
}

async function publicMount(component: object, path: string) {
  const pinia=createPinia()
  const router=createAppRouter(pinia,createMemoryHistory())
  await router.push(path)
  return {wrapper:mount(component,{global:{plugins:[pinia,router]}}),router}
}

describe('public authentication pages', () => {
  afterEach(()=>{vi.restoreAllMocks();sessionStorage.clear()})
  it('keeps every G01-G07 route on a dedicated page component', async () => {
    const pinia=createPinia(), router=createAppRouter(pinia,createMemoryHistory())
    for(let index=1;index<=7;index++){
      const id=`G${String(index).padStart(2,'0')}`
      const route=router.getRoutes().find(item=>item.name===id)
      expect(route?.components?.default,id).toBe(pageComponents[id])
      const module=await (pageComponents[id] as () => Promise<{default:unknown}>)()
      expect(module.default,id).toBeTruthy()
    }
  })

  it('blocks the registration form when the organization entry is unavailable', async () => {
    vi.spyOn(registrationApi,'getEntry').mockRejectedValue({isAxiosError:true,response:{status:404,data:{error:{message:'注册链接不存在'}}}})
    const {wrapper}=await publicMount(RegistrationView,'/register/missing')
    await vi.waitFor(()=>expect(wrapper.get('[data-entry-state="unavailable"]').text()).toContain('注册链接不存在或已失效'))
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('keeps public auth small copy readable and the mobile registration targets stable',async()=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    const {wrapper}=await publicMount(RegistrationView,'/register/newyoga')
    await vi.waitFor(()=>expect(wrapper.get('[data-entry-state="ready"]')).toBeTruthy())
    expect(wrapper.get('[data-testid="registration-title-tail"]').text()).toBe('训练空间')
    expect(registrationSource).toMatch(/\.registration-title-tail\{[^}]*white-space:nowrap/)
    expect(registrationSource).toMatch(/\.agreement\{[^}]*min-height:44px/)
    for(const source of [loginSource,registrationSource]){
      const muted=source.match(/--auth-muted:\s*(#[0-9a-f]{6})/i)?.[1]
      const placeholder=source.match(/--auth-placeholder:\s*(#[0-9a-f]{6})/i)?.[1]
      expect(muted).toBeTruthy();expect(placeholder).toBeTruthy()
      expect(contrast(muted!,'#ffffff')).toBeGreaterThanOrEqual(4.5)
      expect(contrast(placeholder!,'#ffffff')).toBeGreaterThanOrEqual(4.5)
    }
  })

  it('does not expose editable lookup credentials when the route or token is invalid', async () => {
    const {wrapper}=await publicMount(RegistrationResultView,'/register/result/invalid')
    await vi.waitFor(()=>expect(wrapper.get('[data-result-state="unrecoverable"]').text()).toContain('无法恢复'))
    expect(wrapper.find('form').exists()).toBe(false)
    expect(wrapper.find('input').exists()).toBe(false)
    expect(wrapper.text()).toContain('待审核')
    expect(wrapper.text()).toContain('已通过或已拒绝')
  })

  it('resolves organization context and submits the exact public contract',async()=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    vi.spyOn(registrationApi,'submit').mockResolvedValue({id:'8',status:'pending',tracking_token:'secret-token',created_at:'2026-08-26T00:00:00Z'})
    const {wrapper,router}=await publicMount(RegistrationView,'/register/newyoga')
    await vi.waitFor(()=>expect(wrapper.text()).toContain('新瑜伽'))
    await wrapper.get('select').setValue('3')
    await wrapper.get('[data-testid="registration-mobile"]').setValue('13700000000');await wrapper.get('[data-testid="registration-name"]').setValue('学员甲');await wrapper.get('[data-testid="registration-password"]').setValue('password1');await wrapper.get('[data-testid="registration-confirm"]').setValue('password1');await wrapper.get('input[type="checkbox"]').setValue(true)
    await wrapper.get('form').trigger('submit')
    await vi.waitFor(()=>expect(router.currentRoute.value.fullPath).toBe('/register/result/8'))
    expect(registrationApi.submit).toHaveBeenCalledWith({registration_slug:'newyoga',home_store_id:3,mobile:'13700000000',name:'学员甲',password:'password1'})
    expect(sessionStorage.getItem(registrationTrackingKey('8'))).toBe('secret-token')
  })

  it('queries and renders a real approved result with the one-time tracking token',async()=>{
    sessionStorage.setItem(registrationTrackingKey('8'),'secret-token')
    vi.spyOn(registrationApi,'getResult').mockResolvedValue({id:'8',status:'approved',company_name:'新瑜伽',home_store_name:'中心店',reviewed_at:'2026-08-26T01:00:00Z',rejection_reason:'',can_login:true})
    const {wrapper}=await publicMount(RegistrationResultView,'/register/result/8')
    await vi.waitFor(()=>expect(wrapper.text()).toContain('已通过'))
    expect(registrationApi.getResult).toHaveBeenCalledWith('8','secret-token')
    expect(wrapper.text()).toContain('账号已启用，前往登录')
  })
})
