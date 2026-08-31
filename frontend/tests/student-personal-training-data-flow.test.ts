import { flushPromises, mount } from '@vue/test-utils'
import type { AxiosError } from 'axios'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { nextTick } from 'vue'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { UserRole } from '@/api/modules/auth'
import { dashboardApi, type DashboardParams, type StudentDashboard } from '@/api/modules/dashboard'
import { assessmentsApi, studentsApi, type Assessment, type StudentProfile } from '@/api/modules/members'
import { bookingApi } from '@/api/modules/courses'
import { classRecordsApi } from '@/api/modules/training'
import { useAuthStore } from '@/stores/auth'
import TrainingInsights from '@/views/student/TrainingInsights.vue'

vi.mock('@/api/modules/dashboard', async importOriginal => {
  const actual=await importOriginal<typeof import('@/api/modules/dashboard')>()
  return{...actual,dashboardApi:{get:vi.fn()}}
})
vi.mock('@/api/modules/members', async importOriginal => {
  const actual=await importOriginal<typeof import('@/api/modules/members')>()
  return{...actual,studentsApi:{...actual.studentsApi,getList:vi.fn()},assessmentsApi:{...actual.assessmentsApi,getList:vi.fn()}}
})
vi.mock('@/api/modules/courses', async importOriginal => {
  const actual=await importOriginal<typeof import('@/api/modules/courses')>()
  return{...actual,bookingApi:{...actual.bookingApi,getMyBookings:vi.fn()}}
})
vi.mock('@/api/modules/training', async importOriginal => {
  const actual=await importOriginal<typeof import('@/api/modules/training')>()
  return{...actual,classRecordsApi:{...actual.classRecordsApi,list:vi.fn()}}
})

const actorId='9',studentId='31',companyId='2'
const defaultPeriod={start_date:'2026-05-31',end_date:'2026-08-28'}
const profile:StudentProfile={id:studentId,company_id:companyId,account:{id:actorId,mobile:'13800000000',name:'周同学',avatar:'',status:'active'},home_store:{id:'4',name:'滨江店'},primary_trainer:{id:'7',name:'林教练'},gender:'female',birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'改善肩颈',preferred_style:'哈他',status:'active',membership:{kind:'count',starts_on:'2026-01-01',expires_on:'2027-01-01',balance:10,validity_status:'active'},latest_assessment:null,latest_class_date:null,created_at:'2026-01-01T00:00:00+08:00',updated_at:'2026-08-01T00:00:00+08:00'}
const assessment=(id='51',date='2026-08-20'):Assessment=>({id,company_id:companyId,student_id:studentId,recorder:{id:'7',name:'林教练'},assess_date:date,height:165,weight:55,posture_spine:'正常',posture_pelvis:'稳定',posture_shoulder:'平衡',flexibility_score:8,core_strength_score:7,photos:[],notes:'状态稳定',created_at:`${date}T10:00:00+08:00`,updated_at:`${date}T10:00:00+08:00`})
const dashboard=(overrides:Partial<StudentDashboard>={}):StudentDashboard=>({kind:'student',role:'student',scope:{type:'student',student_id:studentId,company_id:companyId},period:defaultPeriod,summary:{completed_record_count:3,average_rating:4.5,attendance:{present:2,late:1,absent:1,leave:0,total:4,attendance_rate:75}},rating_trend:[{week_start:'2026-08-03',average_rating:4},{week_start:'2026-08-10',average_rating:5}],next_booking:{booking_id:'91',schedule_id:'81',name:'流瑜伽',store_name:'滨江店',trainer_name:'林教练',starts_at:'2026-08-29T10:00:00+08:00',ends_at:'2026-08-29T11:00:00+08:00'},active_plan:{plan_id:'71',title:'肩颈改善',start_date:'2026-08-01',end_date:'2026-10-01',status:'active'},...overrides})
function deferred<T>(){let resolve!:(value:T)=>void,reject!:(reason?:unknown)=>void;const promise=new Promise<T>((yes,no)=>{resolve=yes;reject=no});return{promise,resolve,reject}}
const responseError=(status:number,code:string)=>({isAxiosError:true,response:{status,data:{error:{code,message:'technical-secret<script>',details:{internal_id:'991'}}}}}) as unknown as AxiosError
type Vm={start:string;end:string;applyRange:()=>Promise<boolean>;loadDashboard:(params:DashboardParams)=>Promise<boolean>;retryDashboard:()=>Promise<boolean>|boolean;retryProfile:()=>Promise<boolean>|boolean;retryAssessments:()=>Promise<boolean>|boolean}

describe('S12 student personal training data',()=>{
  let pinia:Pinia
  beforeEach(()=>{
    vi.clearAllMocks();vi.useFakeTimers({toFake:['Date']});vi.setSystemTime(new Date('2026-08-27T16:30:00Z'))
    pinia=createPinia();setActivePinia(pinia)
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard())
    vi.mocked(studentsApi.getList).mockResolvedValue([profile])
    vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment()])
  })
  function setUser(role:UserRole,status:'active'|'disabled'='active'){useAuthStore(pinia).user={id:actorId,mobile:'13800000000',name:'测试账号',avatar:'',role,company_id:role==='super_admin'?null:companyId,primary_store_id:role==='super_admin'?null:'4',status}}
  function render(role:UserRole='student'){setUser(role);return mount(TrainingInsights,{global:{plugins:[pinia],stubs:{RouterLink:{template:'<a><slot /></a>'},'van-loading':true}}})}

  it('uses the exact Shanghai 90-day default and only the dashboard plus own assessment reads',async()=>{
    const wrapper=render();await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledWith(defaultPeriod)
    expect(studentsApi.getList).toHaveBeenCalledWith()
    expect(assessmentsApi.getList).toHaveBeenCalledWith(studentId)
    expect(bookingApi.getMyBookings).not.toHaveBeenCalled();expect(classRecordsApi.list).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('2026-05-31 至 2026-08-28')
  })

  it('enforces all five roles and disabled student at the component boundary',async()=>{
    for(const role of ['super_admin','company_admin','store_manager','trainer'] as const){vi.clearAllMocks();const wrapper=render(role);await flushPromises();expect(dashboardApi.get,role).not.toHaveBeenCalled();expect(studentsApi.getList,role).not.toHaveBeenCalled();expect(wrapper.text()).toContain('仅学员可查看个人训练数据');wrapper.unmount()}
    vi.clearAllMocks();setUser('student','disabled');const disabled=mount(TrainingInsights,{global:{plugins:[pinia],stubs:{RouterLink:true}}});await flushPromises();expect(dashboardApi.get).not.toHaveBeenCalled();expect(disabled.text()).toContain('仅学员可查看个人训练数据')
  })

  it('rejects incomplete, impossible, reversed, future, 367-day and injected ranges with zero request',async()=>{
    const wrapper=render();await flushPromises();vi.mocked(dashboardApi.get).mockClear();const vm=wrapper.vm as unknown as Vm
    for(const [start,end,text] of [['','2026-08-28','请输入完整的开始日期'],['2026-02-30','2026-03-01','请输入真实有效的开始日期'],['2026-08-20','2026-08-19','结束日期不能早于开始日期'],['2026-08-20','2026-08-29','结束日期不能晚于今天'],['2025-08-27','2026-08-28','最多为 366 个自然日']] as const){vm.start=start;vm.end=end;await vm.applyRange();expect(wrapper.text()).toContain(text)}
    await vm.loadDashboard({start_date:'2026-08-01',end_date:'2026-08-28',student_id:'99'} as never)
    expect(dashboardApi.get).not.toHaveBeenCalled()
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({period:{start_date:'2026-08-01',end_date:'2026-08-28'}}));vm.start='2026-08-01';vm.end='2026-08-28';await vm.applyRange();expect(dashboardApi.get).toHaveBeenCalledWith({start_date:'2026-08-01',end_date:'2026-08-28'})
  })

  it('single-flights one range and lets only the latest distinct range commit',async()=>{
    const wrapper=render();await flushPromises();vi.mocked(dashboardApi.get).mockReset();const a=deferred<StudentDashboard>(),b=deferred<StudentDashboard>();vi.mocked(dashboardApi.get).mockImplementationOnce(()=>a.promise).mockImplementationOnce(()=>b.promise);const vm=wrapper.vm as unknown as Vm
    vm.start='2026-08-01';vm.end='2026-08-10';const ar=vm.applyRange(),dup=vm.applyRange();await nextTick();expect(dashboardApi.get).toHaveBeenCalledTimes(1);expect(wrapper.get('[data-testid="data-start"]').attributes('disabled')).toBeDefined()
    vm.start='2026-08-11';vm.end='2026-08-20';const br=vm.applyRange();expect(dashboardApi.get).toHaveBeenCalledTimes(2);b.resolve(dashboard({period:{start_date:'2026-08-11',end_date:'2026-08-20'},summary:{completed_record_count:9,average_rating:5,attendance:{present:1,late:0,absent:0,leave:0,total:1,attendance_rate:100}}}));await br;a.reject(responseError(500,'secret'));await ar;await dup
    expect(wrapper.text()).toContain('完成课次9');expect(wrapper.text()).toContain('2026-08-11 至 2026-08-20');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('preserves an old dashboard on malformed background refresh and recovers the same range',async()=>{
    const wrapper=render();await flushPromises();const vm=wrapper.vm as unknown as Vm
    vi.mocked(dashboardApi.get).mockResolvedValueOnce({...dashboard(),period:{start_date:'2026-08-01',end_date:'2026-08-20'},scope:{type:'student',student_id:'0',company_id:companyId}} as never);vm.start='2026-08-01';vm.end='2026-08-20';await vm.applyRange();expect(wrapper.text()).toContain('完成课次3');expect(wrapper.text()).toContain('训练数据返回异常');expect(wrapper.text()).not.toContain('student_id')
    vi.mocked(dashboardApi.get).mockResolvedValueOnce(dashboard({period:{start_date:'2026-08-01',end_date:'2026-08-20'},summary:{completed_record_count:6,average_rating:4,attendance:{present:2,late:0,absent:0,leave:0,total:2,attendance_rate:100}}}));await vm.retryDashboard();expect(wrapper.text()).toContain('完成课次6');expect(wrapper.text()).not.toContain('训练数据返回异常')
  })

  it('rejects wrong kind role scope period and inconsistent summaries without normal metrics',async()=>{
    const variants:unknown[]=[{...dashboard(),kind:'trainer'},{...dashboard(),role:'trainer'},{...dashboard(),scope:{type:'student',student_id:'0',company_id:companyId}},{...dashboard(),scope:{type:'student',student_id:studentId,company_id:'99'}},{...dashboard(),period:{start_date:'2026-05-30',end_date:'2026-08-28'}},{...dashboard(),summary:{completed_record_count:-1,average_rating:4,attendance:{present:1,late:0,absent:0,leave:0,total:1,attendance_rate:100}}},{...dashboard(),summary:{completed_record_count:1,average_rating:4,attendance:{present:1,late:0,absent:0,leave:0,total:2,attendance_rate:50}}},{...dashboard(),summary:{completed_record_count:1,average_rating:4,attendance:{present:1,late:0,absent:0,leave:0,total:1,attendance_rate:99}}}]
    for(const value of variants){vi.mocked(dashboardApi.get).mockReset().mockResolvedValue(value as never);const wrapper=render();await flushPromises();expect(wrapper.find('[data-testid="student-metrics"]').exists()).toBe(false);expect(wrapper.text()).toContain('训练数据返回异常，请重试');wrapper.unmount()}
  })

  it('isolates malformed and duplicate rating points and distinguishes partial invalid and empty',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({rating_trend:[{week_start:'2026-08-03',average_rating:4},{week_start:'2026-08-03',average_rating:5},{week_start:'2026-08-04',average_rating:3},{week_start:'technical-secret',average_rating:99}]}));let wrapper=render();await flushPromises();expect(wrapper.text()).toContain('部分评分趋势数据异常，已隐藏');expect(wrapper.text()).toContain('2026-08-03');expect(wrapper.text()).not.toContain('technical-secret');wrapper.unmount()
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({rating_trend:[{week_start:'bad',average_rating:99}]}));wrapper=render();await flushPromises();expect(wrapper.text()).toContain('评分趋势数据无法确认');expect(wrapper.text()).not.toContain('当前区间无评分趋势');wrapper.unmount()
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({rating_trend:[]}));wrapper=render();await flushPromises();expect(wrapper.text()).toContain('当前区间无评分趋势')
  })

  it('explicitly discards malformed auxiliary dashboard objects without losing valid statistics',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({next_booking:{technical:'secret'} as never,active_plan:{company_id:'foreign',title:'technical-secret'} as never}));const wrapper=render();await flushPromises();expect(wrapper.text()).toContain('完成课次3');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('keeps dashboard success when profile or assessment sections fail and retries them independently',async()=>{
    vi.mocked(studentsApi.getList).mockRejectedValueOnce(responseError(500,'profile-secret'));let wrapper=render();await flushPromises();expect(wrapper.text()).toContain('完成课次3');expect(wrapper.text()).toContain('本人学员档案暂时无法读取');expect(wrapper.text()).not.toContain('个人训练数据加载失败');vi.mocked(studentsApi.getList).mockResolvedValueOnce([profile]);await wrapper.get('[data-testid="retry-profile"]').trigger('click');await flushPromises();expect(wrapper.text()).toContain('2026-08-20');wrapper.unmount()
    vi.mocked(assessmentsApi.getList).mockRejectedValueOnce(responseError(500,'assessment-secret'));wrapper=render();await flushPromises();expect(wrapper.text()).toContain('完成课次3');expect(wrapper.text()).toContain('身体评估暂时无法读取');vi.mocked(assessmentsApi.getList).mockResolvedValueOnce([assessment()]);await wrapper.get('[data-testid="retry-assessments"]').trigger('click');await flushPromises();expect(wrapper.text()).toContain('2026-08-20')
  })

  it('lets assessments succeed independently when the dashboard request fails',async()=>{
    vi.mocked(dashboardApi.get).mockRejectedValue(responseError(500,'dashboard-secret'));const wrapper=render();await flushPromises();expect(wrapper.text()).toContain('个人训练数据暂时无法读取');expect(wrapper.text()).toContain('2026-08-20');expect(wrapper.find('[data-testid="student-metrics"]').exists()).toBe(false)
  })

  it('uses the newest range when profile recovery finishes after the range changed',async()=>{
    const pending=deferred<StudentProfile[]>();vi.mocked(studentsApi.getList).mockImplementationOnce(()=>pending.promise);vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment('53','2026-08-15')]);const wrapper=render();await nextTick();const vm=wrapper.vm as unknown as Vm;vm.start='2026-08-11';vm.end='2026-08-20';const changed=vm.applyRange();pending.resolve([profile]);await changed;await flushPromises();expect(wrapper.text()).toContain('评估区间：2026-08-11 至 2026-08-20');expect(wrapper.text()).toContain('2026-08-15')
  })

  it('single-flights assessments and prevents a late old range from replacing the latest range',async()=>{
    const wrapper=render();await flushPromises();vi.mocked(assessmentsApi.getList).mockReset();const a=deferred<Assessment[]>(),b=deferred<Assessment[]>();vi.mocked(assessmentsApi.getList).mockImplementationOnce(()=>a.promise).mockImplementationOnce(()=>b.promise);const vm=wrapper.vm as unknown as Vm
    vm.start='2026-08-01';vm.end='2026-08-10';const ar=vm.applyRange(),duplicate=vm.applyRange();await nextTick();expect(assessmentsApi.getList).toHaveBeenCalledTimes(1);vm.start='2026-08-11';vm.end='2026-08-20';const br=vm.applyRange();expect(assessmentsApi.getList).toHaveBeenCalledTimes(2);b.resolve([assessment('54','2026-08-15')]);await br;a.resolve([assessment('55','2026-08-05')]);await ar;await duplicate;expect(wrapper.text()).toContain('2026-08-15');expect(wrapper.text()).not.toContain('2026-08-05')
  })

  it('sorts valid assessments, hides duplicates and foreign rows, and keeps a partial warning',async()=>{
    vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment('56','2026-08-10'),assessment('57','2026-08-20'),assessment('57','2026-08-20'),{...assessment('58','2026-08-22'),student_id:'99',notes:'technical-secret'}]);const wrapper=render();await flushPromises();const text=wrapper.text(),panel=wrapper.findAll('section.panel').at(-1)!.text();expect(text).toContain('部分身体评估数据异常，已隐藏');expect(panel.indexOf('2026-08-20')).toBeLessThan(panel.indexOf('2026-08-10'));expect(text).not.toContain('technical-secret')
  })

  it('validates the unique active own profile before requesting assessments',async()=>{
    for(const profiles of [[],[profile,{...profile,id:'32'}],[{...profile,company_id:'99'}],[{...profile,account:{...profile.account,id:'99'}}],[{...profile,status:'disabled' as const}]]){vi.mocked(studentsApi.getList).mockReset().mockResolvedValue(profiles as StudentProfile[]);vi.mocked(assessmentsApi.getList).mockClear();const wrapper=render();await flushPromises();expect(assessmentsApi.getList).not.toHaveBeenCalled();expect(wrapper.text()).toContain('无法确认本人学员档案');wrapper.unmount()}
  })

  it('preserves valid assessments on malformed nonempty refresh, clears only on authoritative empty, and recovers',async()=>{
    const wrapper=render();await flushPromises();expect(wrapper.text()).toContain('2026-08-20');const vm=wrapper.vm as unknown as Vm
    vi.mocked(assessmentsApi.getList).mockResolvedValueOnce([{...assessment('52'),'student_id':'99',notes:'technical-secret'}]);await vm.retryAssessments();expect(wrapper.text()).toContain('2026-08-20');expect(wrapper.text()).toContain('身体评估数据无法确认');expect(wrapper.text()).not.toContain('technical-secret')
    vi.mocked(assessmentsApi.getList).mockResolvedValueOnce([]);await vm.retryAssessments();expect(wrapper.text()).not.toContain('2026-08-20');expect(wrapper.text()).toContain('当前区间无身体评估')
  })

  it('renders explicit null and genuine empty meanings without fake zeros',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard({summary:{completed_record_count:0,average_rating:null,attendance:{present:0,late:0,absent:0,leave:0,total:0,attendance_rate:null}},rating_trend:[]}));vi.mocked(assessmentsApi.getList).mockResolvedValue([]);const wrapper=render();await flushPromises();for(const text of ['完成课次0','暂无评分','暂无正式出勤','当前区间无评分趋势','当前区间无身体评估'])expect(wrapper.text()).toContain(text);expect(wrapper.text()).not.toContain('出勤率0%')
  })

  it.each([[400,'date_order','开始日期不能晚于结束日期'],[400,'future_end_date','结束日期不能晚于今天'],[400,'date_range_too_large','统计区间最多为 366 个自然日'],[401,'login-secret','登录状态已失效，请重新登录'],[403,'permission-secret','当前账号无权查看个人训练数据'],[404,'missing-secret','个人训练数据不存在或当前不可见'],[409,'conflict-secret','个人训练数据暂时无法读取'],[500,'server-secret','个人训练数据暂时无法读取']])('maps %s safely without backend details',async(status,code,expected)=>{vi.mocked(dashboardApi.get).mockRejectedValue(responseError(status,code));const wrapper=render();await flushPromises();expect(wrapper.text()).toContain(expected);for(const hidden of [code,'technical-secret','internal_id','991','HTTP','API','OpenAPI'])expect(wrapper.text()).not.toContain(hidden)})

  it('maps a network failure safely and keeps auxiliary facts independent',async()=>{vi.mocked(dashboardApi.get).mockRejectedValue({isAxiosError:true,request:{}});const wrapper=render();await flushPromises();expect(wrapper.text()).toContain('无法连接服务器，请检查网络后重试');expect(wrapper.text()).toContain('2026-08-20');expect(wrapper.text()).not.toContain('近 90 天暂无个人训练数据')})
})
