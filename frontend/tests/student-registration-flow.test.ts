import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'

import { registrationApi } from '@/api/modules/registration'
import { authApi } from '@/api/modules/auth'
import { createAppRouter } from '@/router'
import { useAuthStore } from '@/stores/auth'
import RegistrationResultView from '@/views/auth/RegistrationResultView.vue'
import RegistrationView from '@/views/auth/RegistrationView.vue'

async function mountRegistration(path='/register/newyoga') {
  const pinia=createPinia();setActivePinia(pinia)
  const router=createAppRouter(pinia,createMemoryHistory())
  await router.push(path)
  const wrapper=mount(RegistrationView,{global:{plugins:[pinia,router]}})
  return {wrapper,router,pinia}
}

async function fillValidForm(wrapper:ReturnType<typeof mount>){
  await wrapper.get('[data-testid="registration-store"]').setValue('3')
  await wrapper.get('[data-testid="registration-mobile"]').setValue('13700000000')
  await wrapper.get('[data-testid="registration-name"]').setValue('学员甲')
  await wrapper.get('[data-testid="registration-password"]').setValue('password1')
  await wrapper.get('[data-testid="registration-confirm"]').setValue('password1')
  await wrapper.get('input[type="checkbox"]').setValue(true)
}

async function mountResult(id='8'){
  const pinia=createPinia();setActivePinia(pinia)
  const router=createAppRouter(pinia,createMemoryHistory());await router.push(`/register/result/${id}`)
  return mount(RegistrationResultView,{global:{plugins:[pinia,router]}})
}

describe('student registration flow',()=>{
  afterEach(()=>{vi.restoreAllMocks();sessionStorage.clear();localStorage.clear()})

  it('renders explicit loading, empty and ready entry states',async()=>{
    let release!: (value:{registration_slug:string;company_name:string;stores:Array<{id:string;name:string}>})=>void
    vi.spyOn(registrationApi,'getEntry').mockReturnValue(new Promise(resolve=>{release=resolve}))
    const {wrapper}=await mountRegistration()
    expect(wrapper.get('[data-entry-state="loading"]').text()).toContain('正在确认注册入口')
    expect(wrapper.find('form').exists()).toBe(false)

    release({registration_slug:'newyoga',company_name:'新瑜伽',stores:[]})
    await flushPromises()
    expect(wrapper.get('[data-entry-state="empty"]').text()).toContain('暂无可用于注册的门店')
    expect(wrapper.find('form').exists()).toBe(false)

    vi.mocked(registrationApi.getEntry).mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    await wrapper.get('[data-testid="retry-entry"]').trigger('click')
    await flushPromises()
    expect(wrapper.get('[data-entry-state="ready"]').text()).toContain('新瑜伽')
    expect(wrapper.find('form').exists()).toBe(true)
  })

  it.each([
    [404,'resource_not_found','注册链接不存在或已失效'],
    [409,'company_not_operational','注册入口当前不可用'],
  ])('blocks the form for an unavailable entry after HTTP %s',async(status,code,message)=>{
    vi.spyOn(registrationApi,'getEntry').mockRejectedValue({isAxiosError:true,response:{status,data:{error:{code,message:'technical message'}}}})
    const {wrapper}=await mountRegistration()
    await flushPromises()
    expect(wrapper.get('[data-entry-state="unavailable"]').text()).toContain(message)
    expect(wrapper.text()).not.toContain(code)
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('deduplicates concurrent entry confirmations',async()=>{
    let release!: (value:{registration_slug:string;company_name:string;stores:Array<{id:string;name:string}>})=>void
    const getEntry=vi.spyOn(registrationApi,'getEntry')
      .mockRejectedValueOnce({isAxiosError:true,response:{status:404,data:{error:{code:'resource_not_found'}}}})
      .mockReturnValueOnce(new Promise(resolve=>{release=resolve}))
    const {wrapper}=await mountRegistration()
    await flushPromises()
    const retry=wrapper.get('[data-testid="retry-entry"]')
    await Promise.all([retry.trigger('click'),retry.trigger('click')])
    expect(getEntry).toHaveBeenCalledTimes(2)
    expect(wrapper.get('[data-entry-state="loading"]').text()).toContain('正在确认')
    release({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]});await flushPromises()
  })

  it('focuses and scrolls the first local registration error with a stable ARIA relationship',async()=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    const scrollIntoView=vi.fn()
    const originalScrollIntoView=HTMLElement.prototype.scrollIntoView
    Object.defineProperty(HTMLElement.prototype,'scrollIntoView',{configurable:true,value:scrollIntoView})
    const pinia=createPinia();setActivePinia(pinia)
    const router=createAppRouter(pinia,createMemoryHistory());await router.push('/register/newyoga')
    const wrapper=mount(RegistrationView,{attachTo:document.body,global:{plugins:[pinia,router]}})
    try{
      await flushPromises()
      const submit=wrapper.get('.submit-button');(submit.element as HTMLButtonElement).focus()
      await wrapper.get('form').trigger('submit');await flushPromises()
      const store=wrapper.get('[data-testid="registration-store"]')
      expect(document.activeElement).toBe(store.element)
      expect(scrollIntoView).toHaveBeenCalledWith({behavior:'smooth',block:'center'})
      expect(store.attributes('aria-invalid')).toBe('true')
      expect(store.attributes('aria-describedby')).toBe('registration-home-store-error')
      expect(wrapper.get('#registration-home-store-error').text()).toBe('请选择所属门店')
      expect(wrapper.get('[data-testid="registration-mobile"]').attributes('aria-invalid')).toBe('true')
      expect(wrapper.get('[data-testid="registration-mobile"]').attributes('aria-describedby')).toBe('registration-mobile-error')
    }finally{
      wrapper.unmount()
      if(originalScrollIntoView)Object.defineProperty(HTMLElement.prototype,'scrollIntoView',{configurable:true,value:originalScrollIntoView})
      else delete (HTMLElement.prototype as {scrollIntoView?:unknown}).scrollIntoView
    }
  })

  it('deduplicates submit, stores only the session token, and clears page passwords',async()=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    let release!: (value:{id:string;status:'pending';tracking_token:string;created_at:string})=>void
    const submit=vi.spyOn(registrationApi,'submit').mockReturnValue(new Promise(resolve=>{release=resolve}))
    localStorage.setItem('unrelated','keep')
    const {wrapper,router}=await mountRegistration();await flushPromises();await fillValidForm(wrapper)
    await Promise.all([wrapper.get('form').trigger('submit'),wrapper.get('form').trigger('submit')])
    expect(submit).toHaveBeenCalledOnce();expect(wrapper.get('.submit-button').attributes()).toHaveProperty('disabled')
    expect(submit).toHaveBeenCalledWith({registration_slug:'newyoga',home_store_id:3,mobile:'13700000000',name:'学员甲',password:'password1'})
    release({id:'8',status:'pending',tracking_token:'private-token',created_at:'2026-08-26T00:00:00Z'});await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/register/result/8')
    expect(sessionStorage.getItem('registration_tracking:8')).toBe('private-token')
    expect(localStorage.getItem('unrelated')).toBe('keep')
    expect(router.currentRoute.value.fullPath).not.toContain('private-token')
    expect((wrapper.get('[data-testid="registration-password"]').element as HTMLInputElement).value).toBe('')
  })

  it.each([
    ['registration_already_pending','该手机号已有待审核申请'],
    ['account_already_exists','该手机号已经注册'],
  ])('whitelists field errors and maps conflict %s without exposing technical codes',async(code,expected)=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    vi.spyOn(registrationApi,'submit').mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code,message:'raw technical',details:{fields:{mobile:[{message:'该手机号格式不可用'}],company_id:[{message:'不得显示'}]}}}}}})
    const {wrapper}=await mountRegistration();await flushPromises();await fillValidForm(wrapper);await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain(expected)
    expect(wrapper.text()).toContain('该手机号格式不可用')
    expect(wrapper.text()).not.toContain('registration_already_pending');expect(wrapper.text()).not.toContain('raw technical');expect(wrapper.text()).not.toContain('不得显示')
  })

  it('refills only whitelisted fields from an HTTP 400 details.fields envelope',async()=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    vi.spyOn(registrationApi,'submit').mockRejectedValue({isAxiosError:true,response:{status:400,data:{error:{code:'validation_error',message:'raw validation',details:{fields:{mobile:[{message:'该手机号不可用'}],name:['姓名需要修正'],password:[{message:'密码不符合要求'}],home_store_id:['请选择其他门店'],company_id:['不得显示的租户字段'],tracking_token:['不得显示的查询字段']}}}}}})
    const {wrapper}=await mountRegistration();await flushPromises();await fillValidForm(wrapper);await wrapper.get('form').trigger('submit');await flushPromises()
    for(const message of ['该手机号不可用','姓名需要修正','密码不符合要求','请选择其他门店'])expect(wrapper.text()).toContain(message)
    expect(wrapper.text()).not.toContain('不得显示');expect(wrapper.text()).not.toContain('validation_error');expect(wrapper.text()).not.toContain('raw validation')
  })

  it('reuses stable field ARIA and first-error focus for server validation failures',async()=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    vi.spyOn(registrationApi,'submit').mockRejectedValue({isAxiosError:true,response:{status:400,data:{error:{code:'validation_error',details:{fields:{mobile:['手机号已被占用'],name:['姓名需要修正']}}}}}})
    const scrollIntoView=vi.fn(),originalScrollIntoView=HTMLElement.prototype.scrollIntoView
    Object.defineProperty(HTMLElement.prototype,'scrollIntoView',{configurable:true,value:scrollIntoView})
    const pinia=createPinia();setActivePinia(pinia);const router=createAppRouter(pinia,createMemoryHistory());await router.push('/register/newyoga')
    const wrapper=mount(RegistrationView,{attachTo:document.body,global:{plugins:[pinia,router]}})
    try{
      await flushPromises();await fillValidForm(wrapper);await wrapper.get('form').trigger('submit');await flushPromises()
      const mobile=wrapper.get('[data-testid="registration-mobile"]'),name=wrapper.get('[data-testid="registration-name"]')
      expect(document.activeElement).toBe(mobile.element)
      expect(scrollIntoView).toHaveBeenCalledWith({behavior:'smooth',block:'center'})
      expect(mobile.attributes('aria-invalid')).toBe('true');expect(mobile.attributes('aria-describedby')).toBe('registration-mobile-error')
      expect(name.attributes('aria-invalid')).toBe('true');expect(name.attributes('aria-describedby')).toBe('registration-name-error')
      expect(wrapper.get('[data-testid="registration-password"]').attributes('aria-invalid')).toBeUndefined()
      expect(wrapper.get('#registration-mobile-error').text()).toBe('手机号已被占用')
    }finally{
      wrapper.unmount()
      if(originalScrollIntoView)Object.defineProperty(HTMLElement.prototype,'scrollIntoView',{configurable:true,value:originalScrollIntoView})
      else delete (HTMLElement.prototype as {scrollIntoView?:unknown}).scrollIntoView
    }
  })

  it.each([
    [{isAxiosError:true,request:{}},'无法连接服务器'],
    [{isAxiosError:true,response:{status:500,data:{error:{code:'internal_secret'}}}},'服务暂时不可用'],
    [{isAxiosError:true,response:{status:400,data:{error:{code:'unknown_technical'}}}},'请核对信息后重试'],
  ])('uses a safe submit fallback for network, server, and unknown errors',async(error,expected)=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    vi.spyOn(registrationApi,'submit').mockRejectedValue(error)
    const {wrapper}=await mountRegistration();await flushPromises();await fillValidForm(wrapper);await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain(expected);expect(wrapper.text()).not.toContain('internal_secret');expect(wrapper.text()).not.toContain('unknown_technical')
  })

  it.each([
    ['home_store_disabled','所选门店当前不可用于注册'],
    ['home_store_not_operational','所选门店当前不可运营'],
    ['company_not_operational','所属公司当前不可运营'],
  ])('turns submit race %s into an unavailable entry',async(code,expected)=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    vi.spyOn(registrationApi,'submit').mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code}}}})
    const {wrapper}=await mountRegistration();await flushPromises();await fillValidForm(wrapper);await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.get('[data-entry-state="unavailable"]').text()).toContain(expected);expect(wrapper.find('form').exists()).toBe(false)
  })

  it('uses the same unrecoverable result for missing token and a 404, clearing terminal credentials',async()=>{
    const getResult=vi.spyOn(registrationApi,'getResult')
    const missing=await mountResult();await flushPromises()
    const expected=missing.get('[data-result-state="unrecoverable"]').text()
    expect(missing.find('form').exists()).toBe(false);expect(missing.find('input').exists()).toBe(false);expect(getResult).not.toHaveBeenCalled()
    sessionStorage.setItem('registration_tracking:8','wrong-token')
    getResult.mockRejectedValue({isAxiosError:true,response:{status:404,data:{error:{code:'resource_not_found'}}}})
    const wrong=await mountResult();await flushPromises()
    expect(wrong.get('[data-result-state="unrecoverable"]').text()).toBe(expected)
    expect(sessionStorage.getItem('registration_tracking:8')).toBeNull();expect(wrong.text()).not.toContain('resource_not_found')
  })

  it('keeps the token for pending and retryable failures, and deduplicates retry',async()=>{
    sessionStorage.setItem('registration_tracking:8','private-token')
    const getResult=vi.spyOn(registrationApi,'getResult').mockRejectedValueOnce({isAxiosError:true,request:{}})
    const wrapper=await mountResult();await flushPromises()
    expect(wrapper.get('[data-result-state="retryable"]').text()).toContain('检查网络')
    expect(sessionStorage.getItem('registration_tracking:8')).toBe('private-token')
    let release!: (value:{id:string;status:'pending';company_name:string;home_store_name:string;reviewed_at:null;rejection_reason:string;can_login:boolean})=>void
    getResult.mockReturnValueOnce(new Promise(resolve=>{release=resolve}))
    const retry=wrapper.get('[data-testid="retry-result"]');await Promise.all([retry.trigger('click'),retry.trigger('click')])
    expect(getResult).toHaveBeenCalledTimes(2);expect(wrapper.get('[data-result-state="loading"]')).toBeTruthy()
    release({id:'8',status:'pending',company_name:'新瑜伽',home_store_name:'中心店',reviewed_at:null,rejection_reason:'',can_login:false});await flushPromises()
  })

  it.each([
    ['pending',true,true,false],['approved',true,false,true],['approved',false,false,false],['rejected',true,false,false],
  ] as const)('gates login and token cleanup for %s / can_login=%s',async(status,canLogin,keepsToken,showsLogin)=>{
    sessionStorage.setItem('registration_tracking:8','private-token')
    vi.spyOn(registrationApi,'getResult').mockResolvedValue({id:'8',status,company_name:'新瑜伽',home_store_name:'中心店',reviewed_at:null,rejection_reason:status==='rejected'?'资料不符':'',can_login:canLogin})
    const wrapper=await mountResult();await flushPromises()
    expect(wrapper.find('.login-link').exists()).toBe(showsLogin)
    expect(sessionStorage.getItem('registration_tracking:8')!==null).toBe(keepsToken)
  })

  it('allows only authenticated administrators to open an explicit readonly preview',async()=>{
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    const submit=vi.spyOn(registrationApi,'submit')
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia)
    auth.user={id:'1',mobile:'13800000000',name:'管理员',avatar:'',role:'company_admin',company_id:'1',primary_store_id:null,status:'active'}
    const router=createAppRouter(pinia,createMemoryHistory());await router.push('/register/newyoga?preview=1')
    const wrapper=mount(RegistrationView,{global:{plugins:[pinia,router]}});await flushPromises()
    expect(router.currentRoute.value.name).toBe('G03');expect(wrapper.get('[data-preview-mode="readonly"]').text()).toContain('不能提交')
    expect(wrapper.find('.submit-button').exists()).toBe(false);await wrapper.get('form').trigger('submit');expect(submit).not.toHaveBeenCalled()
  })

  it('restores a persisted administrator before opening a cold-start readonly preview',async()=>{
    localStorage.setItem('access_token','persisted-access')
    const profile=vi.spyOn(authApi,'getProfile').mockResolvedValue({id:'1',mobile:'13800000000',name:'管理员',avatar:'',role:'company_admin',company_id:'1',primary_store_id:null,status:'active'})
    vi.spyOn(registrationApi,'getEntry').mockResolvedValue({registration_slug:'newyoga',company_name:'新瑜伽',stores:[{id:'3',name:'中心店'}]})
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia)
    expect(auth.user).toBeNull();expect(auth.token).toBe('persisted-access')
    const router=createAppRouter(pinia,createMemoryHistory());await router.push('/register/newyoga?preview=1')
    const wrapper=mount(RegistrationView,{global:{plugins:[pinia,router]}});await flushPromises()
    expect(profile).toHaveBeenCalledOnce();expect(auth.user?.role).toBe('company_admin');expect(router.currentRoute.value.name).toBe('G03')
    expect(wrapper.get('[data-preview-mode="readonly"]').text()).toContain('不能提交');expect(wrapper.find('.submit-button').exists()).toBe(false)
  })

  it('does not loosen public registration routes for non-admin users or normal links',async()=>{
    const publicPinia=createPinia();setActivePinia(publicPinia);const publicRouter=createAppRouter(publicPinia,createMemoryHistory())
    await publicRouter.push('/register/newyoga?preview=1')
    expect(publicRouter.currentRoute.value.path).toBe('/login');expect(publicRouter.currentRoute.value.query.redirect).toBe('/register/newyoga?preview=1')
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia)
    auth.token='access-token';auth.user={id:'2',mobile:'13800000002',name:'训练师',avatar:'',role:'trainer',company_id:'1',primary_store_id:'2',status:'active'}
    const router=createAppRouter(pinia,createMemoryHistory());await router.push('/register/newyoga?preview=1')
    expect(router.currentRoute.value.fullPath).toBe('/trainer/home')
    auth.user={...auth.user,role:'company_admin'}
    await router.push('/register/newyoga')
    expect(router.currentRoute.value.fullPath).toBe('/admin/home')
  })
})
