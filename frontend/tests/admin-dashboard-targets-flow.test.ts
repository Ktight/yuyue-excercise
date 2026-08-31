import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { nextTick } from 'vue'

import { type AuthenticatedUser, type UserRole, usersApi } from '@/api/modules/auth'
import { alertsApi } from '@/api/modules/alerts'
import { dashboardApi, type ManagementDashboard } from '@/api/modules/dashboard'
import { studentsApi } from '@/api/modules/members'
import { schedulesApi } from '@/api/modules/courses'
import { attendanceApi } from '@/api/modules/attendance'
import { classRecordsApi } from '@/api/modules/training'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import AdminDashboardWorkspace from '@/components/admin/AdminDashboardWorkspace.vue'
import AdminPageRenderer from '@/views/admin/AdminPageRenderer.vue'
import { useAlertsStore } from '@/stores/alerts'
import { useAuthStore } from '@/stores/auth'

const companyAdmin:AuthenticatedUser={id:'7',mobile:'13800000007',name:'公司管理员',avatar:'',role:'company_admin',company_id:'2',primary_store_id:null,status:'active'}
const manager=(role:'super_admin'|'company_admin'|'store_manager'):AuthenticatedUser=>({...companyAdmin,role,company_id:role==='super_admin'?null:'2',primary_store_id:role==='store_manager'?'11':null})
const scopeFor=(actor:AuthenticatedUser)=>actor.role==='super_admin'?{type:'platform',company_id:null,store_id:null}:actor.role==='company_admin'?{type:'company',company_id:'2',store_id:null}:{type:'store',company_id:'2',store_id:'11'}
const dashboard=(actor=companyAdmin,overrides:Partial<ManagementDashboard>={}):ManagementDashboard=>({
  kind:'management',role:actor.role,scope:scopeFor(actor),period:{start_date:'2026-08-01',end_date:'2026-08-28'},
  summary:{student_total:10,active_student_count:6,new_student_count:2,course_count:12,booking_count:20,attendance:{present:7,late:1,absent:1,leave:1,total:10,attendance_rate:80}},
  new_students_by_month:[{month:'2026-08',count:2}],
  stores:[{store_id:'11',company_id:'2',name:'中心店',course_count:12,booking_count:20,attendance_rate:80,occupied_minutes:600,available_room_minutes:1200,utilization_rate:50}],
  trainer_ranking:[{trainer_id:'21',name:'林教练',course_count:8,service_student_count:6,average_rating:4.5}],
  membership_consumption:{count_units:6,stored_value_cents:1234},...overrides,
})

const wrappers:VueWrapper[]=[]
const deferred=<T>()=>{let resolve!:(value:T)=>void,reject!:(reason?:unknown)=>void;const promise=new Promise<T>((ok,no)=>{resolve=ok;reject=no});return{promise,resolve,reject}}
function setup(actor:AuthenticatedUser){const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='token';auth.user=actor;return pinia}
function renderDashboardContext(actor=companyAdmin){const pinia=setup(actor),wrapper=mount(AdminDashboardWorkspace,{global:{plugins:[pinia],stubs:{LoadingSpinner:true,FactChart:{props:['labels','values','label'],template:'<div data-testid="fact-chart">{{label}}|{{labels.join(",")}}|{{values.join(",")}}</div>',},RouterLink:{props:['to'],template:'<a :href="to"><slot/></a>'}}}});wrappers.push(wrapper);return{pinia,wrapper}}
function renderDashboard(actor=companyAdmin){return renderDashboardContext(actor).wrapper}

describe('F-ADMIN final coverage: ADM01 and ADM16/17',()=>{
  beforeEach(()=>{vi.restoreAllMocks();vi.useFakeTimers();vi.setSystemTime(new Date('2026-08-28T04:00:00Z'));vi.spyOn(dashboardApi,'get').mockResolvedValue(dashboard())})
  afterEach(()=>{for(const wrapper of wrappers.splice(0))if(wrapper.exists())wrapper.unmount();vi.useRealTimers()})

  it.each<[UserRole,'active'|'disabled']>([['trainer','active'],['student','active'],['company_admin','disabled']])('ADM01 hard-blocks %s/%s before dashboard reads',async(role,status)=>{
    const wrapper=renderDashboard({...companyAdmin,role,status});await flushPromises()
    expect(dashboardApi.get).not.toHaveBeenCalled();expect(wrapper.text()).toContain('仅正常状态的管理账号可查看经营看板')
  })

  it.each(['super_admin','company_admin','store_manager'] as const)('ADM01 uses a true parameterless default and verifies the %s scope',async(role)=>{
    const actor=manager(role);vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard(actor))
    const wrapper=renderDashboard(actor);await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledWith();expect(wrapper.text()).toContain('课程量12');expect(wrapper.text()).toContain('中心店')
  })

  it('ADM01 shows the server-confirmed default period without inferring it from empty inputs',async()=>{
    const wrapper=renderDashboard();await flushPromises()
    expect((wrapper.get('[data-testid="management-start"]').element as HTMLInputElement).value).toBe('')
    expect((wrapper.get('[data-testid="management-end"]').element as HTMLInputElement).value).toBe('')
    expect(wrapper.get('[data-testid="management-confirmed-period"]').text()).toBe('统计区间：2026-08-01 至 2026-08-28')
  })

  it('ADM01 sends exact complete dates and rejects incomplete, fake, reverse, future and 367-day ranges locally',async()=>{
    const wrapper=renderDashboard();await flushPromises();vi.mocked(dashboardApi.get).mockClear()
    const start=wrapper.get('[data-testid="management-start"]'),end=wrapper.get('[data-testid="management-end"]')
    for(const [left,right] of [['2026-08-01',''],['2026-02-30','2026-08-28'],['2026-08-29','2026-08-28'],['2026-08-01','2026-08-29'],['2025-08-27','2026-08-28']]){
      await start.setValue(left);await end.setValue(right);await wrapper.get('[data-testid="management-period-form"]').trigger('submit');await flushPromises()
    }
    expect(dashboardApi.get).not.toHaveBeenCalled();expect(wrapper.text()).toContain('请先修正日期范围')
    await start.setValue('2026-08-01');await end.setValue('2026-08-28');vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard())
    await wrapper.get('[data-testid="management-period-form"]').trigger('submit');await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledWith({start_date:'2026-08-01',end_date:'2026-08-28'})
    vi.mocked(dashboardApi.get).mockClear();const vm=wrapper.vm as unknown as {load:(value:unknown)=>Promise<boolean>};await vm.load({start_date:'2026-08-01',end_date:'2026-08-28',company_id:'99'});expect(dashboardApi.get).not.toHaveBeenCalled()
  })

  it('ADM01 blocks malformed manager identities before a request',async()=>{
    for(const actor of [{...manager('company_admin'),company_id:null},{...manager('store_manager'),primary_store_id:null},{...manager('super_admin'),id:'account-secret'}]){vi.mocked(dashboardApi.get).mockClear();const wrapper=renderDashboard(actor);await flushPromises();expect(dashboardApi.get).not.toHaveBeenCalled();expect(wrapper.text()).toContain('仅正常状态的管理账号可查看经营看板');wrapper.unmount()}
  })

  it('ADM01 single-flights the same range and lets only the latest range settle UI and locks',async()=>{
    const wrapper=renderDashboard();await flushPromises();vi.mocked(dashboardApi.get).mockReset()
    const a=deferred<ManagementDashboard>(),b=deferred<ManagementDashboard>();vi.mocked(dashboardApi.get).mockImplementationOnce(()=>a.promise).mockImplementationOnce(()=>b.promise)
    const vm=wrapper.vm as unknown as {load:(params:{start_date:string;end_date:string})=>Promise<boolean>}
    const pa=vm.load({start_date:'2026-08-01',end_date:'2026-08-10'}),duplicate=vm.load({start_date:'2026-08-01',end_date:'2026-08-10'})
    expect(dashboardApi.get).toHaveBeenCalledTimes(1);await nextTick();expect(wrapper.get('[data-testid="management-start"]').attributes('disabled')).toBeDefined()
    const pb=vm.load({start_date:'2026-08-11',end_date:'2026-08-20'});expect(dashboardApi.get).toHaveBeenCalledTimes(2)
    b.resolve(dashboard(companyAdmin,{period:{start_date:'2026-08-11',end_date:'2026-08-20'},summary:{...dashboard().summary,course_count:22}}));await pb
    a.reject({isAxiosError:true,response:{status:500,data:{error:{code:'server-secret'}}}});await pa;await duplicate
    expect(wrapper.text()).toContain('课程量22');expect(wrapper.text()).not.toContain('server-secret');expect(wrapper.get('[data-testid="management-start"]').attributes('disabled')).toBeUndefined()
  })

  it('ADM01 lets the final A intent consume its shared A request in an A to B to A race',async()=>{
    const wrapper=renderDashboard();await flushPromises();vi.mocked(dashboardApi.get).mockReset()
    const a=deferred<ManagementDashboard>(),b=deferred<ManagementDashboard>();vi.mocked(dashboardApi.get).mockImplementationOnce(()=>a.promise).mockImplementationOnce(()=>b.promise)
    const vm=wrapper.vm as unknown as {load:(params:{start_date:string;end_date:string})=>Promise<boolean>}
    const rangeA={start_date:'2026-08-01',end_date:'2026-08-10'},rangeB={start_date:'2026-08-11',end_date:'2026-08-20'}
    const firstA=vm.load(rangeA),requestB=vm.load(rangeB),finalA=vm.load(rangeA)
    expect(dashboardApi.get).toHaveBeenCalledTimes(2)
    b.resolve(dashboard(companyAdmin,{period:rangeB,summary:{...dashboard().summary,course_count:22}}));await requestB;await nextTick()
    expect(wrapper.text()).not.toContain('课程量22');expect(wrapper.get('[data-testid="management-start"]').attributes('disabled')).toBeDefined()
    a.resolve(dashboard(companyAdmin,{period:rangeA,summary:{...dashboard().summary,course_count:11}}));await firstA;await finalA;await nextTick()
    expect(wrapper.text()).toContain('课程量11');expect(wrapper.text()).not.toContain('课程量22');expect(wrapper.get('[data-testid="management-start"]').attributes('disabled')).toBeUndefined()
  })

  it('ADM01 rejects wrong dashboard identity, scope, period and summary mathematics',async()=>{
    const variants:unknown[]=[
      {...dashboard(),kind:'trainer'}, {...dashboard(),role:'store_manager'}, {...dashboard(),scope:{type:'company',company_id:'99',store_id:null}},
      {...dashboard(),period:{start_date:'2026-08-02',end_date:'2026-08-28'}},
      {...dashboard(),summary:{...dashboard().summary,student_total:5,active_student_count:6}},
      {...dashboard(),summary:{...dashboard().summary,attendance:{present:7,late:1,absent:1,leave:1,total:9,attendance_rate:80}}},
      {...dashboard(),summary:{...dashboard().summary,attendance:{present:1,late:1,absent:1,leave:0,total:3,attendance_rate:66.6}}},
    ]
    for(const value of variants){vi.mocked(dashboardApi.get).mockReset().mockResolvedValue(value as ManagementDashboard);const wrapper=renderDashboard();await flushPromises();expect(wrapper.find('[data-testid="management-metrics"]').exists()).toBe(false);expect(wrapper.text()).toContain('经营看板返回异常');wrapper.unmount()}
  })

  it('ADM01 isolates malformed month, store and trainer rows while rendering valid facts',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard(companyAdmin,{
      new_students_by_month:[{month:'2026-07',count:1},{month:'technical-secret',count:99}] as never,
      stores:[dashboard().stores[0],{...dashboard().stores[0],store_id:'12',company_id:'99',name:'foreign-secret'}],
      trainer_ranking:[dashboard().trainer_ranking[0],{trainer_id:'22',name:'<script>trainer-secret</script>',course_count:1,service_student_count:1,average_rating:5}],
    }))
    const wrapper=renderDashboard();await flushPromises()
    expect(wrapper.text()).toContain('2026-07新增 1 人');expect(wrapper.text()).toContain('中心店');expect(wrapper.text()).toContain('林教练')
    expect(wrapper.text()).toContain('部分新增学员趋势数据异常，已隐藏');expect(wrapper.text()).toContain('部分门店统计数据异常，已隐藏');expect(wrapper.text()).toContain('部分训练师授课量数据异常，已隐藏')
    expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('foreign-secret');expect(wrapper.text()).not.toContain('trainer-secret')
  })

  it('ADM01 distinguishes wholly malformed partitions from authoritative empty arrays',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard(companyAdmin,{new_students_by_month:[{month:'bad',count:1}] as never,stores:[{technical:'secret'}] as never,trainer_ranking:[{technical:'secret'}] as never}))
    let wrapper=renderDashboard();await flushPromises()
    for(const text of ['新增学员趋势数据无法确认','门店统计数据无法确认','训练师授课量数据无法确认'])expect(wrapper.text()).toContain(text)
    expect(wrapper.text()).not.toContain('当前区间暂无新增学员');expect(wrapper.text()).not.toContain('当前范围暂无门店统计');expect(wrapper.text()).not.toContain('暂无训练师统计');wrapper.unmount()
    vi.mocked(dashboardApi.get).mockReset().mockResolvedValueOnce(dashboard(companyAdmin,{new_students_by_month:[],stores:[],trainer_ranking:[]}));wrapper=renderDashboard();await flushPromises()
    for(const text of ['当前区间暂无新增学员','当前范围暂无门店统计','暂无训练师统计'])expect(wrapper.text()).toContain(text)
  })

  it('ADM01 renders null denominators explicitly and never plots them as zero',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard(companyAdmin,{
      summary:{...dashboard().summary,attendance:{present:0,late:0,absent:0,leave:0,total:0,attendance_rate:null}},
      stores:[{...dashboard().stores[0],attendance_rate:null,occupied_minutes:0,available_room_minutes:0,utilization_rate:null}],
      trainer_ranking:[{...dashboard().trainer_ranking[0],average_rating:null}],
    }))
    const wrapper=renderDashboard();await flushPromises()
    for(const text of ['暂无正式出勤','暂无可用场地时段','暂无评分'])expect(wrapper.text()).toContain(text)
    expect(wrapper.text()).not.toContain('正式出勤率—');expect(wrapper.get('[data-testid="store-utilization-chart"]').text()).not.toContain('中心店|0')
  })

  it('ADM01 rejects duplicate or wrongly ordered partitions and validates integer net consumption',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard(companyAdmin,{
      new_students_by_month:[{month:'2026-08',count:1},{month:'2026-08',count:2}],
      stores:[dashboard().stores[0],{...dashboard().stores[0]}],
      trainer_ranking:[{trainer_id:'21',name:'甲教练',course_count:1,service_student_count:1,average_rating:4},{trainer_id:'22',name:'乙教练',course_count:2,service_student_count:1,average_rating:4}],
      membership_consumption:{count_units:-2,stored_value_cents:-345},
    }))
    let wrapper=renderDashboard();await flushPromises();for(const text of ['新增学员趋势数据无法确认','门店统计数据无法确认','训练师授课量数据无法确认','会员净消耗：-2 次 · ¥-3.45'])expect(wrapper.text()).toContain(text);wrapper.unmount()
    vi.mocked(dashboardApi.get).mockReset().mockResolvedValueOnce(dashboard(companyAdmin,{membership_consumption:{count_units:1.5,stored_value_cents:100} as never}));wrapper=renderDashboard();await flushPromises();expect(wrapper.find('[data-testid="management-metrics"]').exists()).toBe(false);expect(wrapper.text()).toContain('经营看板返回异常')
  })

  it('ADM01 preserves confirmed partitions on malformed background data and clears them only on authoritative empty arrays',async()=>{
    const wrapper=renderDashboard();await flushPromises();expect(wrapper.text()).toContain('中心店');expect(wrapper.text()).toContain('林教练')
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard(companyAdmin,{new_students_by_month:[{month:'bad',count:9}] as never,stores:[{name:'store-secret'}] as never,trainer_ranking:[{name:'trainer-secret'}] as never}))
    const vm=wrapper.vm as unknown as {load:()=>Promise<boolean>};await vm.load();await flushPromises()
    expect(wrapper.text()).toContain('中心店');expect(wrapper.text()).toContain('林教练');expect(wrapper.text()).toContain('数据无法确认');expect(wrapper.text()).not.toContain('store-secret');expect(wrapper.text()).not.toContain('trainer-secret')
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard(companyAdmin,{new_students_by_month:[],stores:[],trainer_ranking:[]}));await vm.load();await flushPromises()
    expect(wrapper.text()).not.toContain('中心店');expect(wrapper.text()).not.toContain('林教练');expect(wrapper.text()).toContain('当前范围暂无门店统计')
  })

  it.each([[400,'date_order','结束日期不能早于开始日期'],[400,'future_end_date','结束日期不能晚于今天'],[400,'date_range_too_large','统计区间最多为 366 个自然日'],[401,'auth-secret','登录状态已失效'],[403,'scope-secret','当前账号无权查看经营看板'],[404,'missing-secret','经营看板不存在或当前不可见'],[409,'conflict-secret','经营看板读取失败'],[500,'server-secret','经营看板暂不可用']] as const)('ADM01 maps %s/%s safely and retries the frozen attempt',async(status,code,expected)=>{
    vi.mocked(dashboardApi.get).mockRejectedValueOnce({isAxiosError:true,response:{status,data:{error:{code,message:'<b>technical-secret</b>',details:{internal_id:'991'}}}}}).mockResolvedValueOnce(dashboard())
    const wrapper=renderDashboard();await flushPromises();expect(wrapper.text()).toContain(expected);for(const hidden of [code,'technical-secret','internal_id','991','HTTP','OpenAPI'])expect(wrapper.text()).not.toContain(hidden)
    await wrapper.get('[data-testid="retry-management-dashboard"]').trigger('click');await flushPromises();expect(dashboardApi.get).toHaveBeenLastCalledWith();expect(wrapper.text()).toContain('课程量12')
  })

  it('ADM01 keeps local validation separate from request retry',async()=>{
    vi.mocked(dashboardApi.get).mockRejectedValueOnce({isAxiosError:true,request:{}});const wrapper=renderDashboard();await flushPromises();expect(wrapper.find('[data-testid="retry-management-dashboard"]').exists()).toBe(true)
    await wrapper.get('[data-testid="management-start"]').setValue('bad');await wrapper.get('[data-testid="management-end"]').setValue('2026-08-28');await wrapper.get('[data-testid="management-period-form"]').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('请先修正日期范围');expect(wrapper.find('[data-testid="retry-management-dashboard"]').exists()).toBe(false);expect(dashboardApi.get).toHaveBeenCalledTimes(1)
  })

  it('ADM01 reuses confirmed alert-store facts without fetching or inventing an unknown zero',async()=>{
    const alertRead=vi.spyOn(alertsApi,'list');const {pinia,wrapper}=renderDashboardContext();const alerts=useAlertsStore(pinia);await flushPromises()
    expect(wrapper.text()).toContain('进入提醒中心确认最新状态');expect(wrapper.text()).not.toContain('0 条提醒');expect(wrapper.get('[data-testid="management-alert-entry"]').attributes('href')).toBe('/admin/alerts')
    alerts.synchronize(3,[]);await nextTick();expect(wrapper.text()).toContain('3 条提醒待查看');expect(alertRead).not.toHaveBeenCalled()
  })

  it.each(['super_admin','company_admin','store_manager','trainer','student'] as const)('ADM16/17 keep %s in a disabled target with all business reads at zero',async(role)=>{
    const actor={...manager('company_admin'),role,company_id:role==='super_admin'?null:'2'} as AuthenticatedUser,pinia=setup(actor)
    const reads=[vi.spyOn(usersApi,'getList').mockResolvedValue([]),vi.spyOn(studentsApi,'getList').mockResolvedValue([]),vi.spyOn(dashboardApi,'get').mockResolvedValue(dashboard()),vi.spyOn(schedulesApi,'getList').mockResolvedValue([]),vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([]),vi.spyOn(classRecordsApi,'list').mockResolvedValue({count:0,next:null,previous:null,results:[]} as never),vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])]
    for(const pageId of ['ADM16','ADM17'] as const){const wrapper=mount(AdminPageRenderer,{props:{pageId},global:{plugins:[pinia],stubs:{RouterLink:true}}});wrappers.push(wrapper);await flushPromises();expect(wrapper.text()).toContain('暂未开放');expect(wrapper.text()).toContain(pageId==='ADM16'?'独立教练名册':'教练详情与教学汇总');for(const control of wrapper.findAll('input,select,textarea,button'))expect(control.attributes('disabled')).toBeDefined()}
    for(const read of reads)expect(read).not.toHaveBeenCalled()
  })
})
