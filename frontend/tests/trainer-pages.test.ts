import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant from 'vant'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { emptyWeeklyBusinessHours, storesApi } from '@/api/modules/companies'
import { dashboardApi } from '@/api/modules/dashboard'
import { studentFeedbacksApi } from '@/api/modules/feedback'
import { studentsApi } from '@/api/modules/members'
import { stageReportsApi } from '@/api/modules/reports'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import { useAuthStore } from '@/stores/auth'
import FactChart from '@/components/common/FactChart.vue'
import * as trainerPages from '@/views/trainer'
import StudentsView from '@/views/trainer/Students.vue'

vi.mock('@/api/modules/companies', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/companies')>()
  return { ...actual, storesApi: { ...actual.storesApi, getList: vi.fn() } }
})
vi.mock('@/api/modules/members', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/members')>()
  return { ...actual, studentsApi: { ...actual.studentsApi, getList: vi.fn(), getDetail:vi.fn(), create: vi.fn() } }
})
vi.mock('@/api/modules/trainingPlans', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/trainingPlans')>()
  return { ...actual, trainingPlansApi: { ...actual.trainingPlansApi, list:vi.fn(), get:vi.fn(), create:vi.fn(), update:vi.fn(), pause:vi.fn(), resume:vi.fn(), complete:vi.fn(), remove:vi.fn() } }
})
vi.mock('@/api/modules/dashboard', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/dashboard')>();return{...actual,dashboardApi:{get:vi.fn()}} })
vi.mock('@/api/modules/feedback', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/feedback')>();return{...actual,studentFeedbacksApi:{list:vi.fn(),get:vi.fn(),create:vi.fn(),update:vi.fn()}} })
vi.mock('@/api/modules/reports', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/reports')>();return{...actual,stageReportsApi:{list:vi.fn(),get:vi.fn(),preview:vi.fn(),create:vi.fn(),update:vi.fn(),refresh:vi.fn(),publish:vi.fn()}} })

const report={id:'8',company_id:'1',student_id:'3',student:{id:'3',name:'林同学',mobile:'13800000002'},generated_by_id:'7',generated_by:{id:'7',name:'林教练'},version:1,start_date:'2026-08-01',end_date:'2026-08-27',snapshot:{schema_version:1,generated_at:'2026-08-27T08:00:00Z',period:{start_date:'2026-08-01',end_date:'2026-08-27'},total_sessions:2,attendance:{present:2,late:0,absent:0,leave:0,total:2,attendance_rate:100},rating_trend:[],assessment_comparison:{before:null,after:null},feedback_distribution:{easy:1,moderate:0,hard:0,total:1},trainer_comment_summary:[],student_feedback_summary:[]},trainer_comment:'保持练习',next_stage_advice:'稳定呼吸',status:'draft' as const,published_at:null,created_at:'2026-08-27T08:00:00Z',updated_at:'2026-08-27T08:00:00Z'}

describe('trainer page inventory and live student scope', () => {
  let pinia: ReturnType<typeof createPinia>
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(studentsApi.getList).mockResolvedValue([])
    vi.mocked(studentsApi.getDetail).mockResolvedValue({id:'3',company_id:'1',account:{id:'31',mobile:'13800000003',name:'学员',avatar:'',status:'active'},home_store:{id:'11',name:'主门店'},primary_trainer:{id:'7',name:'林教练'},gender:'unspecified',birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'',preferred_style:'',status:'active',membership:{kind:'count',starts_on:'2026-08-01',expires_on:'2027-08-01',balance:8,validity_status:'active'},latest_assessment:null,latest_class_date:null,created_at:'',updated_at:''})
    vi.mocked(trainingPlansApi.list).mockResolvedValue([])
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([])
    vi.mocked(stageReportsApi.list).mockResolvedValue([])
    vi.mocked(stageReportsApi.get).mockResolvedValue(report)
    vi.mocked(stageReportsApi.preview).mockResolvedValue(report.snapshot)
    vi.mocked(stageReportsApi.create).mockResolvedValue(report)
    const shanghaiToday=new Date(Date.now()+8*60*60*1000).toISOString().slice(0,10)
    vi.mocked(dashboardApi.get).mockResolvedValue({kind:'trainer',role:'trainer',scope:{type:'trainer',trainer_id:'7',company_id:'1'},period:{start_date:`${shanghaiToday.slice(0,7)}-01`,end_date:shanghaiToday},summary:{course_count:2,service_student_count:1,average_rating:4.5,responsible_student_count:1},rating_trend:[],student_attendance:[],today_courses:[],recent_records:[]})
    vi.mocked(storesApi.getList).mockResolvedValue([
      { id:'11', company_id:'1', name:'主门店', address:'', contact_mobile:'', business_hours:'', weekly_business_hours:emptyWeeklyBusinessHours(), status:'active', rooms:[], created_at:'', updated_at:'' },
      { id:'12', company_id:'1', name:'其他门店', address:'', contact_mobile:'', business_hours:'', weekly_business_hours:emptyWeeklyBusinessHours(), status:'active', rooms:[], created_at:'', updated_at:'' },
    ])
    pinia = createPinia(); setActivePinia(pinia)
    useAuthStore(pinia).user = { id:'7',mobile:'13800000000',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active' }
  })

  it('T01 and T20 render the server-scoped trainer dashboard without client scope overrides', async()=>{
    const home=mount(trainerPages.T01TrainerHome,{global:{stubs:{RouterLink:true}}});await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledWith()
    expect(home.text()).toContain('区间授课2')
    const insights=mount(trainerPages.T20TrainerInsights,{global:{stubs:{RouterLink:true}}});await flushPromises()
    expect(insights.text()).toContain('区间授课2')
    expect(insights.text()).not.toContain('已完成授课')
    expect(insights.text()).toContain('服务学员1')
    expect(insights.text()).toContain('不作为绩效排名')
    expect(insights.text()).not.toContain('排行榜')
  })

  it('T01 excludes null attendance rates instead of plotting them as zero',async()=>{
    vi.mocked(dashboardApi.get).mockResolvedValue({kind:'trainer',role:'trainer',scope:{type:'trainer',trainer_id:'7',company_id:'1'},period:{start_date:'2026-08-01',end_date:'2026-08-27'},summary:{course_count:2,service_student_count:2,average_rating:4.5,responsible_student_count:2},rating_trend:[],student_attendance:[{student_id:'31',name:'无口径学员',attendance_total:0,attendance_rate:null},{student_id:'32',name:'有口径学员',attendance_total:4,attendance_rate:75}],today_courses:[],recent_records:[]})
    const home=mount(trainerPages.T01TrainerHome,{global:{plugins:[pinia],stubs:{RouterLink:true}}});await flushPromises()
    const attendanceChart=home.findAllComponents(FactChart)[1]
    expect(attendanceChart.props('labels')).toEqual(['有口径学员'])
    expect(attendanceChart.props('values')).toEqual([75])
    expect(home.text()).not.toContain('按 0 绘图')
  })

  it('T01 blocks direct non-trainer mounts and localizes unknown schedule states', async()=>{
    useAuthStore(pinia).user = { id:'7',mobile:'13800000000',name:'管理员',avatar:'',role:'company_admin',company_id:'1',primary_store_id:'11',status:'active' }
    const blocked=mount(trainerPages.T01TrainerHome,{global:{plugins:[pinia],stubs:{RouterLink:true}}});await flushPromises()
    expect(dashboardApi.get).not.toHaveBeenCalled()
    expect(blocked.text()).toContain('仅训练师可查看')

    vi.clearAllMocks()
    useAuthStore(pinia).user = { id:'7',mobile:'13800000000',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active' }
    vi.mocked(dashboardApi.get).mockResolvedValue({kind:'trainer',role:'trainer',scope:{},period:{start_date:'2026-08-01',end_date:'2026-08-27'},summary:{course_count:1,service_student_count:1,average_rating:null,responsible_student_count:1},rating_trend:[],student_attendance:[],today_courses:[{schedule_id:'8',name:'流瑜伽',store_id:'11',store_name:'中心店',starts_at:'2026-08-27T10:00:00+08:00',ends_at:'2026-08-27T11:00:00+08:00',status:'server_secret'}],recent_records:[]})
    const home=mount(trainerPages.T01TrainerHome,{global:{plugins:[pinia],stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises()
    expect(home.text()).toContain('状态待确认')
    expect(home.text()).not.toContain('server_secret')
  })

  it('T09 and T10 are live planning pages backed by the frozen training-plan contract', async () => {
    const router=createRouter({history:createMemoryHistory(),routes:[
      {path:'/trainer/students/:id/training-plans',component:trainerPages.T09TrainingPlanDetail},
      {path:'/trainer/students/:id/training-plans/:planId?/edit',component:trainerPages.T10TrainingPlanForm},
    ]})
    await router.push('/trainer/students/3/training-plans');await router.isReady()
    const host=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant]}});await flushPromises()
    const detail=host.findComponent(trainerPages.T09TrainingPlanDetail)
    expect(trainingPlansApi.list).toHaveBeenCalled()
    expect(detail.text()).toContain('该学员暂无训练规划')
    expect(detail.text()).not.toContain('暂未开放')
    await router.push('/trainer/students/3/training-plans/edit');await flushPromises()
    const form=host.findComponent(trainerPages.T10TrainingPlanForm)
    expect(form.find('form').exists()).toBe(true)
    expect(form.text()).toContain('保存规划')
    expect(form.text()).not.toContain('功能开发中')
  })

  it('exports all T01-T20 components with stable names', () => {
    expect(Object.keys(trainerPages).sort()).toEqual([
      'T01TrainerHome','T02TrainerSchedule','T03TrainerScheduleDetail','T04TrainerAttendance','T05Students',
      'T06StudentDetail','T07AssessmentHistory','T08AssessmentForm','T09TrainingPlanDetail','T10TrainingPlanForm',
      'T11RecordList','T12RecordForm','T13RecordDetail','T14ClassTemplateList','T15ClassTemplateForm',
      'T16FeedbackInbox','T17ReportList','T18ReportForm','T19ReportDetail','T20TrainerInsights',
    ])
  })

  it('T16-T19 use the frozen feedback and report contracts without fake writes', async () => {
    const router=createRouter({history:createMemoryHistory(),routes:[
      {path:'/trainer/feedback',component:trainerPages.T16FeedbackInbox},
      {path:'/trainer/reports',component:trainerPages.T17ReportList},
      {path:'/trainer/reports/new',component:trainerPages.T18ReportForm},
      {path:'/trainer/reports/:id',component:trainerPages.T19ReportDetail},
    ]})
    for(const [path,component,id] of [
      ['/trainer/feedback',trainerPages.T16FeedbackInbox,'T16'],
      ['/trainer/reports',trainerPages.T17ReportList,'T17'],
      ['/trainer/reports/new',trainerPages.T18ReportForm,'T18'],
      ['/trainer/reports/8',trainerPages.T19ReportDetail,'T19'],
    ] as const){
      await router.push(path);await router.isReady()
      const wrapper=mount(component,{global:{plugins:[pinia,router,Vant]}});await flushPromises()
      wrapper.get(`[data-page-id="${id}"]`)
      expect(wrapper.text()).not.toContain('暂未开放')
      expect(wrapper.text()).not.toContain('功能开发中')
      wrapper.unmount()
    }
    expect(studentFeedbacksApi.list).toHaveBeenCalledWith()
    expect(stageReportsApi.list).toHaveBeenCalledWith()
    expect(stageReportsApi.get).toHaveBeenCalledWith('8')
  })

  it('T05 restricts trainer creation to the configured primary store', async () => {
    const wrapper = mount(StudentsView, {
      global: { plugins:[pinia,Vant], stubs:{ RouterLink:true, 'van-dialog':{ props:['show'],template:'<div v-if="show"><slot /></div>' } } },
    })
    await flushPromises()
    await wrapper.get('[aria-label="新建学员"]').trigger('click')
    const createStore = wrapper.get('.student-dialog-form select')
    expect(createStore?.attributes('disabled')).toBeDefined()
    expect(createStore?.findAll('option').map(option => option.text())).not.toContain('其他门店')
    expect(wrapper.text()).toContain('系统自动将你设为主要训练师')
    expect(studentsApi.getList).toHaveBeenCalledWith({})
  })
})
