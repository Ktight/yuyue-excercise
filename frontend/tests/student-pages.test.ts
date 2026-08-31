import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { createPinia, setActivePinia } from 'pinia'

import { assessmentsApi, membershipChangesApi, studentsApi, type StudentProfile } from '@/api/modules/members'
import { dashboardApi } from '@/api/modules/dashboard'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import { bookingApi, schedulesApi, type CourseBooking, type CourseSchedule } from '@/api/modules/courses'
import { classMediaApi, classRecordsApi, type ClassRecord } from '@/api/modules/training'
import { studentFeedbacksApi, type StudentFeedback } from '@/api/modules/feedback'
import { stageReportsApi, type StageReport } from '@/api/modules/reports'
import * as studentPages from '@/views/student'
import AssessmentHistory from '@/views/student/AssessmentHistory.vue'
import Membership from '@/views/student/Membership.vue'
import { defaultStudentPeriod, shanghaiToday } from '@/views/student/studentPersonalDataFlow'
import { useAuthStore } from '@/stores/auth'

vi.mock('@/api/modules/members', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/members')>()
  return {
    ...actual,
    studentsApi:{ ...actual.studentsApi, getList:vi.fn() },
    assessmentsApi:{ ...actual.assessmentsApi, getList:vi.fn() },
    membershipChangesApi:{ ...actual.membershipChangesApi, getList:vi.fn() },
  }
})
vi.mock('@/api/modules/trainingPlans', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/trainingPlans')>()
  return { ...actual, trainingPlansApi: { ...actual.trainingPlansApi, list:vi.fn(), get:vi.fn() } }
})
vi.mock('@/api/modules/dashboard', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/dashboard')>();return{...actual,dashboardApi:{get:vi.fn()}} })
vi.mock('@/api/modules/courses', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/courses')>();return{...actual,schedulesApi:{...actual.schedulesApi,getList:vi.fn(),getDetail:vi.fn()},bookingApi:{...actual.bookingApi,getMyBookings:vi.fn(),book:vi.fn(),cancel:vi.fn(),checkIn:vi.fn()}} })
vi.mock('@/api/modules/training', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/training')>();return{...actual,classRecordsApi:{...actual.classRecordsApi,list:vi.fn(),get:vi.fn()},classMediaApi:{...actual.classMediaApi,list:vi.fn()}} })
vi.mock('@/api/modules/feedback', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/feedback')>();return{...actual,studentFeedbacksApi:{...actual.studentFeedbacksApi,list:vi.fn(),create:vi.fn(),update:vi.fn()}} })
vi.mock('@/api/modules/reports', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/reports')>();return{...actual,stageReportsApi:{...actual.stageReportsApi,list:vi.fn(),get:vi.fn()}} })

const profile: StudentProfile = {
  id:'31',company_id:'2',account:{id:'9',mobile:'+8613800000000',name:'周同学',avatar:'',status:'active'},
  home_store:{id:'4',name:'滨江店'},primary_trainer:{id:'7',name:'林教练'},gender:'female',birth_date:null,
  emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'改善肩颈',preferred_style:'哈他',status:'active',
  membership:{kind:'count',starts_on:'2026-08-01',expires_on:'2027-07-31',balance:18,validity_status:'active'},
  latest_assessment:null,latest_class_date:null,created_at:'2026-08-01T00:00:00Z',updated_at:'2026-08-01T00:00:00Z',
}
const targetPages = [
] as const

const schedule:CourseSchedule={id:'81',company_id:'2',store_id:'4',store_name:'滨江店',room_id:'5',room_name:'一号教室',course_template_id:'6',course_name:'流瑜伽',category:'group',trainer_id:'7',trainer_name:'林教练',starts_at:'2099-08-28T10:00:00+08:00',ends_at:'2099-08-28T11:00:00+08:00',capacity:8,bookings_count:2,booking_deadline:'2099-08-28T09:00:00+08:00',mode:'single',recurring_batch_key:'',status:'published',completed_at:null,cancelled_at:null,cancellation_reason:'',course_description:'呼吸与流动',course_cover:'',course_difficulty:'beginner',trainer_avatar:'',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'open',can_book:true}
const booking:CourseBooking={id:'91',company_id:'2',status:'booked',booked_at:'2026-08-27T10:00:00+08:00',student:{id:'31',name:'周同学',home_store_id:'4'},schedule,hold_type:'count',hold_value:1,hold_status:'held',cancelled_at:null,cancellation_reason:'',attendance:null}
const record:ClassRecord={id:'111',company_id:'2',attendance_id:'101',attendance_status:'present',schedule_id:'81',student_id:'31',student_name:'周同学',trainer_id:'7',trainer_name:'林教练',store_id:'4',store_name:'滨江店',plan_id:null,plan:null,source_template_id:null,class_date:'2026-08-27',theme:'核心稳定',session_number:3,pose_sequence:{warmup:[],main:[{name:'平板式',duration:3,notes:'保持呼吸',variations:'',assists:''}],cooldown:[]},trainer_notes:'呼吸稳定',homework:'每日练习',completion_rating:4,improvement_tags:['核心'],next_focus:'肩颈',status:'completed',media:[],created_at:'2026-08-27T10:00:00+08:00',updated_at:'2026-08-27T11:00:00+08:00'}
const feedback:StudentFeedback={id:'121',company_id:'2',class_record_id:'111',class_record:{id:'111',class_date:'2026-08-27',theme:'核心稳定',trainer_id:'7',trainer_name:'林教练'},student_id:'31',student:{id:'31',name:'周同学',mobile:'+8613800000000'},feeling:'moderate',improvement_note:'更稳定',comment:'节奏合适',photos:[],created_at:'2026-08-27T12:00:00+08:00',updated_at:'2026-08-27T12:00:00+08:00'}
const report:StageReport={id:'131',company_id:'2',student_id:'31',student:{id:'31',name:'周同学',mobile:'+8613800000000'},generated_by_id:'7',generated_by:{id:'7',name:'林教练'},version:2,start_date:'2026-08-01',end_date:'2026-08-27',snapshot:{schema_version:1,generated_at:'2026-08-27T12:00:00+08:00',period:{start_date:'2026-08-01',end_date:'2026-08-27'},total_sessions:3,attendance:{present:2,late:1,absent:0,leave:0,total:3,attendance_rate:100},rating_trend:[{date:'2026-08-27',rating:4}],assessment_comparison:{before:null,after:null},feedback_distribution:{easy:0,moderate:1,hard:0,total:1},trainer_comment_summary:[],student_feedback_summary:[]},trainer_comment:'核心更稳定',next_stage_advice:'继续练习',status:'published',published_at:'2026-08-27T12:30:00+08:00',created_at:'2026-08-27T12:00:00+08:00',updated_at:'2026-08-27T12:30:00+08:00'}

describe('student page inventory and LIVE-V2 self-service reads', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='student-token';auth.user={id:'9',mobile:'+8613800000000',name:'周同学',avatar:'',role:'student',company_id:'2',primary_store_id:'4',status:'active'}
    vi.mocked(studentsApi.getList).mockResolvedValue([profile])
    vi.mocked(assessmentsApi.getList).mockResolvedValue([])
    vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
    vi.mocked(trainingPlansApi.list).mockResolvedValue([])
    const shanghaiToday=new Date(Date.now()+8*60*60*1000).toISOString().slice(0,10)
    vi.mocked(dashboardApi.get).mockResolvedValue({kind:'student',role:'student',scope:{type:'student',student_id:'31',company_id:'2'},period:{start_date:`${shanghaiToday.slice(0,7)}-01`,end_date:shanghaiToday},summary:{completed_record_count:3,average_rating:4.5,attendance:{present:2,late:1,absent:0,leave:0,total:3,attendance_rate:100}},rating_trend:[],next_booking:null,active_plan:null})
    vi.mocked(schedulesApi.getList).mockResolvedValue([schedule])
    vi.mocked(schedulesApi.getDetail).mockResolvedValue(schedule)
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([booking])
    vi.mocked(bookingApi.book).mockResolvedValue(booking)
    vi.mocked(classRecordsApi.list).mockResolvedValue([record])
    vi.mocked(classRecordsApi.get).mockResolvedValue(record)
    vi.mocked(classMediaApi.list).mockResolvedValue([])
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([])
    vi.mocked(studentFeedbacksApi.create).mockResolvedValue(feedback)
    vi.mocked(stageReportsApi.list).mockResolvedValue([report])
    vi.mocked(stageReportsApi.get).mockResolvedValue(report)
  })

  it('S01 uses the signed-in student dashboard and never submits a scope override',async()=>{
    const wrapper=mount(studentPages.S01StudentHome,{global:{stubs:{RouterLink:true}}});await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledWith()
    expect(wrapper.text()).toContain('完成课时3')
    expect(wrapper.text()).toContain('正式出勤率100%')
    expect(wrapper.text()).not.toContain('暂未开放')
  })

  it('S08 loads only the signed-in student planning scope and remains read-only', async () => {
    const wrapper = mount(studentPages.S08TrainingPlan, { global:{stubs:{RouterLink:true}} })
    await flushPromises()
    expect(trainingPlansApi.list).toHaveBeenCalledWith()
    expect(wrapper.text()).toContain('暂无训练规划')
    expect(wrapper.text()).not.toContain('暂未开放')
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('S02 asks the server for strictly available schedules instead of deriving eligibility',async()=>{
    const wrapper=mount(studentPages.S02CourseList,{global:{stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises()
    expect(schedulesApi.getList).toHaveBeenCalledWith(expect.objectContaining({available:true,ordering:'starts_at'}))
    expect(wrapper.text()).toContain('流瑜伽')
    expect(wrapper.text()).toContain('可预约')
    expect(wrapper.text()).not.toContain('暂未开放')
  })

  it('S03 books only the current schedule and then returns to the personal timeline',async()=>{
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/courses/:id',component:studentPages.S03CourseDetail},{path:'/student/bookings',component:{template:'<div>预约列表</div>'}}]})
    await router.push('/student/courses/81');await router.isReady()
    const wrapper=mount(studentPages.S03CourseDetail,{global:{plugins:[router]}});await flushPromises()
    await wrapper.get('button:not([role])').trigger('click');await flushPromises()
    expect(bookingApi.book).toHaveBeenCalledWith('81')
    expect(router.currentRoute.value.path).toBe('/student/bookings')
  })

  it('S04 reads only the signed-in booking timeline and exposes a personal cancellation action',async()=>{
    const wrapper=mount(studentPages.S04BookingList,{global:{stubs:{RouterLink:true}}});await flushPromises()
    expect(bookingApi.getMyBookings).toHaveBeenCalledWith()
    expect(wrapper.text()).toContain('取消本人预约')
    expect(wrapper.text()).toContain('不会在学员取消本人预约时取消整个场次')
    expect(wrapper.text()).not.toContain('暂未开放')
  })

  it('S05 finds the booking in the own-scope timeline and sends no client attendance choice',async()=>{
    const startsAt=new Date(Date.now()+10*60*1000).toISOString(),endsAt=new Date(Date.now()+70*60*1000).toISOString(),checkedAt=new Date().toISOString()
    const inWindow={...booking,schedule:{...booking.schedule,starts_at:startsAt,ends_at:endsAt}},checked={id:'101',booking_id:'91',schedule_id:'81',student_id:'31',student_name:'周同学',status:'present' as const,checked_in_at:checkedAt,operated_by_id:'9',deduction_type:'count' as const,deduction_value:1,deducted_at:checkedAt},synced={...inWindow,hold_status:'consumed' as const,attendance:{...checked,class_record_id:null,feedback_id:null}}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([inWindow]).mockResolvedValueOnce([inWindow]).mockResolvedValueOnce([synced]);vi.mocked(bookingApi.checkIn).mockResolvedValue(checked)
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/bookings/:id/check-in',component:studentPages.S05CheckIn}]});await router.push('/student/bookings/91/check-in');await router.isReady()
    const wrapper=mount(studentPages.S05CheckIn,{global:{plugins:[router]}});await flushPromises();await wrapper.get('button[type="button"]').trigger('click');await flushPromises()
    expect(bookingApi.checkIn).toHaveBeenCalledWith('91')
    expect(wrapper.text()).toContain('出勤')
    expect(wrapper.find('select').exists()).toBe(false)
    expect(wrapper.find('input').exists()).toBe(false)
  })

  it('S06 requests completed own-scope records and renders no trainer draft controls',async()=>{
    const wrapper=mount(studentPages.S06RecordList,{global:{stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises()
    expect(classRecordsApi.list).toHaveBeenCalledWith({status:'completed',ordering:'-class_date'})
    expect(wrapper.text()).toContain('核心稳定')
    expect(wrapper.text()).not.toContain('暂未开放')
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('S07 loads one completed record and creates one feedback bound to that record',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...booking,hold_status:'consumed',attendance:{id:'101',booking_id:'91',schedule_id:'81',student_id:'31',student_name:'周同学',status:'present',checked_in_at:'2026-08-27T10:02:00+08:00',operated_by_id:'7',deduction_type:'count',deduction_value:1,deducted_at:'2026-08-27T10:02:00+08:00',class_record_id:'111',feedback_id:null}}])
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/records/:id',component:studentPages.S07RecordDetail}]});await router.push('/student/records/111');await router.isReady()
    const wrapper=mount(studentPages.S07RecordDetail,{global:{plugins:[router],stubs:{PrivateImageUploader:{template:'<div data-testid="feedback-uploader"></div>',methods:{markBound(){}}}}}});await flushPromises()
    expect(classRecordsApi.get).toHaveBeenCalledWith('111')
    expect(studentFeedbacksApi.list).toHaveBeenCalledWith({class_record_id:111})
    expect(wrapper.text()).toContain('平板式')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(studentFeedbacksApi.create).toHaveBeenCalledWith(expect.objectContaining({class_record_id:111,feeling:'moderate',photos:[]}))
    expect(wrapper.text()).toContain('可继续修改')
  })

  it('S10 requests only published own-scope reports and preserves versions',async()=>{
    const wrapper=mount(studentPages.S10ReportList,{global:{stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises()
    expect(stageReportsApi.list).toHaveBeenCalledWith({status:'published'})
    expect(wrapper.text()).toContain('版本 2')
    expect(wrapper.text()).not.toContain('暂未开放')
  })

  it('S11 renders the immutable published snapshot instead of recomputing current data',async()=>{
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/reports/:id',component:studentPages.S11ReportDetail}]});await router.push('/student/reports/131');await router.isReady()
    const wrapper=mount(studentPages.S11ReportDetail,{global:{plugins:[router]}});await flushPromises()
    expect(stageReportsApi.get).toHaveBeenCalledWith('131')
    expect(wrapper.text()).toContain('核心更稳定')
    expect(wrapper.text()).toContain('后续签到、反馈或身体评估变更不会影响')
  })

  it('S12 reads the student dashboard and body assessments for one explicit date range',async()=>{
    const period=defaultStudentPeriod(shanghaiToday())
    vi.mocked(dashboardApi.get).mockResolvedValueOnce({kind:'student',role:'student',scope:{type:'student',student_id:'31',company_id:'2'},period,summary:{completed_record_count:3,average_rating:4.5,attendance:{present:2,late:1,absent:0,leave:0,total:3,attendance_rate:100}},rating_trend:[],next_booking:null,active_plan:null})
    const wrapper=mount(studentPages.S12TrainingInsights,{global:{stubs:{RouterLink:true}}});await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledWith(expect.objectContaining({start_date:expect.any(String),end_date:expect.any(String)}))
    expect(studentsApi.getList).toHaveBeenCalledWith()
    expect(assessmentsApi.getList).toHaveBeenCalledWith('31')
    expect(wrapper.text()).toContain('完成课次3')
    expect(wrapper.text()).not.toContain('连续出勤')
  })

  it('exports all S01-S13 components with stable names', () => {
    expect(Object.keys(studentPages).sort()).toEqual([
      'S01StudentHome','S02CourseList','S03CourseDetail','S04BookingList','S05CheckIn','S06RecordList',
      'S07RecordDetail','S08TrainingPlan','S09AssessmentHistory','S10ReportList','S11ReportDetail','S12TrainingInsights','S13Membership',
    ])
  })

  it.each(targetPages)('$name renders a dedicated truthful target layout', ({ name, id, marker }) => {
    const wrapper = mount(studentPages[name], { global:{ stubs:{ RouterLink:{template:'<a><slot /></a>'} } } })
    wrapper.get(`[data-page-id="${id}"]`)
    expect(wrapper.text()).not.toContain(id)
    expect(wrapper.text()).not.toContain('LIVE-V2')
    expect(wrapper.text()).toContain('暂未开放')
    expect(wrapper.text()).toContain('功能开发中')
    expect(wrapper.text()).not.toMatch(/真实空态|接口|端点|后端|前端|API|V2|HTTP|状态码|student_feedback|\b(?:draft|published|completed)\b/)
    expect(wrapper.text()).toContain(marker)
    expect(wrapper.find('.student-target-page').exists()).toBe(false)
    expect(wrapper.find('.panel').exists()).toBe(true)
    expect(wrapper.find('form').exists()).toBe(false)
    const preview = wrapper.find('.target-form-preview')
    if (preview.exists()) expect(preview.get('fieldset').attributes('disabled')).toBeDefined()
  })

  it('S09 resolves the signed-in student then reads assessments in read-only mode', async () => {
    const wrapper = mount(AssessmentHistory)
    await flushPromises()
    expect(studentsApi.getList).toHaveBeenCalledWith()
    expect(assessmentsApi.getList).toHaveBeenCalledWith('31')
    expect(wrapper.text()).toContain('学员端始终只读')
    expect(wrapper.text()).toContain('身体评估')
    expect(wrapper.text()).not.toContain('S09')
    expect(wrapper.text()).not.toContain('LIVE-V2')
    expect(wrapper.find('form').exists()).toBe(false)
  })

  it('S13 renders real membership values and immutable audit language without deriving holds', async () => {
    const wrapper = mount(Membership)
    await flushPromises()
    expect(membershipChangesApi.getList).toHaveBeenCalledWith('31')
    expect(wrapper.text()).toContain('18 次')
    expect(wrapper.text()).toContain('不包含预约预占信息')
    expect(wrapper.text()).toContain('会员权益')
    expect(wrapper.text()).not.toContain('S13')
    expect(wrapper.text()).not.toContain('LIVE-V2')
    expect(wrapper.find('[data-testid="refresh-membership-profile"]').exists()).toBe(true)
    expect(wrapper.find('form').exists()).toBe(false)
  })
})
