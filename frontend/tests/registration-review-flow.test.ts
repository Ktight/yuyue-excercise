import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter, RouterView } from 'vue-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { usersApi, type AuthenticatedUser, type UserRole } from '@/api/modules/auth'
import { storesApi, type Store } from '@/api/modules/companies'
import { registrationApi } from '@/api/modules/registration'
import AdminRegistrationWorkspace from '@/components/admin/AdminRegistrationWorkspace.vue'
import { registrationApplicationsApi, type RegistrationApplication } from '@/components/admin/registrationApplicationsApi'
import { createAppRouter } from '@/router'
import { useAuthStore } from '@/stores/auth'
import RegistrationResultView from '@/views/auth/RegistrationResultView.vue'
import Vant, { showConfirmDialog, showToast } from 'vant'

vi.mock('@/api/modules/auth',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/auth')>();return{...actual,usersApi:{...actual.usersApi,getList:vi.fn()}}})
vi.mock('@/api/modules/companies',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/companies')>();return{...actual,storesApi:{...actual.storesApi,getList:vi.fn()}}})
vi.mock('@/api/modules/registration',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/registration')>();return{...actual,registrationApi:{...actual.registrationApi,getResult:vi.fn()}}})
vi.mock('@/components/admin/registrationApplicationsApi',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/components/admin/registrationApplicationsApi')>();return{...actual,registrationApplicationsApi:{getList:vi.fn(),getDetail:vi.fn(),approve:vi.fn(),reject:vi.fn()}}})
vi.mock('vant',async(importOriginal)=>{const actual=await importOriginal<typeof import('vant')>();return{...actual,showConfirmDialog:vi.fn(),showToast:vi.fn()}})

const pending:RegistrationApplication={id:'8',company:{id:'1',name:'晴空瑜伽'},home_store:{id:'2',name:'中心店'},name:'申请学员',mobile:'13800000003',status:'pending',reviewed_by:null,reviewed_at:null,rejection_reason:'',created_student_id:null,created_at:'2026-08-26T08:00:00Z',updated_at:'2026-08-26T08:00:00Z'}
const approved:RegistrationApplication={...pending,status:'approved',reviewed_by:{id:'9',name:'公司管理员'},reviewed_at:'2026-08-26T09:00:00Z',created_student_id:'18'}
const rejected:RegistrationApplication={...pending,status:'rejected',reviewed_by:{id:'9',name:'公司管理员'},reviewed_at:'2026-08-26T09:00:00Z',rejection_reason:'资料无法核验'}
const activeTrainer:AuthenticatedUser={id:'7',mobile:'13800000007',name:'正常训练师',avatar:'',role:'trainer',company_id:'1',primary_store_id:'2',status:'active'}
const disabledTrainer:AuthenticatedUser={...activeTrainer,id:'6',name:'停用训练师',status:'disabled'}
const storeOption:Store={id:'2',company_id:'1',name:'中心店',address:'中心路 1 号',contact_mobile:'13800000001',business_hours:'',weekly_business_hours:{mon:[],tue:[],wed:[],thu:[],fri:[],sat:[],sun:[]},status:'active',rooms:[],created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const mounted:VueWrapper[]=[]

type Exposed={
  applyFilters:()=>Promise<boolean>;clearFilters:()=>Promise<boolean>;refresh:()=>Promise<boolean>;loadStoreOptions:()=>Promise<boolean>
  approve:()=>Promise<void>;reject:()=>Promise<void>;dirty:boolean
  approval:{membership_kind:string;membership_starts_on:string;membership_expires_on:string;membership_balance:number;primary_trainer_id:string}
  rejectionReason:string;syncRequired:boolean;fieldErrors:Record<string,string>
}

function deferred<T>(){let resolve!:(value:T)=>void,reject!:(reason?:unknown)=>void;const promise=new Promise<T>((yes,no)=>{resolve=yes;reject=no});return{promise,resolve,reject}}
function axiosError(status:number,code:string,fields?:Record<string,unknown>){return{isAxiosError:true,response:{status,data:{error:{code,message:'raw technical secret',details:fields?{fields}:undefined}}}}}
function actor(role:UserRole):AuthenticatedUser{return{id:`${role}-1`,mobile:'13900000000',name:'审核人',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'2':null,status:'active'}}

async function mountWorkspace(mode:'list'|'review',role:UserRole='company_admin'){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='token';auth.user=actor(role)
  const blank={template:'<div />'}
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/admin/registration-applications',component:blank},{path:'/admin/registration-applications/:id',component:blank},{path:'/:pathMatch(.*)*',component:blank}]})
  await router.push(mode==='list'?'/admin/registration-applications':'/admin/registration-applications/8');await router.isReady()
  const wrapper=mount(AdminRegistrationWorkspace,{props:{mode},global:{plugins:[pinia,router,Vant]}})
  mounted.push(wrapper)
  await flushPromises()
  return{wrapper,router,pinia,auth,vm:wrapper.vm as unknown as Exposed}
}

async function fillApproval(wrapper:VueWrapper,trainer='7'){
  await wrapper.get('#registration-membership-kind').setValue('count')
  await wrapper.get('#registration-membership-starts-on').setValue('2026-09-01')
  await wrapper.get('#registration-membership-expires-on').setValue('2027-08-31')
  await wrapper.get('#registration-membership-balance').setValue('12')
  await wrapper.get('#registration-primary-trainer-id').setValue(trainer)
}

describe('F-ADMIN-03 registration review',()=>{
  afterEach(()=>{for(const wrapper of mounted.splice(0))if(wrapper.exists())wrapper.unmount();sessionStorage.clear();vi.restoreAllMocks()})
  beforeEach(()=>{
    vi.clearAllMocks()
    vi.mocked(showConfirmDialog).mockResolvedValue(undefined as never)
    vi.mocked(registrationApplicationsApi.getList).mockResolvedValue([])
    vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValue(pending)
    vi.mocked(registrationApplicationsApi.approve).mockResolvedValue(approved)
    vi.mocked(registrationApplicationsApi.reject).mockResolvedValue(rejected)
    vi.mocked(usersApi.getList).mockResolvedValue([activeTrainer,disabledTrainer])
    vi.mocked(storesApi.getList).mockResolvedValue([storeOption])
  })

  it('keeps ADM14 content during refresh, applies latest-wins, clears filters, and distinguishes empty states',async()=>{
    vi.mocked(registrationApplicationsApi.getList).mockResolvedValueOnce([pending])
    const {wrapper,vm}=await mountWorkspace('list')
    expect(wrapper.text()).toContain('申请学员')
    const first=deferred<RegistrationApplication[]>(),second=deferred<RegistrationApplication[]>()
    vi.mocked(registrationApplicationsApi.getList).mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise).mockResolvedValueOnce([])
    await wrapper.findAll('input')[0].setValue('旧条件');const oldRequest=vm.applyFilters();await flushPromises()
    expect(wrapper.text()).toContain('申请学员');expect(wrapper.text()).toContain('刷新中')
    await wrapper.findAll('input')[0].setValue('新条件');const newRequest=vm.applyFilters()
    const newest={...pending,id:'9',name:'最新申请'};second.resolve([newest]);await newRequest;await flushPromises()
    first.resolve([{...pending,id:'10',name:'过期结果'}]);await oldRequest;await flushPromises()
    expect(wrapper.text()).toContain('最新申请');expect(wrapper.text()).not.toContain('过期结果')
    await vm.clearFilters();await flushPromises()
    expect(registrationApplicationsApi.getList).toHaveBeenLastCalledWith({})
    expect(wrapper.text()).toContain('当前权限范围内还没有注册申请');expect(wrapper.text()).not.toContain('没有匹配申请')
  })

  it.each(['super_admin','company_admin','store_manager'] as UserRole[])('uses the complete JWT-scoped store names for %s without adding scope params',async(role)=>{
    const visible={...storeOption,id:role==='super_admin'?'11':role==='company_admin'?'12':'13',name:role==='super_admin'?'平台可见店':role==='company_admin'?'本公司店':'主门店'}
    const disabled={...visible,id:`${visible.id}0`,name:`${visible.name}（停用）`,status:'disabled' as const}
    vi.mocked(storesApi.getList).mockResolvedValue([visible,disabled])
    const {wrapper,vm}=await mountWorkspace('list',role)
    expect(storesApi.getList).toHaveBeenCalledWith();const storeSelect=wrapper.findAll('select')[1]
    expect(storeSelect.text()).toContain(visible.name);expect(storeSelect.text()).toContain(disabled.name);expect(storeSelect.text()).not.toContain(visible.id)
    await storeSelect.setValue(visible.id);await vm.applyFilters();expect(registrationApplicationsApi.getList).toHaveBeenLastCalledWith({home_store_id:Number(visible.id)})
    await storeSelect.setValue('');await vm.applyFilters();expect(registrationApplicationsApi.getList).toHaveBeenLastCalledWith({})
    expect(wrapper.text()).not.toContain('主门店编号')
  })

  it('keeps applications and other filters usable when store reference loading fails, then retries safely',async()=>{
    vi.mocked(registrationApplicationsApi.getList).mockResolvedValue([pending]);vi.mocked(storesApi.getList).mockRejectedValueOnce({isAxiosError:true,request:{}}).mockResolvedValueOnce([storeOption])
    const {wrapper,vm}=await mountWorkspace('list')
    expect(wrapper.text()).toContain('申请学员');expect(wrapper.text()).toContain('门店选项加载失败');expect(wrapper.text()).not.toContain('raw technical')
    await wrapper.get('input').setValue('申请');await wrapper.findAll('select')[0].setValue('pending');await vm.applyFilters()
    expect(registrationApplicationsApi.getList).toHaveBeenLastCalledWith({q:'申请',status:'pending'});expect(wrapper.text()).toContain('申请学员')
    await vm.loadStoreOptions();await flushPromises();expect(wrapper.findAll('select')[1].text()).toContain('中心店');expect(wrapper.text()).not.toContain('门店选项加载失败')
  })

  it('loads only JWT-scoped trainers for writable pending reviews and filters disabled accounts',async()=>{
    const company=await mountWorkspace('review','company_admin')
    expect(usersApi.getList).toHaveBeenCalledWith({role:'trainer'})
    const trainerSelect=company.wrapper.get('#registration-primary-trainer-id')
    expect(trainerSelect.element.tagName).toBe('SELECT');expect(trainerSelect.text()).toContain('正常训练师');expect(trainerSelect.text()).not.toContain('停用训练师')
    company.wrapper.unmount();vi.clearAllMocks();vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValue(pending)
    const platform=await mountWorkspace('review','super_admin')
    expect(usersApi.getList).not.toHaveBeenCalled();expect(platform.wrapper.text()).toContain('超级管理员只查看平台申请')
    platform.wrapper.unmount();vi.clearAllMocks();vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValue(approved)
    await mountWorkspace('review','company_admin');expect(usersApi.getList).not.toHaveBeenCalled()
  })

  it('validates every approval field in the function and submits the exact five-field contract',async()=>{
    const {wrapper,vm}=await mountWorkspace('review');await fillApproval(wrapper)
    await vm.approve();await flushPromises()
    expect(registrationApplicationsApi.approve).toHaveBeenCalledWith('8',{membership_kind:'count',membership_starts_on:'2026-09-01',membership_expires_on:'2027-08-31',membership_balance:12,primary_trainer_id:7})
    expect(wrapper.text()).toContain('审核已经结束');expect(wrapper.text()).not.toContain('批准并创建初始权益')

    const invalidCases=[
      {membership_kind:'invalid'},
      {membership_starts_on:'2026-02-30'},
      {membership_starts_on:'2027-01-02',membership_expires_on:'2027-01-01'},
      {membership_balance:-1},
      {membership_balance:1.5},
      {membership_kind:'month',membership_balance:1},
      {primary_trainer_id:'999'},
    ]
    for(const change of invalidCases){
      vi.clearAllMocks();vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValue(pending);vi.mocked(usersApi.getList).mockResolvedValue([activeTrainer])
      const mounted=await mountWorkspace('review');Object.assign(mounted.vm.approval,{membership_kind:'count',membership_starts_on:'2026-09-01',membership_expires_on:'2027-08-31',membership_balance:12,primary_trainer_id:'7'},change)
      await mounted.vm.approve();expect(registrationApplicationsApi.approve,JSON.stringify(change)).not.toHaveBeenCalled();mounted.wrapper.unmount()
    }
  })

  it('trims rejection and locks same or opposite decisions before confirmation, releasing on cancel',async()=>{
    const confirmation=deferred<undefined>();vi.mocked(showConfirmDialog).mockReturnValueOnce(confirmation.promise)
    const {wrapper,vm}=await mountWorkspace('review');await fillApproval(wrapper);vm.rejectionReason='  资料不符  '
    const approving=vm.approve();const duplicate=vm.approve();const rejecting=vm.reject();await flushPromises()
    expect(showConfirmDialog).toHaveBeenCalledOnce();expect(registrationApplicationsApi.approve).not.toHaveBeenCalled();expect(registrationApplicationsApi.reject).not.toHaveBeenCalled()
    expect(wrapper.get('.review-actions button').attributes('disabled')).toBeDefined()
    confirmation.resolve(undefined);await Promise.all([approving,duplicate,rejecting]);expect(registrationApplicationsApi.approve).toHaveBeenCalledOnce();expect(registrationApplicationsApi.reject).not.toHaveBeenCalled()

    vi.clearAllMocks();vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValue(pending);vi.mocked(usersApi.getList).mockResolvedValue([activeTrainer]);vi.mocked(registrationApplicationsApi.reject).mockResolvedValue(rejected)
    vi.mocked(showConfirmDialog).mockRejectedValueOnce(new Error('cancelled')).mockResolvedValueOnce(undefined as never)
    const cancelled=await mountWorkspace('review');await fillApproval(cancelled.wrapper);cancelled.vm.rejectionReason='  资料不符  '
    await cancelled.vm.approve();await cancelled.vm.reject();await flushPromises()
    expect(registrationApplicationsApi.reject).toHaveBeenCalledWith('8','资料不符')
  })

  it('omits an empty trainer and safely maps rejection fields and conflict codes while preserving input',async()=>{
    const noTrainer=await mountWorkspace('review');await fillApproval(noTrainer.wrapper,'');await noTrainer.vm.approve();await flushPromises()
    expect(registrationApplicationsApi.approve).toHaveBeenCalledWith('8',{membership_kind:'count',membership_starts_on:'2026-09-01',membership_expires_on:'2027-08-31',membership_balance:12})

    vi.clearAllMocks();vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValue(pending);vi.mocked(usersApi.getList).mockResolvedValue([activeTrainer]);vi.mocked(showConfirmDialog).mockResolvedValue(undefined as never)
    vi.mocked(registrationApplicationsApi.reject).mockRejectedValue(axiosError(400,'validation_secret',{reason:['bad'],tracking_token:['leak']}))
    const rejectedForm=await mountWorkspace('review');rejectedForm.vm.rejectionReason='  保留的拒绝原因  ';await rejectedForm.vm.reject();await flushPromises()
    expect(rejectedForm.vm.fieldErrors.reason).toBe('请检查拒绝原因。');expect(rejectedForm.wrapper.text()).toContain('请检查拒绝原因');expect(rejectedForm.wrapper.text()).not.toContain('validation_secret');expect(rejectedForm.wrapper.text()).not.toContain('raw technical secret')
    expect(rejectedForm.vm.rejectionReason).toBe('  保留的拒绝原因  ')

    vi.mocked(registrationApplicationsApi.reject).mockRejectedValueOnce(axiosError(409,'account_already_exists')).mockRejectedValueOnce(axiosError(409,'unknown_internal_code'))
    await rejectedForm.vm.reject();await flushPromises();expect(rejectedForm.wrapper.text()).toContain('该手机号已经注册');expect(rejectedForm.wrapper.text()).not.toContain('account_already_exists')
    await rejectedForm.vm.reject();await flushPromises();expect(rejectedForm.wrapper.text()).toContain('当前申请状态或关联资料已变化');expect(rejectedForm.wrapper.text()).not.toContain('unknown_internal_code')
  })

  it('automatically converges registration_already_reviewed to the authoritative terminal state',async()=>{
    vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValueOnce(pending).mockResolvedValueOnce(approved)
    vi.mocked(registrationApplicationsApi.reject).mockRejectedValue(axiosError(409,'registration_already_reviewed'))
    const {wrapper,vm}=await mountWorkspace('review');vm.rejectionReason='拒绝原因';await vm.reject();await flushPromises()
    expect(registrationApplicationsApi.getDetail).toHaveBeenCalledTimes(2);expect(vm.syncRequired).toBe(false)
    expect(wrapper.text()).toContain('已通过');expect(wrapper.text()).toContain('审核已经结束');expect(showToast).toHaveBeenCalledWith('审核状态已同步')
  })

  it('keeps decisions locked after a failed conflict reread until a successful manual refresh',async()=>{
    vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValueOnce(pending).mockRejectedValueOnce({isAxiosError:true,request:{}}).mockResolvedValueOnce(approved)
    vi.mocked(registrationApplicationsApi.reject).mockRejectedValue(axiosError(409,'registration_already_reviewed'))
    const {wrapper,vm}=await mountWorkspace('review');vm.rejectionReason='拒绝原因';await vm.reject();await flushPromises()
    expect(vm.syncRequired).toBe(true);expect(wrapper.text()).toContain('未能确认最新审核结果');expect(showToast).not.toHaveBeenCalledWith('审核状态已同步')
    await vm.approve();expect(registrationApplicationsApi.approve).not.toHaveBeenCalled()
    await wrapper.get('[data-status="409"] button').trigger('click');await flushPromises()
    expect(vm.syncRequired).toBe(false);expect(wrapper.text()).toContain('审核已经结束')
  })

  it('keeps a reviewed-conflict lock when successful rereads still report pending and unlocks only on a terminal fact',async()=>{
    vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValueOnce(pending).mockResolvedValueOnce(pending).mockResolvedValueOnce(pending).mockResolvedValueOnce(rejected)
    vi.mocked(registrationApplicationsApi.reject).mockRejectedValue(axiosError(409,'registration_already_reviewed'))
    const {wrapper,vm}=await mountWorkspace('review');vm.rejectionReason='保留的决定';await vm.reject();await flushPromises()
    expect(vm.syncRequired).toBe(true);expect(wrapper.text()).toContain('最新详情仍为待审核');expect(showToast).not.toHaveBeenCalledWith('审核状态已同步')
    await vm.refresh();await flushPromises();expect(vm.syncRequired).toBe(true);expect(wrapper.text()).toContain('审核终态尚未确认');expect(registrationApplicationsApi.reject).toHaveBeenCalledOnce()
    await vm.reject();expect(registrationApplicationsApi.reject).toHaveBeenCalledOnce()
    await vm.refresh();await flushPromises();expect(vm.syncRequired).toBe(false);expect(wrapper.text()).toContain('已拒绝');expect(showToast).toHaveBeenCalledWith('审核状态已同步')
  })

  it('whitelists decision fields, hides unknown technical data, and preserves failed input',async()=>{
    vi.mocked(registrationApplicationsApi.approve).mockRejectedValue(axiosError(400,'validation_secret',{membership_balance:['bad'],tracking_token:['leak'],password_hash:['leak']}))
    const {wrapper,vm}=await mountWorkspace('review');await fillApproval(wrapper);await vm.approve();await flushPromises()
    expect(wrapper.text()).toContain('请检查此项填写');expect(wrapper.text()).not.toContain('validation_secret');expect(wrapper.text()).not.toContain('raw technical secret');expect(wrapper.text()).not.toContain('tracking_token');expect(wrapper.text()).not.toContain('password_hash')
    expect(vm.approval.membership_balance).toBe(12);expect(vm.approval.primary_trainer_id).toBe('7')
  })

  it('enforces dirty beforeunload and real route-leave confirmation',async()=>{
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='token';auth.user=actor('company_admin')
    const Review={components:{AdminRegistrationWorkspace},template:'<AdminRegistrationWorkspace mode="review" />'}
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/admin/registration-applications/:id',component:Review},{path:'/admin/registration-applications',component:{template:'<p>list</p>'}}]})
    await router.push('/admin/registration-applications/8');await router.isReady();const wrapper=mount(RouterView,{global:{plugins:[pinia,router,Vant]}});mounted.push(wrapper);await flushPromises()
    await wrapper.get('#registration-rejection-reason').setValue('尚未提交')
    const event=new Event('beforeunload',{cancelable:true});window.dispatchEvent(event);expect(event.defaultPrevented).toBe(true)
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(false);await router.push('/admin/registration-applications');expect(confirm).toHaveBeenCalled();expect(router.currentRoute.value.path).toBe('/admin/registration-applications/8')
  })

  it('allows three managers into ADM15 and redirects trainer and student to their own homes',async()=>{
    for(const role of ['super_admin','company_admin','store_manager','trainer','student'] as UserRole[]){
      const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='token';auth.user=actor(role)
      const router=createAppRouter(pinia,createMemoryHistory());await router.push('/admin/registration-applications/8')
      if(['super_admin','company_admin','store_manager'].includes(role))expect(router.currentRoute.value.name,role).toBe('ADM15')
      else expect(router.currentRoute.value.path,role).toBe(role==='trainer'?'/trainer/home':'/student/home')
    }
  })

  it('keeps the public G04 terminal result aligned with the management decision without mutating auth',async()=>{
    const management=await mountWorkspace('review');await fillApproval(management.wrapper);const originalUser={...management.auth.user!};await management.vm.approve();await flushPromises()
    expect(management.wrapper.text()).toContain('已通过');expect(management.auth.user).toEqual(originalUser)

    sessionStorage.setItem('registration_tracking:8','private-token')
    vi.mocked(registrationApi.getResult).mockResolvedValue({id:'8',status:'approved',company_name:'晴空瑜伽',home_store_name:'中心店',reviewed_at:approved.reviewed_at,rejection_reason:'',can_login:true})
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/register/result/:applicationId',component:{template:'<div />'}},{path:'/login',component:{template:'<div />'}}]});await router.push('/register/result/8');await router.isReady()
    const result=mount(RegistrationResultView,{global:{plugins:[management.pinia,router]}});mounted.push(result);await flushPromises()
    expect(result.get('[data-result-state="approved"]').text()).toContain('已通过');expect(result.find('.login-link').exists()).toBe(true)
    expect(management.auth.user).toEqual(originalUser);expect(sessionStorage.getItem('registration_tracking:8')).toBeNull()
  })

  it('keeps a management rejection aligned with the public G04 reason without creating login state',async()=>{
    const management=await mountWorkspace('review');const originalUser={...management.auth.user!};management.vm.rejectionReason='资料无法核验';await management.vm.reject();await flushPromises()
    expect(management.wrapper.text()).toContain('已拒绝');expect(management.wrapper.text()).toContain('资料无法核验');expect(management.auth.user).toEqual(originalUser)

    sessionStorage.setItem('registration_tracking:8','private-token')
    vi.mocked(registrationApi.getResult).mockResolvedValue({id:'8',status:'rejected',company_name:'晴空瑜伽',home_store_name:'中心店',reviewed_at:rejected.reviewed_at,rejection_reason:'资料无法核验',can_login:false})
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/register/result/:applicationId',component:{template:'<div />'}},{path:'/login',component:{template:'<div />'}}]});await router.push('/register/result/8');await router.isReady()
    const result=mount(RegistrationResultView,{global:{plugins:[management.pinia,router]}});mounted.push(result);await flushPromises()
    expect(result.get('[data-result-state="rejected"]').text()).toContain('资料无法核验');expect(result.find('.login-link').exists()).toBe(false)
    expect(management.auth.user).toEqual(originalUser);expect(sessionStorage.getItem('registration_tracking:8')).toBeNull()
  })
})
