import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant, { showConfirmDialog } from 'vant'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usersApi, type AuthenticatedUser, type UserRole } from '@/api/modules/auth'
import { companiesApi, emptyWeeklyBusinessHours, roomsApi, storesApi, type Company, type Room, type Store } from '@/api/modules/companies'
import AdminAccountsWorkspace from '@/components/admin/AdminAccountsWorkspace.vue'
import AdminOrganizationWorkspace from '@/components/admin/AdminOrganizationWorkspace.vue'
import WeeklyBusinessHoursEditor from '@/components/domain/WeeklyBusinessHoursEditor.vue'
import AdminLayout from '@/layouts/AdminLayout.vue'
import { adminPages } from '@/router/pageRegistry'
import { useAuthStore } from '@/stores/auth'

vi.mock('vant', async importOriginal => {
  const actual=await importOriginal<typeof import('vant')>()
  return {...actual,showConfirmDialog:vi.fn(),showToast:vi.fn()}
})
vi.mock('@/api/modules/companies', async importOriginal => {
  const actual=await importOriginal<typeof import('@/api/modules/companies')>()
  return {...actual,companiesApi:{...actual.companiesApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()},storesApi:{...actual.storesApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()},roomsApi:{...actual.roomsApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()}}
})
vi.mock('@/api/modules/auth', async importOriginal => {
  const actual=await importOriginal<typeof import('@/api/modules/auth')>()
  return {...actual,usersApi:{...actual.usersApi,getList:vi.fn(),create:vi.fn()}}
})

const company:Company={id:'1',name:'晴空瑜伽',registration_slug:'qing-kong',contact_name:'负责人',contact_mobile:'13800000000',contract_starts_on:'2026-01-01',contract_ends_on:'2026-12-31',status:'disabled',first_activated_at:null,created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const store:Store={id:'2',company_id:'1',name:'中心店',address:'中心路 1 号',contact_mobile:'13800000001',business_hours:'',weekly_business_hours:emptyWeeklyBusinessHours(),status:'active',rooms:[],created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const room:Room={id:'3',company_id:'1',store_id:'2',name:'阳光教室',capacity:8,facilities:['瑜伽垫'],status:'active'}
const administrator:AuthenticatedUser={id:'8',mobile:'13900000000',name:'公司管理员',avatar:'',role:'company_admin',company_id:'1',primary_store_id:null,status:'active'}
const blank={template:'<div />'}

function deferred<T>(){let resolve!:(value:T)=>void,reject!:(reason?:unknown)=>void;const promise=new Promise<T>((ok,no)=>{resolve=ok;reject=no});return{promise,resolve,reject}}
function httpError(status:number,code:string,message='HTTP V2 internal',fields?:Record<string,unknown>){return{isAxiosError:true,response:{status,data:{error:{code,message,details:fields?{fields}:undefined}}}}}

async function setup(path:string,role:UserRole='super_admin'){
  const pinia=createPinia();setActivePinia(pinia)
  useAuthStore(pinia).user={id:'99',mobile:'13700000000',name:'管理员',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'2':null,status:'active'}
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/admin/organizations',component:blank},{path:'/admin/organizations/edit',component:blank},{path:'/admin/organizations/:companyId',component:blank},{path:'/admin/organizations/:companyId/edit',component:blank},
    {path:'/admin/stores',component:blank},{path:'/admin/stores/edit',component:blank},{path:'/admin/stores/:id',component:blank},{path:'/admin/stores/:id/edit',component:blank},
    {path:'/admin/rooms',component:blank},{path:'/admin/rooms/edit',component:blank},{path:'/admin/rooms/:id',component:blank},{path:'/admin/rooms/:id/edit',component:blank},
    {path:'/admin/users',component:blank},{path:'/admin/users/edit',component:blank},
  ]})
  await router.push(path);await router.isReady()
  return{pinia,router,global:{plugins:[pinia,router,Vant]}}
}

describe('F-ADMIN-01 organization lifecycle',()=>{
  beforeEach(()=>{
    vi.clearAllMocks()
    vi.mocked(companiesApi.getList).mockResolvedValue([company]);vi.mocked(companiesApi.getDetail).mockResolvedValue(company)
    vi.mocked(storesApi.getList).mockResolvedValue([store]);vi.mocked(storesApi.getDetail).mockResolvedValue(store)
    vi.mocked(roomsApi.getList).mockResolvedValue([room]);vi.mocked(roomsApi.getDetail).mockResolvedValue(room)
    vi.mocked(usersApi.getList).mockResolvedValue([]);vi.mocked(showConfirmDialog).mockResolvedValue(undefined)
  })

  it('keeps ADM02–ADM10 role metadata exact and exposes own-company/main-store navigation',async()=>{
    const expected={ADM02:['super_admin'],ADM03:['super_admin','company_admin'],ADM04:['super_admin'],ADM05:['super_admin','company_admin'],ADM06:['super_admin','company_admin','store_manager'],ADM07:['super_admin','company_admin'],ADM08:['super_admin','company_admin','store_manager'],ADM09:['super_admin','company_admin','store_manager'],ADM10:['super_admin','company_admin','store_manager']}
    for(const [id,roles] of Object.entries(expected))expect(adminPages.find(page=>page.id===id)?.roles).toEqual(roles)
    for(const [role,label,path] of [['company_admin','本公司','/admin/organizations/1'],['store_manager','主门店','/admin/stores/2']] as const){const {router,global}=await setup('/admin/users',role);const wrapper=mount(AdminLayout,{global:{...global,stubs:{RouterView:true,AlertWorkspaceNotice:true}}});expect(wrapper.text()).toContain(label);expect(wrapper.text()).toContain('教室管理');const entry=wrapper.findAll('.admin-primary-links a').find(item=>item.text()===label)!;await entry.trigger('click');await flushPromises();expect(router.currentRoute.value.path).toBe(path);if(role==='store_manager')expect(wrapper.text()).not.toContain('公司管理');wrapper.unmount()}
  })

  it('completes ADM03 to locked ADM13, returns safely, reloads facts and enables activation',async()=>{
    const {router,global}=await setup('/admin/organizations/1')
    const detail=mount(AdminOrganizationWorkspace,{props:{mode:'company-detail'},global});await flushPromises()
    expect(detail.text()).toContain('尚无正常公司管理员');expect(detail.find('button').text()).not.toContain('启用公司')
    const setupLink=detail.findAll('a').find(link=>link.text()==='创建公司管理员')!
    await setupLink.trigger('click');await flushPromises()
    expect(router.currentRoute.value.path).toBe('/admin/users/edit')
    expect(router.options.history.state).toMatchObject({organizationSetup:true,companyId:'1',returnTo:'/admin/organizations/1'})
    detail.unmount()

    vi.mocked(usersApi.create).mockResolvedValue(administrator)
    const account=mount(AdminAccountsWorkspace,{props:{mode:'editor'},global});await flushPromises()
    expect(account.text()).toContain('角色和目标公司已锁定')
    const selects=account.findAll('select');expect(selects[0].attributes('disabled')).toBeDefined();expect(selects[1].attributes('disabled')).toBeDefined()
    const inputs=account.findAll('input');await inputs[0].setValue('公司管理员');await inputs[1].setValue('13900000000');await inputs[2].setValue('strong-pass');await account.get('form').trigger('submit');await flushPromises()
    expect(usersApi.create).toHaveBeenCalledWith(expect.objectContaining({role:'company_admin',company_id:1,status:'active'}));expect(router.currentRoute.value.path).toBe('/admin/organizations/1')
    account.unmount();await router.replace('/admin/organizations/1');expect(router.currentRoute.value.params.companyId).toBe('1')

    vi.mocked(usersApi.getList).mockResolvedValue([administrator]);vi.mocked(companiesApi.update).mockResolvedValue({...company,status:'active',first_activated_at:'2026-08-26T09:00:00Z'})
    const reloaded=mount(AdminOrganizationWorkspace,{props:{mode:'company-detail'},global});await flushPromises()
    expect(reloaded.text()).toContain('已配置正常公司管理员');const activate=reloaded.findAll('button').find(button=>button.text()==='启用公司')!;await activate.trigger('click');await flushPromises()
    expect(companiesApi.update).toHaveBeenCalledWith('1',{status:'active'});expect(reloaded.text()).toContain('已启用')
  })

  it('keeps generic ADM13 selectable when no verified organization setup state exists',async()=>{
    const {global}=await setup('/admin/users/edit');const wrapper=mount(AdminAccountsWorkspace,{props:{mode:'editor'},global});await flushPromises()
    expect(wrapper.text()).not.toContain('角色和目标公司已锁定');for(const select of wrapper.findAll('select').slice(0,2))expect(select.attributes('disabled')).toBeUndefined()
  })

  it('stops on an unexpected company creation status, rereads truth and never reports ordinary success',async()=>{
    const {router,global}=await setup('/admin/organizations/edit')
    vi.mocked(companiesApi.create).mockResolvedValueOnce({...company,status:'active'})
    vi.mocked(companiesApi.getDetail).mockResolvedValueOnce({...company,status:'disabled'})
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'company-editor'},global});await flushPromises()
    const inputs=wrapper.findAll('input');for(const [index,value] of ['测试公司','负责人','13800000000','2026-01-01','2026-12-31'].entries())await inputs[index].setValue(value)
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(companiesApi.create).toHaveBeenCalledWith({name:'测试公司',contact_name:'负责人',contact_mobile:'13800000000',contract_starts_on:'2026-01-01',contract_ends_on:'2026-12-31'})
    expect(companiesApi.getDetail).toHaveBeenCalledWith('1')
    expect(router.currentRoute.value.path).toBe('/admin/organizations/edit')
    expect(wrapper.text()).toContain('创建结果与约定状态不一致')
    expect(wrapper.text()).toContain('已根据最新状态完成同步')
  })

  it('renders seven structured day rows and rejects empty, cross-day, unordered and overlapping intervals',async()=>{
    const wrapper=mount(WeeklyBusinessHoursEditor,{props:{modelValue:emptyWeeklyBusinessHours()}})
    expect(wrapper.findAll('.day-row')).toHaveLength(7);expect(wrapper.find('input:not([type="time"])').exists()).toBe(false)
    const monday=wrapper.get('[data-day="mon"]');await monday.get('.add-interval').trigger('click');expect(wrapper.text()).toContain('请完整填写开始和结束时间')
    let inputs=monday.findAll('input');await inputs[0].setValue('22:00');await inputs[1].setValue('06:00');expect(wrapper.text()).toContain('不能跨日')
    await inputs[0].setValue('10:00');await inputs[1].setValue('11:00');await monday.get('.add-interval').trigger('click');inputs=monday.findAll('input');await inputs[2].setValue('09:00');await inputs[3].setValue('09:30');expect(wrapper.text()).toContain('按开始时间排序')
    await inputs[2].setValue('10:30');await inputs[3].setValue('12:00');expect(wrapper.text()).toContain('不能重叠')
    await inputs[2].setValue('11:00');expect(wrapper.emitted('validity-change')?.at(-1)).toEqual([true])
  })

  it('blocks store submission while a structured interval is invalid and maps server hours fields locally',async()=>{
    const {global}=await setup('/admin/stores/edit');const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'store-editor'},global});await flushPromises()
    await wrapper.get('[data-day="mon"] .add-interval').trigger('click');await wrapper.get('form').trigger('submit');await flushPromises();expect(storesApi.create).not.toHaveBeenCalled();expect(wrapper.text()).toContain('请完整填写开始和结束时间')
    const inputs=wrapper.get('[data-day="mon"]').findAll('input');await inputs[0].setValue('09:00');await inputs[1].setValue('18:00')
    vi.mocked(storesApi.create).mockRejectedValueOnce(httpError(400,'invalid','HTTP 400 weekly_business_hours',{weekly_business_hours:['bad']}));await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('请检查此项填写');expect(wrapper.text()).not.toMatch(/HTTP|weekly_business_hours/)
  })

  it('hard-validates room capacity and sends a cleaned unique facilities array only',async()=>{
    const {global}=await setup('/admin/rooms/3/edit');vi.mocked(roomsApi.update).mockResolvedValue({...room,capacity:10,facilities:['瑜伽垫','瑜伽砖']})
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'room-editor'},global});await flushPromises()
    await wrapper.get('.capacity-field input').setValue('1.5');await wrapper.get('form').trigger('submit');await flushPromises();expect(roomsApi.update).not.toHaveBeenCalled();expect(wrapper.text()).toContain('大于 0 的整数')
    await wrapper.get('.capacity-field input').setValue('10');const facility=wrapper.findAll('input').find(input=>input.element!==wrapper.get('.capacity-field input').element&&input.attributes('placeholder'))!;await facility.setValue('瑜伽垫, 瑜伽垫、瑜伽砖');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(roomsApi.update).toHaveBeenCalledWith('3',expect.objectContaining({capacity:10,facilities:['瑜伽垫','瑜伽砖']}));const payload=vi.mocked(roomsApi.update).mock.calls[0][1] as Record<string,unknown>;expect(payload).not.toHaveProperty('store_id');expect(payload).not.toHaveProperty('status')
  })

  it('preserves edited capacity while a 409 reread converges and never exposes unknown backend text',async()=>{
    const {global}=await setup('/admin/rooms/3/edit');vi.mocked(roomsApi.getDetail).mockResolvedValueOnce(room).mockResolvedValueOnce({...room,capacity:9});vi.mocked(roomsApi.update).mockRejectedValueOnce(httpError(409,'room_capacity_below_schedule','HTTP V2 capacity code'))
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'room-editor'},global});await flushPromises();await wrapper.get('.capacity-field input').setValue('3');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(roomsApi.getDetail).toHaveBeenCalledTimes(2);expect((wrapper.get('.capacity-field input').element as HTMLInputElement).value).toBe('3');expect(wrapper.text()).toContain('不能低于已有未结束场次容量');expect(wrapper.text()).toContain('已根据最新状态完成同步');expect(wrapper.text()).not.toMatch(/HTTP|V2|code/)
  })

  it('reports reread failure without false synchronization or overwriting an edit',async()=>{
    const {global}=await setup('/admin/rooms/3/edit');vi.mocked(roomsApi.getDetail).mockResolvedValueOnce(room).mockRejectedValueOnce(new Error('network'));vi.mocked(roomsApi.update).mockRejectedValueOnce(httpError(404,'missing'))
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'room-editor'},global});await flushPromises();await wrapper.get('.capacity-field input').setValue('6');await wrapper.get('form').trigger('submit');await flushPromises()
    expect((wrapper.get('.capacity-field input').element as HTMLInputElement).value).toBe('6');expect(wrapper.text()).toContain('状态同步失败');expect(wrapper.text()).not.toContain('已根据最新状态完成同步')
  })

  it('locks delete before confirmation and ignores a concurrent lifecycle action',async()=>{
    const pending=deferred<'confirm'>();vi.mocked(showConfirmDialog).mockReturnValueOnce(pending.promise);vi.mocked(roomsApi.getDetail).mockResolvedValue({...room,status:'disabled'})
    const {global}=await setup('/admin/rooms/3/edit');const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'room-editor'},global});await flushPromises();const vm=wrapper.vm as unknown as {remove:(kind:'room',id:string)=>Promise<void>;changeStatus:(kind:'room',id:string,status:'active')=>Promise<void>}
    const first=vm.remove('room','3');void vm.remove('room','3');void vm.changeStatus('room','3','active');expect(showConfirmDialog).toHaveBeenCalledOnce();expect(roomsApi.delete).not.toHaveBeenCalled();expect(roomsApi.update).not.toHaveBeenCalled();pending.resolve('confirm');await first;expect(roomsApi.delete).toHaveBeenCalledOnce()
  })

  it('only exposes destructive deletion at the three frozen lifecycle boundaries',async()=>{
    const cases:[string,ModeForTest,Company|Store|Room][]=[
      ['/admin/organizations/1/edit','company-editor',{...company,status:'disabled',first_activated_at:null}],
      ['/admin/stores/2/edit','store-editor',{...store,status:'disabled'}],
      ['/admin/rooms/3/edit','room-editor',{...room,status:'disabled'}],
    ]
    for(const [path,mode,value] of cases){
      if(mode==='company-editor')vi.mocked(companiesApi.getDetail).mockResolvedValueOnce(value as Company)
      if(mode==='store-editor')vi.mocked(storesApi.getDetail).mockResolvedValueOnce(value as Store)
      if(mode==='room-editor')vi.mocked(roomsApi.getDetail).mockResolvedValueOnce(value as Room)
      const {global}=await setup(path);const wrapper=mount(AdminOrganizationWorkspace,{props:{mode},global});await flushPromises();expect(wrapper.text()).toContain('条件删除');wrapper.unmount()
    }
    vi.mocked(companiesApi.getDetail).mockResolvedValueOnce({...company,status:'disabled',first_activated_at:'2026-08-20T00:00:00Z'})
    const {global}=await setup('/admin/organizations/1/edit');const historical=mount(AdminOrganizationWorkspace,{props:{mode:'company-editor'},global});await flushPromises();expect(historical.text()).not.toContain('条件删除')
  })

  it('keeps visible list data during background refresh and discards stale responses',async()=>{
    const first=deferred<Company[]>(),second=deferred<Company[]>();vi.mocked(companiesApi.getList).mockResolvedValueOnce([company]).mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise)
    const {global}=await setup('/admin/organizations');const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'company-list'},global});await flushPromises();const vm=wrapper.vm as unknown as {load:(options:{background:boolean})=>Promise<boolean>}
    const oldRequest=vm.load({background:true}),newRequest=vm.load({background:true});expect(wrapper.text()).toContain('晴空瑜伽');second.resolve([{...company,name:'最新公司'}]);await newRequest;first.resolve([{...company,name:'过期公司'}]);await oldRequest;expect(wrapper.text()).toContain('最新公司');expect(wrapper.text()).not.toContain('过期公司')
  })

  it('protects dirty organization forms on route leave and page close',async()=>{
    const pinia=createPinia();setActivePinia(pinia);useAuthStore(pinia).user={id:'99',mobile:'13700000000',name:'超管',avatar:'',role:'super_admin',company_id:null,primary_store_id:null,status:'active'}
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/admin/organizations/edit',component:AdminOrganizationWorkspace,props:{mode:'company-editor'}},{path:'/admin/organizations',component:blank}]});await router.push('/admin/organizations/edit');await router.isReady();const host=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant]}});await flushPromises()
    await host.get('input').setValue('未保存公司');const beforeUnload=new Event('beforeunload',{cancelable:true});window.dispatchEvent(beforeUnload);expect(beforeUnload.defaultPrevented).toBe(true)
    const confirm=vi.spyOn(window,'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);await router.push('/admin/organizations');expect(router.currentRoute.value.path).toBe('/admin/organizations/edit');await router.push('/admin/organizations');expect(router.currentRoute.value.path).toBe('/admin/organizations');expect(confirm).toHaveBeenCalledTimes(2)
  })

  it('tracks independent dirty baselines for company, store and room editors',async()=>{
    for(const [path,mode,selector] of [['/admin/organizations/1/edit','company-editor','input'],['/admin/stores/2/edit','store-editor','input'],['/admin/rooms/3/edit','room-editor','input']] as const){
      const {global}=await setup(path);const wrapper=mount(AdminOrganizationWorkspace,{props:{mode},global});await flushPromises();const vm=wrapper.vm as unknown as {dirty:boolean};expect(vm.dirty).toBe(false);await wrapper.get(selector).setValue('已修改');expect(vm.dirty).toBe(true);wrapper.unmount()
    }
  })

  it('maps field errors by whitelist and keeps unknown technical messages out of the DOM',async()=>{
    const {global}=await setup('/admin/organizations/edit');vi.mocked(companiesApi.create).mockRejectedValueOnce(httpError(400,'serializer_internal','HTTP 400 V2 field',{name:['SQL detail'],unknown_field:['secret']}))
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'company-editor'},global});await flushPromises();const inputs=wrapper.findAll('input');for(const [index,value] of ['测试公司','负责人','13800000000','2026-01-01','2026-12-31'].entries())await inputs[index].setValue(value);await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('请检查此项填写');expect(wrapper.text()).not.toMatch(/HTTP|V2|SQL|unknown_field|serializer_internal/)
  })
})

type ModeForTest='company-editor'|'store-editor'|'room-editor'
