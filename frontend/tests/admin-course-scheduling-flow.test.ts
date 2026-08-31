import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import Vant, { showConfirmDialog } from 'vant'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usersApi, type AuthenticatedUser, type UserRole } from '@/api/modules/auth'
import { companiesApi, emptyWeeklyBusinessHours, roomsApi, storesApi, type Company, type Room, type Store } from '@/api/modules/companies'
import { courseTemplatesApi, schedulesApi, type CourseSchedule, type CourseTemplate } from '@/api/modules/courses'
import { mediaApi } from '@/api/modules/media'
import AdminCourseTemplatesWorkspace from '@/components/admin/AdminCourseTemplatesWorkspace.vue'
import { useAuthStore } from '@/stores/auth'
import Schedule from '@/views/trainer/Schedule.vue'
import ScheduleForm from '@/views/trainer/ScheduleForm.vue'

vi.mock('vant',async(importOriginal)=>{const actual=await importOriginal<typeof import('vant')>();return{...actual,showConfirmDialog:vi.fn().mockResolvedValue(undefined),showToast:vi.fn()}})
vi.mock('@/api/modules/auth',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/auth')>();return{...actual,usersApi:{...actual.usersApi,getList:vi.fn()}}})
vi.mock('@/api/modules/companies',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/companies')>();return{...actual,companiesApi:{...actual.companiesApi,getList:vi.fn()},storesApi:{...actual.storesApi,getList:vi.fn()},roomsApi:{...actual.roomsApi,getList:vi.fn()}}})
vi.mock('@/api/modules/courses',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/courses')>();return{...actual,courseTemplatesApi:{...actual.courseTemplatesApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()},schedulesApi:{...actual.schedulesApi,getList:vi.fn(),create:vi.fn(),getDetail:vi.fn(),update:vi.fn()}}})
vi.mock('@/api/modules/media',()=>({mediaApi:{uploadImage:vi.fn(),getAccess:vi.fn(),discard:vi.fn()}}))

const company:Company={id:'1',name:'晴空瑜伽',registration_slug:'qing',contact_name:'负责人',contact_mobile:'13800000000',contract_starts_on:'2026-01-01',contract_ends_on:'2099-12-31',status:'active',first_activated_at:'2026-01-01T00:00:00Z',created_at:'',updated_at:''}
const disabledCompany={...company,id:'2',name:'停用公司',status:'disabled' as const}
const store:Store={id:'11',company_id:'1',name:'中心店',address:'',contact_mobile:'',business_hours:'',weekly_business_hours:emptyWeeklyBusinessHours(),status:'active',rooms:[],created_at:'',updated_at:''}
const room:Room={id:'21',company_id:'1',store_id:'11',name:'一号教室',capacity:8,facilities:[],status:'active'}
const trainer:AuthenticatedUser={id:'7',mobile:'13800000007',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:null,status:'active'}
const template:CourseTemplate={id:'31',company_id:'1',name:'流瑜伽',category:'group',default_duration_minutes:60,default_capacity:6,difficulty:'intermediate',description:'稳定流动',cover:'',count_cost:1,stored_value_cost:8800,status:'active',created_at:'',updated_at:''}
const schedule=(id='81',starts='2099-01-03T10:00:00+08:00'):CourseSchedule=>({id,company_id:'1',store_id:'11',store_name:'中心店',room_id:'21',room_name:'一号教室',course_template_id:'31',course_name:'流瑜伽',category:'group',trainer_id:'7',trainer_name:'林教练',starts_at:starts,ends_at:starts.replace('10:00','11:00'),capacity:6,bookings_count:0,booking_deadline:null,mode:'single',recurring_batch_key:'',status:'published',completed_at:null,cancelled_at:null,cancellation_reason:'',course_description:'',course_cover:'',course_difficulty:'beginner',trainer_avatar:'',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'open',can_book:true})

function user(role:UserRole){return{id:'99',mobile:'13900000000',name:'操作者',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'11':null,status:'active' as const}}
async function mountRoute(path:string,routes:RouteRecordRaw[],role:UserRole='company_admin'){
  const pinia=createPinia();setActivePinia(pinia);useAuthStore(pinia).user=user(role)
  const router=createRouter({history:createMemoryHistory(),routes:[...routes,{path:'/:pathMatch(.*)*',component:{template:'<div data-testid="destination" />'}}]})
  await router.push(path);await router.isReady()
  const wrapper=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant]}});await flushPromises()
  return{wrapper,router,pinia}
}
const courseRoutes:RouteRecordRaw[]=[
  {path:'/admin/course-templates',component:AdminCourseTemplatesWorkspace,props:{mode:'list'}},
  {path:'/admin/course-templates/edit',component:AdminCourseTemplatesWorkspace,props:{mode:'editor'}},
  {path:'/admin/course-templates/:id',component:AdminCourseTemplatesWorkspace,props:{mode:'detail'}},
  {path:'/admin/course-templates/:id/edit',component:AdminCourseTemplatesWorkspace,props:{mode:'editor'}},
]
const scheduleRoutes:RouteRecordRaw[]=[
  {path:'/admin/schedules',component:Schedule},
  {path:'/admin/schedules/edit',component:ScheduleForm},
  {path:'/admin/schedules/recurring/new',component:ScheduleForm},
  {path:'/admin/schedules/:id/edit',component:ScheduleForm},
]

describe('F-ADMIN-05 course templates and schedule creation',()=>{
  beforeEach(()=>{
    vi.clearAllMocks();vi.mocked(showConfirmDialog).mockResolvedValue(undefined)
    vi.mocked(companiesApi.getList).mockResolvedValue([company,disabledCompany]);vi.mocked(storesApi.getList).mockResolvedValue([store]);vi.mocked(roomsApi.getList).mockResolvedValue([room]);vi.mocked(usersApi.getList).mockResolvedValue([trainer])
    vi.mocked(courseTemplatesApi.getList).mockResolvedValue([template]);vi.mocked(courseTemplatesApi.getDetail).mockResolvedValue(template);vi.mocked(courseTemplatesApi.create).mockResolvedValue(template);vi.mocked(courseTemplatesApi.update).mockResolvedValue(template);vi.mocked(courseTemplatesApi.delete).mockResolvedValue(undefined)
    vi.mocked(schedulesApi.getList).mockResolvedValue([schedule()]);vi.mocked(schedulesApi.getDetail).mockResolvedValue(schedule());vi.mocked(schedulesApi.create).mockResolvedValue(schedule());vi.mocked(schedulesApi.update).mockResolvedValue(schedule())
    const expiresAt=new Date(Date.now()+300000).toISOString()
    vi.mocked(mediaApi.uploadImage).mockResolvedValue({reference:'media:newcover',purpose:'course_template_cover',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/thumb',expires_at:expiresAt})
    vi.mocked(mediaApi.getAccess).mockResolvedValue({reference:'media:newcover',purpose:'course_template_cover',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/thumb',expires_at:expiresAt});vi.mocked(mediaApi.discard).mockResolvedValue(undefined)
    Object.defineProperty(URL,'createObjectURL',{value:vi.fn(()=> 'blob:cover'),configurable:true});Object.defineProperty(URL,'revokeObjectURL',{value:vi.fn(),configurable:true})
  })

  it('forces store-manager template reads to active and exposes no write action',async()=>{
    const {wrapper}=await mountRoute('/admin/course-templates',courseRoutes,'store_manager')
    expect(courseTemplatesApi.getList).toHaveBeenCalledWith({status:'active'})
    expect(wrapper.text()).toContain('门店经理仅查看启用模板');expect(wrapper.text()).not.toContain('新建模板')
  })

  it('keeps only the latest template refresh and limits super-admin creation to active companies',async()=>{
    const {wrapper}=await mountRoute('/admin/course-templates',courseRoutes,'super_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace),vm=view.vm as unknown as {refresh:()=>Promise<void>}
    let resolveOld!:(value:CourseTemplate[])=>void,resolveNew!:(value:CourseTemplate[])=>void;vi.mocked(courseTemplatesApi.getList).mockImplementationOnce(()=>new Promise(resolve=>{resolveOld=resolve})).mockImplementationOnce(()=>new Promise(resolve=>{resolveNew=resolve}))
    const old=vm.refresh(),latest=vm.refresh();resolveNew([{...template,id:'new',name:'最新模板'}]);await latest;resolveOld([{...template,id:'old',name:'旧模板'}]);await old;await flushPromises();expect(view.text()).toContain('最新模板');expect(view.text()).not.toContain('旧模板')
    const created=await mountRoute('/admin/course-templates/edit',courseRoutes,'super_admin');const editor=created.wrapper.getComponent(AdminCourseTemplatesWorkspace);expect(editor.findAll('option').map(option=>option.text())).toContain('晴空瑜伽');expect(editor.findAll('option').map(option=>option.text())).not.toContain('停用公司')
  })

  it('establishes a super-admin create baseline after company options load',async()=>{
    const {wrapper}=await mountRoute('/admin/course-templates/edit',courseRoutes,'super_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace),vm=view.vm as unknown as {form:Record<string,unknown>,dirty:boolean}
    expect(vm.dirty).toBe(false);vm.form.company_id=1;await flushPromises();expect(vm.dirty).toBe(true)
  })

  it('shows a safe retryable company-reference error in the super-admin editor',async()=>{
    vi.mocked(companiesApi.getList).mockRejectedValueOnce(new Error('technical-secret')).mockResolvedValueOnce([company])
    const {wrapper}=await mountRoute('/admin/course-templates/edit',courseRoutes,'super_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace)
    expect(view.text()).toContain('公司选项暂时无法读取');expect(view.text()).not.toContain('technical-secret');expect(view.findAll('option').map(option=>option.text())).not.toContain('晴空瑜伽')
    await view.findAll('button').find(button=>button.text()==='重试公司选项')!.trigger('click');await flushPromises()
    expect(view.text()).not.toContain('公司选项暂时无法读取');expect(view.findAll('option').map(option=>option.text())).toContain('晴空瑜伽')
  })

  it('creates a validated company template with an exact body and binds the real cover before leaving',async()=>{
    vi.mocked(courseTemplatesApi.create).mockImplementation(async payload=>({...template,...payload,id:'32',company_id:'1',cover:'media:newcover'}))
    const {wrapper,router}=await mountRoute('/admin/course-templates/edit',courseRoutes,'company_admin')
    const view=wrapper.getComponent(AdminCourseTemplatesWorkspace),vm=view.vm as unknown as {form:Record<string,unknown>}
    Object.assign(vm.form,{name:'  流瑜伽进阶  ',category:'group',default_duration_minutes:75,default_capacity:6,difficulty:'advanced',description:'进阶课程',count_cost:2,stored_value_cost:9900})
    const input=view.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'cover.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises()
    await view.get('form').trigger('submit');await flushPromises()
    expect(courseTemplatesApi.create).toHaveBeenCalledWith({name:'流瑜伽进阶',category:'group',default_duration_minutes:75,default_capacity:6,difficulty:'advanced',description:'进阶课程',cover:'media:newcover',count_cost:2,stored_value_cost:9900})
    expect(router.currentRoute.value.path).toBe('/admin/course-templates/32');expect(mediaApi.discard).not.toHaveBeenCalled()
  })

  it('hard-blocks invalid template numbers before the API and keeps the input',async()=>{
    const {wrapper}=await mountRoute('/admin/course-templates/edit',courseRoutes,'company_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace),vm=view.vm as unknown as {form:Record<string,unknown>,save:()=>Promise<void>}
    Object.assign(vm.form,{name:'   ',default_duration_minutes:1.5,default_capacity:1,count_cost:0,stored_value_cost:2.2});await vm.save();await flushPromises()
    expect(courseTemplatesApi.create).not.toHaveBeenCalled();expect(view.text()).toContain('请输入课程名称');expect(view.text()).toContain('至少 1 的整数')
  })

  it('maps only whitelisted template fields from a 400 response',async()=>{
    vi.mocked(courseTemplatesApi.create).mockRejectedValue({isAxiosError:true,response:{status:400,data:{error:{message:'technical-secret',details:{fields:{name:['duplicate'],internal_trace:['never render']}}}}}})
    const {wrapper}=await mountRoute('/admin/course-templates/edit',courseRoutes,'company_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace),vm=view.vm as unknown as {form:Record<string,unknown>,save:()=>Promise<void>}
    Object.assign(vm.form,{name:'流瑜伽',default_duration_minutes:60,default_capacity:6,count_cost:1,stored_value_cost:8800});await vm.save();await flushPromises()
    expect(view.text()).toContain('请检查此项填写');expect(view.text()).not.toContain('technical-secret');expect(view.text()).not.toContain('internal_trace')
  })

  it('keeps an unbound cover after business failure and discards it only when explicitly abandoned',async()=>{
    vi.mocked(courseTemplatesApi.create).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'course_template_name_conflict',message:'technical'}}}})
    const {wrapper}=await mountRoute('/admin/course-templates/edit',courseRoutes,'company_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace),vm=view.vm as unknown as {form:Record<string,unknown>};Object.assign(vm.form,{name:'流瑜伽'})
    const input=view.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'cover.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises();await view.get('form').trigger('submit');await flushPromises()
    expect(view.text()).toContain('该公司已存在同名课程模板');expect(view.text()).not.toContain('technical');expect(mediaApi.discard).not.toHaveBeenCalled()
    await view.get('.media-item button.danger').trigger('click');await flushPromises();expect(mediaApi.discard).toHaveBeenCalledWith('media:newcover')
  })

  it('discards an unbound cover after confirmed navigation but never directly discards an already-bound removal',async()=>{
    vi.mocked(courseTemplatesApi.create).mockRejectedValue({isAxiosError:true,response:{status:500,data:{error:{message:'保存失败'}}}});const confirm=vi.spyOn(window,'confirm').mockReturnValue(true)
    const failed=await mountRoute('/admin/course-templates/edit',courseRoutes,'company_admin');const failedView=failed.wrapper.getComponent(AdminCourseTemplatesWorkspace),failedVm=failedView.vm as unknown as {form:Record<string,unknown>};Object.assign(failedVm.form,{name:'流瑜伽'})
    const input=failedView.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'cover.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises();await failedView.get('form').trigger('submit');await flushPromises();await failed.router.push('/admin/course-templates');await flushPromises();expect(confirm).toHaveBeenCalled();expect(mediaApi.discard).toHaveBeenCalledWith('media:newcover');confirm.mockRestore()

    vi.clearAllMocks();const bound={...template,cover:'media:bound'};vi.mocked(courseTemplatesApi.getDetail).mockResolvedValue(bound);vi.mocked(courseTemplatesApi.update).mockImplementation(async(_id,payload)=>({...bound,...payload}));vi.mocked(mediaApi.getAccess).mockResolvedValue({reference:'media:bound',purpose:'course_template_cover',state:'available',object_id:31,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/thumb',expires_at:new Date(Date.now()+300000).toISOString()})
    const editing=await mountRoute('/admin/course-templates/31/edit',courseRoutes,'company_admin');const editor=editing.wrapper.getComponent(AdminCourseTemplatesWorkspace);await editor.get('.media-item button.danger').trigger('click');await editor.get('form').trigger('submit');await flushPromises();expect(courseTemplatesApi.update).toHaveBeenCalledWith('31',expect.objectContaining({cover:''}));expect(mediaApi.discard).not.toHaveBeenCalled()
  })

  it('keeps a disabled template after a history conflict and re-reads the authoritative state',async()=>{
    const disabled={...template,status:'disabled' as const};vi.mocked(courseTemplatesApi.getDetail).mockResolvedValue(disabled);vi.mocked(courseTemplatesApi.delete).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'course_template_has_history',message:'technical'}}}})
    const {wrapper}=await mountRoute('/admin/course-templates/31',courseRoutes,'company_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace);await view.findAll('button').find(button=>button.text()==='条件删除')!.trigger('click');await flushPromises();expect(courseTemplatesApi.delete).toHaveBeenCalledWith('31');expect(courseTemplatesApi.getDetail).toHaveBeenCalledTimes(2);expect(view.text()).toContain('课程模板已有场次或课时模板历史，只能停用');expect(view.text()).not.toContain('technical')
  })

  it('confirms template status changes, consumes the response, and blocks a concurrent opposite action',async()=>{
    let resolveUpdate!:(value:CourseTemplate)=>void;vi.mocked(courseTemplatesApi.update).mockImplementation(()=>new Promise(resolve=>{resolveUpdate=resolve}))
    const {wrapper}=await mountRoute('/admin/course-templates/31',courseRoutes,'company_admin');const view=wrapper.getComponent(AdminCourseTemplatesWorkspace),vm=view.vm as unknown as {changeStatus:(status:'active'|'disabled')=>Promise<void>}
    const first=vm.changeStatus('disabled');await vi.waitFor(()=>expect(courseTemplatesApi.update).toHaveBeenCalledTimes(1));const opposite=vm.changeStatus('disabled');resolveUpdate({...template,status:'disabled'});await Promise.all([first,opposite]);await flushPromises();expect(courseTemplatesApi.update).toHaveBeenCalledWith('31',{status:'disabled'});expect(view.text()).toContain('停用')
  })

  it('renders company-name lookup independently and keeps the template detail on lookup failure',async()=>{
    vi.mocked(companiesApi.getList).mockRejectedValue(new Error('offline'))
    const {wrapper}=await mountRoute('/admin/course-templates/31',courseRoutes,'company_admin')
    expect(wrapper.text()).toContain('流瑜伽');expect(wrapper.text()).toContain('公司名称暂时无法读取');expect(wrapper.text()).toContain('储值扣费（人民币分）')
  })

  it('submits Shanghai month filters and keeps only the latest schedule response',async()=>{
    const {wrapper}=await mountRoute('/admin/schedules',scheduleRoutes,'company_admin');const view=wrapper.getComponent(Schedule),vm=view.vm as unknown as {selectedDate:string;viewMode:string;storeId:string;trainerId:string;category:string;status:string;load:(background?:boolean)=>Promise<void>}
    vm.selectedDate='2099-02-12';vm.viewMode='month';vm.storeId='11';vm.trainerId='7';vm.category='group';vm.status='published';await vm.load(true)
    expect(schedulesApi.getList).toHaveBeenLastCalledWith({ordering:'starts_at',starts_from:'2099-02-01T00:00:00+08:00',starts_before:'2099-03-01T00:00:00+08:00',store_id:11,trainer_id:7,category:'group',status:'published'})
    vm.viewMode='week';await vm.load(true);expect(schedulesApi.getList).toHaveBeenLastCalledWith(expect.objectContaining({starts_from:'2099-02-09T00:00:00+08:00',starts_before:'2099-02-16T00:00:00+08:00'}))
    let resolveOld!:(value:CourseSchedule[])=>void,resolveNew!:(value:CourseSchedule[])=>void;vi.mocked(schedulesApi.getList).mockImplementationOnce(()=>new Promise(resolve=>{resolveOld=resolve})).mockImplementationOnce(()=>new Promise(resolve=>{resolveNew=resolve}))
    const old=vm.load(true),latest=vm.load(true);resolveNew([schedule('new','2099-02-13T10:00:00+08:00')]);await latest;resolveOld([schedule('old','2099-02-14T10:00:00+08:00')]);await old;await flushPromises()
    expect(view.text()).toContain('2099-02-13');expect(view.text()).not.toContain('2099-02-14');expect(view.text()).not.toContain('门店 ID')
  })

  it('locks a store-manager calendar to the JWT primary store by name',async()=>{
    await mountRoute('/admin/schedules',scheduleRoutes,'store_manager');expect(schedulesApi.getList).toHaveBeenCalledWith(expect.objectContaining({store_id:11}));expect(schedulesApi.getList).not.toHaveBeenCalledWith(expect.objectContaining({store_id:12}))
  })

  it('loads authoritative ADM28 facts and active references without treating edit as create',async()=>{
    const authoritative={...schedule(),bookings_count:2,mode:'recurring' as const}
    vi.mocked(schedulesApi.getDetail).mockResolvedValue(authoritative)
    const {wrapper}=await mountRoute('/admin/schedules/81/edit',scheduleRoutes,'company_admin')
    expect(schedulesApi.getDetail).toHaveBeenCalledWith('81');expect(storesApi.getList).toHaveBeenCalledWith();expect(roomsApi.getList).toHaveBeenCalledWith();expect(usersApi.getList).toHaveBeenCalledWith({role:'trainer'})
    expect(wrapper.text()).toContain('流瑜伽');expect(wrapper.text()).toContain('周期生成');expect(wrapper.text()).toContain('当前有效预约 2 人');expect(schedulesApi.create).not.toHaveBeenCalled();expect(schedulesApi.update).not.toHaveBeenCalled()
  })

  it('patches only changed ADM28 fields once and returns to the authoritative detail',async()=>{
    const updated={...schedule(),capacity:7};let resolveUpdate!:(value:CourseSchedule)=>void
    vi.mocked(schedulesApi.update).mockImplementation(()=>new Promise(resolve=>{resolveUpdate=resolve}))
    const {wrapper,router}=await mountRoute('/admin/schedules/81/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>,dirty:boolean}
    vm.form.capacity=7;await flushPromises();expect(vm.dirty).toBe(true);const first=vm.submit(),duplicate=vm.submit();expect(schedulesApi.update).toHaveBeenCalledTimes(1);expect(schedulesApi.update).toHaveBeenCalledWith('81',{capacity:7});resolveUpdate(updated);await Promise.all([first,duplicate]);await flushPromises()
    expect(router.currentRoute.value.path).toBe('/admin/schedules/81');expect(vm.dirty).toBe(false);expect(schedulesApi.create).not.toHaveBeenCalled()
  })

  it('hard-blocks invalid ADM28 capacity/deadline and preserves input across reference retry',async()=>{
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({...schedule(),bookings_count:4})
    const {wrapper}=await mountRoute('/admin/schedules/81/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>,loadReferences:()=>Promise<boolean>,dirty:boolean}
    vm.form.capacity=3;await vm.submit();expect(schedulesApi.update).not.toHaveBeenCalled();expect(view.text()).toContain('不能低于当前有效预约数')
    Object.assign(vm.form,{capacity:6,booking_deadline_local:'2099-01-03T10:00'});await vm.submit();expect(schedulesApi.update).not.toHaveBeenCalled();expect(view.text()).toContain('预约截止必须早于开始时间')
    Object.assign(vm.form,{booking_deadline_local:'',capacity:7});vi.mocked(roomsApi.getList).mockRejectedValueOnce(new Error('technical-secret'));await vm.loadReferences();await flushPromises();expect(vm.form.capacity).toBe(7);expect(vm.dirty).toBe(true);expect(view.text()).toContain('部分编辑选项暂时无法读取');expect(view.text()).not.toContain('technical-secret')
  })

  it('keeps an editable draft and safe field feedback after a 409 authoritative reread',async()=>{
    const latest={...schedule(),bookings_count:3};vi.mocked(schedulesApi.update).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'capacity_below_bookings',message:'technical-secret',details:{fields:{capacity:[{code:'minimum_value',secret:'hidden'}]}}}}}});vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce(schedule()).mockResolvedValueOnce(latest)
    const {wrapper}=await mountRoute('/admin/schedules/81/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>,dirty:boolean};vm.form.capacity=7;await vm.submit();await flushPromises()
    expect(schedulesApi.update).toHaveBeenCalledWith('81',{capacity:7});expect(schedulesApi.getDetail).toHaveBeenCalledTimes(2);expect(vm.form.capacity).toBe(7);expect(vm.dirty).toBe(true);expect(view.text()).toContain('当前输入已保留');expect(view.text()).not.toContain('technical-secret');expect(view.text()).not.toContain('[object Object]')
  })

  it('maps 400 edit fields to fixed Chinese and localizes immutable status facts',async()=>{
    vi.mocked(schedulesApi.update).mockRejectedValue({isAxiosError:true,response:{status:400,data:{error:{code:'validation_error',message:'technical-secret',details:{fields:{capacity:[{code:'secret_capacity_code'}],status:['forbidden']}}}}}})
    const {wrapper}=await mountRoute('/admin/schedules/81/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>};vm.form.capacity=7;await vm.submit();await flushPromises()
    expect(view.text()).toContain('请检查容量是否符合预约数和教室上限');expect(view.text()).toContain('已发布');expect(view.text()).not.toContain('published');expect(view.text()).not.toContain('technical-secret');expect(view.text()).not.toContain('secret_capacity_code')
  })

  it('guards dirty ADM28 navigation and releases the guard after a successful save',async()=>{
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(false);const {wrapper,router}=await mountRoute('/admin/schedules/81/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>,dirty:boolean};vm.form.capacity=7;await flushPromises();expect(vm.dirty).toBe(true)
    await router.push('/admin/schedules');expect(router.currentRoute.value.path).toBe('/admin/schedules/81/edit');expect(confirm).toHaveBeenCalledWith('场次修改尚未保存，确定离开吗？')
    vi.mocked(schedulesApi.update).mockResolvedValue({...schedule(),capacity:7});await vm.submit();await flushPromises();expect(router.currentRoute.value.path).toBe('/admin/schedules/81');expect(vm.dirty).toBe(false);confirm.mockRestore()
  })

  it.each(['trainer','student'] as const)('keeps ADM28 read-only for %s with zero reference and write calls',async role=>{
    const {wrapper}=await mountRoute('/admin/schedules/81/edit',scheduleRoutes,role)
    expect(schedulesApi.getDetail).toHaveBeenCalledWith('81');expect(wrapper.text()).toContain('仅可查看场次事实');expect(storesApi.getList).not.toHaveBeenCalled();expect(roomsApi.getList).not.toHaveBeenCalled();expect(usersApi.getList).not.toHaveBeenCalled();expect(schedulesApi.update).not.toHaveBeenCalled()
  })

  it('locks ADM28 to single and submits the exact single body',async()=>{
    let resolveCreate!:(value:CourseSchedule)=>void;vi.mocked(schedulesApi.create).mockImplementation(()=>new Promise(resolve=>{resolveCreate=resolve}))
    const {wrapper}=await mountRoute('/admin/schedules/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>,dirty:boolean};Object.assign(vm.form,{course_template_id:'31',store_id:'11',room_id:'21',trainer_id:'7',date:'2099-01-03',start_time:'10:00',capacity:6,booking_deadline_minutes:30,publish:false});expect(vm.dirty).toBe(true);const first=vm.submit(),duplicate=vm.submit();expect(schedulesApi.create).toHaveBeenCalledTimes(1);resolveCreate(schedule());await Promise.all([first,duplicate]);await flushPromises()
    expect(view.find('input[type="radio"]').exists()).toBe(false);expect(schedulesApi.create).toHaveBeenCalledWith({course_template_id:31,store_id:11,room_id:21,trainer_id:7,capacity:6,publish:false,mode:'single',starts_at:'2099-01-03T10:00:00+08:00',ends_at:'2099-01-03T11:00:00+08:00',booking_deadline:'2099-01-03T09:30:00+08:00'})
    expect(vm.dirty).toBe(false)
  })

  it('locks ADM29 to recurring, normalizes weekdays, and renders authoritative independent results',async()=>{
    const first={...schedule('91','2099-01-03T10:00:00+08:00'),mode:'recurring' as const},second={...schedule('92','2099-01-05T10:00:00+08:00'),mode:'recurring' as const};vi.mocked(schedulesApi.create).mockResolvedValue({created_count:2,results:[first,second]})
    const {wrapper}=await mountRoute('/admin/schedules/recurring/new',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>};Object.assign(vm.form,{course_template_id:'31',store_id:'11',room_id:'21',trainer_id:'7',date:'2099-01-01',start_time:'10:00',capacity:6,booking_deadline_minutes:15,publish:true,weeks:4,weekdays:[5,3,5]});await vm.submit();await flushPromises()
    expect(schedulesApi.create).toHaveBeenCalledWith({course_template_id:31,store_id:11,room_id:21,trainer_id:7,capacity:6,publish:true,mode:'recurring',recurrence:{start_date:'2099-01-01',weekdays:[3,5],weeks:4,start_time:'10:00',end_time:'11:00',booking_deadline_minutes:15}})
    expect(view.text()).toContain('已创建 2 节独立场次');expect(view.text()).toContain('2099/1/3');expect(view.text()).toContain('2099/1/5');expect(view.text()).not.toContain('整系列')
  })

  it('hard-blocks invalid capacity and reports recurring conflicts as all-or-nothing',async()=>{
    const {wrapper}=await mountRoute('/admin/schedules/recurring/new',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>};Object.assign(vm.form,{course_template_id:'31',store_id:'11',room_id:'21',trainer_id:'7',date:'2099-01-01',start_time:'10:00',capacity:9,weeks:4,weekdays:[3]});await vm.submit();expect(schedulesApi.create).not.toHaveBeenCalled();expect(view.text()).toContain('不能超过教室容量')
    Object.assign(vm.form,{capacity:6});vi.mocked(schedulesApi.create).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'schedule_time_conflict',message:'technical',details:{secret:true}}}}});await vm.submit();await flushPromises();expect(view.text()).toContain('整批未创建');expect(view.text()).not.toContain('technical');expect(view.text()).not.toContain('schedule_time_conflict')
  })

  it('hard-blocks invalid recurrence, deadline, date and inactive references before writing',async()=>{
    const {wrapper}=await mountRoute('/admin/schedules/recurring/new',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,submit:()=>Promise<void>};const valid={course_template_id:'31',store_id:'11',room_id:'21',trainer_id:'7',date:'2099-01-01',start_time:'10:00',capacity:6,weeks:4,weekdays:[3]}
    Object.assign(vm.form,valid,{weekdays:[]});await vm.submit();expect(view.text()).toContain('请选择周一至周日');Object.assign(vm.form,valid,{weeks:53});await vm.submit();expect(view.text()).toContain('1–52');Object.assign(vm.form,valid,{booking_deadline_minutes:-1});await vm.submit();expect(view.text()).toContain('非负整数');Object.assign(vm.form,valid,{booking_deadline_minutes:0,date:'2020-02-30'});await vm.submit();expect(view.text()).toContain('有效且不跨日');Object.assign(vm.form,valid,{course_template_id:'999'});await vm.submit();expect(view.text()).toContain('当前范围内正常');expect(schedulesApi.create).not.toHaveBeenCalled()
  })

  it('isolates reference-data failure and keeps the form retryable without technical details',async()=>{
    vi.mocked(roomsApi.getList).mockRejectedValue(new Error('technical-secret'));const {wrapper}=await mountRoute('/admin/schedules/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm);expect(view.text()).toContain('部分排课选项暂时无法读取');expect(view.text()).not.toContain('technical-secret');expect(view.text()).toContain('重试选项')
  })

  it('keeps schedule input dirty across failed and successful reference retries',async()=>{
    const {wrapper}=await mountRoute('/admin/schedules/edit',scheduleRoutes,'company_admin');const view=wrapper.getComponent(ScheduleForm),vm=view.vm as unknown as {form:Record<string,unknown>,dirty:boolean,load:()=>Promise<void>}
    vm.form.date='2099-01-03';await flushPromises();expect(vm.dirty).toBe(true)
    vi.mocked(roomsApi.getList).mockRejectedValueOnce(new Error('technical-secret'));await vm.load();await flushPromises();expect(vm.form.date).toBe('2099-01-03');expect(vm.dirty).toBe(true);expect(view.text()).toContain('部分排课选项暂时无法读取');expect(view.text()).not.toContain('technical-secret')
    vi.mocked(roomsApi.getList).mockResolvedValueOnce([room]);await vm.load();await flushPromises();expect(vm.form.date).toBe('2099-01-03');expect(vm.dirty).toBe(true);expect(view.text()).not.toContain('部分排课选项暂时无法读取')
  })
})
