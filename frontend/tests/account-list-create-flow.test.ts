import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant from 'vant'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usersApi, type AuthenticatedUser, type UserCreate, type UserRole, type UsersListParams } from '@/api/modules/auth'
import { companiesApi, emptyWeeklyBusinessHours, storesApi, type Company, type Store } from '@/api/modules/companies'
import AdminAccountsWorkspace from '@/components/admin/AdminAccountsWorkspace.vue'
import { useAuthStore } from '@/stores/auth'

vi.mock('vant',async importOriginal=>{const actual=await importOriginal<typeof import('vant')>();return{...actual,showToast:vi.fn()}})
vi.mock('@/api/modules/auth',async importOriginal=>{const actual=await importOriginal<typeof import('@/api/modules/auth')>();return{...actual,usersApi:{...actual.usersApi,getList:vi.fn(),create:vi.fn()}}})
vi.mock('@/api/modules/companies',async importOriginal=>{const actual=await importOriginal<typeof import('@/api/modules/companies')>();return{...actual,companiesApi:{...actual.companiesApi,getList:vi.fn()},storesApi:{...actual.storesApi,getList:vi.fn()}}})

const company:Company={id:'1',name:'晴空瑜伽',registration_slug:'qing-kong',contact_name:'负责人',contact_mobile:'13800000000',contract_starts_on:'2026-01-01',contract_ends_on:'2026-12-31',status:'active',first_activated_at:'2026-01-01T00:00:00Z',created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const secondCompany={...company,id:'9',name:'远山瑜伽',registration_slug:'yuan-shan'}
const store:Store={id:'2',company_id:'1',name:'中心店',address:'中心路 1 号',contact_mobile:'13800000001',business_hours:'',weekly_business_hours:emptyWeeklyBusinessHours(),status:'active',rooms:[],created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const secondStore={...store,id:'10',company_id:'9',name:'远山店'}
const blank={template:'<div />'}

function actor(role:UserRole):AuthenticatedUser{return{id:'99',mobile:'13700000000',name:'创建者',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'2':null,status:'active'}}
function created(role:UserRole):AuthenticatedUser{return{id:'88',mobile:'13900000000',name:`新${role}`,avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:['store_manager','student'].includes(role)?'2':null,status:'active'}}
function deferred<T>(){let resolve!:(value:T)=>void,reject!:(reason?:unknown)=>void;const promise=new Promise<T>((yes,no)=>{resolve=yes;reject=no});return{promise,resolve,reject}}
function httpError(status:number,code:string,message='HTTP V2 SQL internal',fields?:Record<string,unknown>){return{isAxiosError:true,response:{status,data:{error:{code,message,details:fields?{fields}:undefined}}}}}

async function setup(path:string,creator:UserRole='super_admin',state?:{organizationSetup?:boolean;companyId?:string;returnTo?:string}){
  const pinia=createPinia();setActivePinia(pinia);useAuthStore(pinia).user=actor(creator)
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/admin/users',component:blank},{path:'/admin/users/edit',component:blank},{path:'/admin/users/:id',component:blank},{path:'/admin/users/:id/edit',component:blank},{path:'/admin/organizations/:id',component:blank},
  ]})
  await router.push(state?{path,state}:path);await router.isReady()
  return{pinia,router,global:{plugins:[pinia,router,Vant]}}
}
async function editor(creator:UserRole='super_admin',state?:Record<string,unknown>){const context=await setup('/admin/users/edit',creator,state);const wrapper=mount(AdminAccountsWorkspace,{props:{mode:'editor'},global:context.global});await flushPromises();return{...context,wrapper,vm:wrapper.vm as unknown as {form:Record<string,unknown>;create:()=>Promise<void>;dirty:boolean}}}
function fill(vm:{form:Record<string,unknown>},role:UserRole){Object.assign(vm.form,{name:'新账号',mobile:'13900000000',password:'strong-pass',role,company_id:role==='super_admin'?'':'1',primary_store_id:['store_manager','student'].includes(role)?'2':'',membership_kind:'count',membership_starts_on:'2026-08-01',membership_expires_on:'2027-08-01',membership_balance:12})}

describe('F-ADMIN-02 account list and create',()=>{
  beforeEach(()=>{
    vi.clearAllMocks();vi.mocked(companiesApi.getList).mockResolvedValue([company,secondCompany]);vi.mocked(storesApi.getList).mockResolvedValue([store,secondStore]);vi.mocked(usersApi.getList).mockResolvedValue([actor('trainer')]);vi.mocked(usersApi.create).mockImplementation(async payload=>created(payload.role))
  })

  it('sends only q/role, clears filters and keeps visible data during a latest-wins refresh',async()=>{
    const {global}=await setup('/admin/users');const wrapper=mount(AdminAccountsWorkspace,{props:{mode:'list'},global});await flushPromises()
    expect(usersApi.getList).toHaveBeenCalledWith({});expect(wrapper.text()).toContain('平台全部账号')
    await wrapper.get('.account-toolbar input').setValue('  林  ');await wrapper.get('.account-toolbar select').setValue('trainer');await wrapper.get('.account-toolbar').trigger('submit');await flushPromises()
    expect(usersApi.getList).toHaveBeenLastCalledWith({q:'林',role:'trainer'})
    await wrapper.findAll('.account-toolbar button').find(button=>button.text()==='清空筛选')!.trigger('click');await flushPromises();expect(usersApi.getList).toHaveBeenLastCalledWith({})

    const oldRequest=deferred<AuthenticatedUser[]>(),newRequest=deferred<AuthenticatedUser[]>();vi.mocked(usersApi.getList).mockReturnValueOnce(oldRequest.promise).mockReturnValueOnce(newRequest.promise)
    const vm=wrapper.vm as unknown as {load:(options:{background:boolean;filters:UsersListParams})=>Promise<boolean>}
    const old=vm.load({background:true,filters:{q:'旧'}}),latest=vm.load({background:true,filters:{q:'新'}});await wrapper.vm.$nextTick()
    expect(wrapper.text()).toContain('创建者');expect(wrapper.text()).toContain('刷新中')
    newRequest.resolve([{...actor('trainer'),name:'最新账号'}]);await latest;oldRequest.resolve([{...actor('trainer'),name:'过期账号'}]);await old
    expect(wrapper.text()).toContain('最新账号');expect(wrapper.text()).not.toContain('过期账号')
  })

  it('shows exact creator role options and fixes a store manager to the JWT primary store',async()=>{
    const expectations:[UserRole,UserRole[]][]=[['super_admin',['super_admin','company_admin','store_manager','trainer','student']],['company_admin',['store_manager','trainer','student']],['store_manager',['trainer','student']]]
    for(const [creator,roles] of expectations){const {wrapper}=await editor(creator);const roleSelect=wrapper.findAll('label').find(label=>label.text().includes('唯一角色'))!.get('select');expect(roleSelect.findAll('option').map(option=>option.attributes('value'))).toEqual(roles);if(creator!=='super_admin')expect(wrapper.text()).not.toContain('目标公司');if(creator==='store_manager'){const storeSelect=wrapper.findAll('label').find(label=>label.text().includes('主门店'))!.get('select');expect(storeSelect.attributes('disabled')).toBeDefined();expect((storeSelect.element as HTMLSelectElement).value).toBe('2')}wrapper.unmount()}
  })

  it('constructs five exact target-role bodies and clears the password after consuming success',async()=>{
    const expected:Record<UserRole,UserCreate>={
      super_admin:{name:'新账号',mobile:'13900000000',password:'strong-pass',role:'super_admin',status:'active'},
      company_admin:{name:'新账号',mobile:'13900000000',password:'strong-pass',role:'company_admin',status:'active',company_id:1},
      store_manager:{name:'新账号',mobile:'13900000000',password:'strong-pass',role:'store_manager',status:'active',company_id:1,primary_store_id:2},
      trainer:{name:'新账号',mobile:'13900000000',password:'strong-pass',role:'trainer',status:'active',company_id:1,primary_store_id:null},
      student:{name:'新账号',mobile:'13900000000',password:'strong-pass',role:'student',status:'active',company_id:1,primary_store_id:2,membership_kind:'count',membership_starts_on:'2026-08-01',membership_expires_on:'2027-08-01',membership_balance:12},
    }
    for(const target of Object.keys(expected) as UserRole[]){const {wrapper,vm}=await editor();fill(vm,target);await flushPromises();await vm.create();expect(usersApi.create).toHaveBeenLastCalledWith(expected[target]);expect(vm.form.password).toBe('');wrapper.unmount()}
  })

  it('omits company overrides for tenant creators and enforces their store scope in the function',async()=>{
    const companyContext=await editor('company_admin');fill(companyContext.vm,'trainer');await companyContext.vm.create();expect(usersApi.create).toHaveBeenLastCalledWith({name:'新账号',mobile:'13900000000',password:'strong-pass',role:'trainer',status:'active',primary_store_id:null});companyContext.wrapper.unmount()
    const storeContext=await editor('store_manager');fill(storeContext.vm,'student');Object.assign(storeContext.vm.form,{company_id:'9',primary_store_id:'10'});await storeContext.vm.create();expect(usersApi.create).toHaveBeenCalledTimes(1);expect(storeContext.wrapper.text()).toContain('只能选择当前账号的主门店')
  })

  it('clears illegal hidden values on role, company and membership-kind changes',async()=>{
    const {wrapper,vm}=await editor();fill(vm,'student');await flushPromises();vm.form.membership_kind='month';await flushPromises();expect(vm.form.membership_balance).toBe(0)
    vm.form.membership_balance=20;vm.form.role='company_admin';await flushPromises();expect(vm.form.primary_store_id).toBe('');expect(vm.form.membership_balance).toBe(0);expect(vm.form.membership_expires_on).toBe('')
    vm.form.role='store_manager';vm.form.company_id='1';vm.form.primary_store_id='2';await flushPromises();vm.form.company_id='9';await flushPromises();expect(vm.form.primary_store_id).toBe('');wrapper.unmount()
  })

  it('hard-validates student membership and expresses a failed atomic POST without partial success',async()=>{
    const {wrapper,vm}=await editor();fill(vm,'student');Object.assign(vm.form,{membership_expires_on:'2026-07-01',membership_balance:1.5});await vm.create();expect(usersApi.create).not.toHaveBeenCalled();expect(wrapper.text()).toContain('到期日期不能早于开始日期');expect(wrapper.text()).toContain('非负整数')
    Object.assign(vm.form,{membership_expires_on:'2027-08-01',membership_balance:12});vi.mocked(usersApi.create).mockRejectedValueOnce({isAxiosError:true,request:{}});await vm.create();expect(wrapper.text()).toContain('账号、学员档案和初始权益均未创建');expect(wrapper.text()).not.toContain('部分成功');expect(vm.form.password).toBe('strong-pass')
  })

  it('deduplicates creation at function and button layers',async()=>{
    const request=deferred<AuthenticatedUser>();vi.mocked(usersApi.create).mockReturnValueOnce(request.promise);const {wrapper,vm}=await editor();fill(vm,'trainer');const first=vm.create();void vm.create();await flushPromises();expect(usersApi.create).toHaveBeenCalledOnce();expect(wrapper.get('button[type="submit"], form button').attributes('disabled')).toBeDefined();request.resolve(created('trainer'));await first
  })

  it('maps whitelisted 400 fields and known 409 conflicts without exposing technical backend text',async()=>{
    const first=await editor();fill(first.vm,'trainer');vi.mocked(usersApi.create).mockRejectedValueOnce(httpError(400,'serializer_internal','HTTP SQL secret',{mobile:['raw'],unknown_field:['leak']}));await first.vm.create();expect(first.wrapper.text()).toContain('请检查此项填写');expect(first.wrapper.text()).not.toMatch(/HTTP|SQL|secret|unknown_field|serializer_internal/);first.wrapper.unmount()
    const second=await editor();fill(second.vm,'trainer');vi.mocked(usersApi.create).mockRejectedValueOnce(httpError(409,'account_mobile_conflict'));await second.vm.create();expect(second.wrapper.text()).toContain('该手机号已存在');expect(second.wrapper.text()).not.toMatch(/HTTP|V2|SQL|account_mobile_conflict/);second.wrapper.unmount()
    const third=await editor();fill(third.vm,'trainer');vi.mocked(usersApi.create).mockRejectedValueOnce(httpError(409,'unknown_internal'));await third.vm.create();expect(third.wrapper.text()).toContain('账号未创建');expect(third.wrapper.text()).not.toMatch(/HTTP|V2|SQL|unknown_internal/)
  })

  it('keeps F-ADMIN-01 state locked while generic ADM13 stays selectable',async()=>{
    const state={organizationSetup:true,companyId:'1',returnTo:'/admin/organizations/1'};const locked=await editor('super_admin',state);expect(locked.wrapper.text()).toContain('角色和目标公司已锁定');const selects=locked.wrapper.findAll('select');expect(selects[0].attributes('disabled')).toBeDefined();expect(selects[1].attributes('disabled')).toBeDefined();locked.wrapper.unmount()
    const generic=await editor();expect(generic.wrapper.text()).not.toContain('角色和目标公司已锁定');expect(generic.wrapper.findAll('label').find(label=>label.text().includes('唯一角色'))!.get('select').attributes('disabled')).toBeUndefined()
  })

  it('makes an unavailable edit route perform zero data or mutation requests',async()=>{
    const {global}=await setup('/admin/users/8/edit');const wrapper=mount(AdminAccountsWorkspace,{props:{mode:'editor'},global});await flushPromises();expect(wrapper.text()).toContain('账号编辑暂未开放');expect(companiesApi.getList).not.toHaveBeenCalled();expect(storesApi.getList).not.toHaveBeenCalled();expect(usersApi.getList).not.toHaveBeenCalled();expect(usersApi.create).not.toHaveBeenCalled()
  })

  it('protects a dirty create form on route leave and beforeunload',async()=>{
    const pinia=createPinia();setActivePinia(pinia);useAuthStore(pinia).user=actor('super_admin');const router=createRouter({history:createMemoryHistory(),routes:[{path:'/admin/users/edit',component:AdminAccountsWorkspace,props:{mode:'editor'}},{path:'/admin/users',component:blank}]});await router.push('/admin/users/edit');await router.isReady();const host=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant]}});await flushPromises();await host.get('input').setValue('未提交账号')
    const unload=new Event('beforeunload',{cancelable:true});window.dispatchEvent(unload);expect(unload.defaultPrevented).toBe(true);const confirm=vi.spyOn(window,'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);await router.push('/admin/users');expect(router.currentRoute.value.path).toBe('/admin/users/edit');await router.push('/admin/users');expect(router.currentRoute.value.path).toBe('/admin/users');expect(confirm).toHaveBeenCalledTimes(2)
  })
})
