import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant, { showConfirmDialog, showToast } from 'vant'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { attendanceApi, type Attendance } from '@/api/modules/attendance'
import { usersApi, type UserRole } from '@/api/modules/auth'
import { roomsApi, storesApi } from '@/api/modules/companies'
import { bookingApi, courseTemplatesApi, schedulesApi, type CourseBooking, type CourseSchedule } from '@/api/modules/courses'
import { studentsApi } from '@/api/modules/members'
import { classRecordsApi } from '@/api/modules/training'
import { useAuthStore } from '@/stores/auth'
import BookingView from '@/views/trainer/Booking.vue'
import CheckInView from '@/views/trainer/CheckIn.vue'
import ScheduleView from '@/views/trainer/Schedule.vue'
import ScheduleFormView from '@/views/trainer/ScheduleForm.vue'

const routerPush = vi.fn()
const routeState = { path:'/trainer/schedule/8', params: { id: '8' } as Record<string, string>, query: {} as Record<string, string> }

vi.mock('vue-router', async (importOriginal) => {
  const actual = await importOriginal<typeof import('vue-router')>()
  return { ...actual, useRoute: () => routeState, useRouter: () => ({ push: routerPush, back: vi.fn() }) }
})
vi.mock('vant', async (importOriginal) => {
  const actual = await importOriginal<typeof import('vant')>()
  return { ...actual, showToast: vi.fn(), showConfirmDialog: vi.fn().mockResolvedValue(true) }
})
vi.mock('@/api/modules/courses', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/courses')>()
  return {
    ...actual,
    schedulesApi: { ...actual.schedulesApi, getList: vi.fn(), getDetail: vi.fn(), publish:vi.fn(), cancel:vi.fn(), complete:vi.fn(), create:vi.fn() },
    bookingApi: { ...actual.bookingApi, getScheduleBookings: vi.fn(), book: vi.fn(), cancel: vi.fn() },
    courseTemplatesApi: { ...actual.courseTemplatesApi, getList:vi.fn() },
  }
})
vi.mock('@/api/modules/attendance', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/attendance')>()
  return { ...actual, attendanceApi: { ...actual.attendanceApi, getScheduleAttendances: vi.fn(), batchCheckIn: vi.fn(), correct: vi.fn() } }
})
vi.mock('@/api/modules/training', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/training')>()
  return { ...actual, classRecordsApi:{...actual.classRecordsApi,list:vi.fn()} }
})
vi.mock('@/api/modules/members', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/members')>()
  return { ...actual, studentsApi: { ...actual.studentsApi, getList: vi.fn() } }
})
vi.mock('@/api/modules/companies', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/companies')>()
  return { ...actual, storesApi:{...actual.storesApi,getList:vi.fn()}, roomsApi:{...actual.roomsApi,getList:vi.fn()} }
})
vi.mock('@/api/modules/auth', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/auth')>()
  return { ...actual, usersApi:{...actual.usersApi,getList:vi.fn()} }
})

const schedule: CourseSchedule = {
  id:'8', company_id:'1', store_id:'11', store_name:'中心店', room_id:'21', room_name:'一号教室',
  course_template_id:'31', course_name:'流瑜伽', category:'group', trainer_id:'7', trainer_name:'林教练',
  starts_at:'2026-08-27T10:00:00+08:00', ends_at:'2026-08-27T11:00:00+08:00', capacity:8,
  bookings_count:2, booking_deadline:null, mode:'single', recurring_batch_key:'', status:'published',
  completed_at:null, cancelled_at:null, cancellation_reason:'',
  course_description:'',course_cover:'',course_difficulty:'beginner',trainer_avatar:'',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'open',can_book:true,
}
const bookings: CourseBooking[] = [
  { id:'41',company_id:'1',status:'booked',booked_at:'2026-08-26T09:00:00+08:00',student:{id:'51',name:'阿青',home_store_id:'11'},schedule,hold_type:'count',hold_value:1,hold_status:'held',cancelled_at:null,cancellation_reason:'',attendance:null },
  { id:'42',company_id:'1',status:'booked',booked_at:'2026-08-26T09:01:00+08:00',student:{id:'52',name:'小瑜',home_store_id:'11'},schedule,hold_type:'stored_value',hold_value:8000,hold_status:'held',cancelled_at:null,cancellation_reason:'',attendance:null },
  { id:'43',company_id:'1',status:'booked',booked_at:'2026-08-26T09:02:00+08:00',student:{id:'53',name:'小岚',home_store_id:'11'},schedule,hold_type:null,hold_value:0,hold_status:'none',cancelled_at:null,cancellation_reason:'',attendance:null },
  { id:'44',company_id:'1',status:'booked',booked_at:'2026-08-26T09:03:00+08:00',student:{id:'54',name:'阿禾',home_store_id:'11'},schedule,hold_type:'count',hold_value:1,hold_status:'held',cancelled_at:null,cancellation_reason:'',attendance:null },
  { id:'45',company_id:'1',status:'cancelled',booked_at:'2026-08-26T09:04:00+08:00',student:{id:'55',name:'小满',home_store_id:'11'},schedule,hold_type:'stored_value',hold_value:6000,hold_status:'released',cancelled_at:'2026-08-26T12:00:00+08:00',cancellation_reason:'临时出差',attendance:null },
]
const existingAttendance: Attendance = {
  id:'61',booking_id:'41',schedule_id:'8',student_id:'51',student_name:'阿青',status:'present',
  checked_in_at:'2026-08-27T10:01:00+08:00',operated_by_id:'7',deduction_type:'count',deduction_value:1,deducted_at:'2026-08-27T10:01:00+08:00',
}

function setRole(role: UserRole) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore(pinia).user = { id:'7',mobile:'13800000000',name:'林教练',avatar:'',role,company_id:'1',primary_store_id:'11',status:'active' }
  return pinia
}

describe('Phase 6-7 trainer schedule, booking and attendance pages', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    routeState.path = '/trainer/schedule/8'; routeState.params = { id:'8' }; routeState.query = {}
    vi.mocked(schedulesApi.getList).mockResolvedValue([schedule])
    vi.mocked(schedulesApi.getDetail).mockResolvedValue(schedule)
    vi.mocked(schedulesApi.publish).mockResolvedValue({ ...schedule, status:'published' })
    vi.mocked(schedulesApi.cancel).mockResolvedValue({ ...schedule, status:'cancelled', cancellation_reason:'停课' })
    vi.mocked(schedulesApi.complete).mockResolvedValue({ ...schedule, status:'completed' })
    vi.mocked(schedulesApi.create).mockResolvedValue(schedule)
    vi.mocked(bookingApi.getScheduleBookings).mockResolvedValue(bookings)
    vi.mocked(bookingApi.book).mockResolvedValue(bookings[0])
    vi.mocked(bookingApi.cancel).mockResolvedValue(bookings[0])
    vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValue([])
    vi.mocked(attendanceApi.batchCheckIn).mockResolvedValue([])
    vi.mocked(attendanceApi.correct).mockResolvedValue(existingAttendance)
    vi.mocked(classRecordsApi.list).mockResolvedValue([])
    vi.mocked(studentsApi.getList).mockResolvedValue([])
    vi.mocked(courseTemplatesApi.getList).mockResolvedValue([])
    vi.mocked(storesApi.getList).mockResolvedValue([])
    vi.mocked(roomsApi.getList).mockResolvedValue([])
    vi.mocked(usersApi.getList).mockResolvedValue([])
    vi.mocked(showConfirmDialog).mockResolvedValue(undefined)
  })

  it('T02 relies on JWT scope, filters unexpected foreign facts, and blocks non-trainer trainer-page mounts', async () => {
    vi.mocked(schedulesApi.getList).mockResolvedValue([schedule,{...schedule,id:'9',trainer_id:'99',trainer_name:'其他教练'}])
    const pinia = setRole('trainer')
    const wrapper = mount(ScheduleView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    expect(schedulesApi.getList).toHaveBeenCalledWith(expect.objectContaining({
      ordering:'starts_at', starts_from:expect.stringMatching(/T00:00:00\+08:00$/),
      starts_before:expect.stringMatching(/T00:00:00\+08:00$/),
    }))
    expect(wrapper.text()).toContain('我的课表')
    expect(wrapper.text()).toContain('仅显示本人授课场次')
    expect(wrapper.text()).not.toContain('其他教练')
    expect(wrapper.text()).not.toContain('新建排课')

    vi.clearAllMocks()
    mount(ScheduleView,{global:{plugins:[setRole('student'),Vant]}})
    await flushPromises()
    expect(schedulesApi.getList).not.toHaveBeenCalled()
  })

  it('uses the registered admin schedule creation path', async () => {
    const pinia = setRole('company_admin')
    const wrapper = mount(ScheduleView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    const buttons = wrapper.findAll('button')
    expect(wrapper.text()).toContain('新建单次')
    expect(wrapper.text()).toContain('新建周期')
    await buttons.find((button) => button.text().includes('新建单次'))!.trigger('click')
    expect(routerPush).toHaveBeenCalledWith('/admin/schedules/edit')
    await buttons.find((button) => button.text().includes('新建周期'))!.trigger('click')
    expect(routerPush).toHaveBeenCalledWith('/admin/schedules/recurring/new')
  })

  it('distinguishes all four schedule lifecycle badges and only derives full from published', async () => {
    vi.mocked(schedulesApi.getList).mockResolvedValue([
      { ...schedule, id:'1', status:'draft', bookings_count:8 },
      { ...schedule, id:'2', status:'published', bookings_count:8 },
      { ...schedule, id:'3', status:'published', bookings_count:1 },
      { ...schedule, id:'4', status:'cancelled', bookings_count:0 },
      { ...schedule, id:'5', status:'completed', bookings_count:8 },
    ])
    const pinia = setRole('trainer')
    const wrapper = mount(ScheduleView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    const tags = wrapper.findAll('.van-tag').map((tag) => tag.text())
    expect(tags).toEqual(['草稿','已满','可预约','已取消','已完成'])
  })

  it('locks ScheduleForm mode to the registered creation route', async () => {
    const pinia = setRole('company_admin')
    routeState.path = '/admin/schedules/recurring/new'
    const recurring = mount(ScheduleFormView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    expect(vi.mocked(storesApi.getList).mock.calls[0]).toEqual([])
    expect(vi.mocked(roomsApi.getList).mock.calls[0]).toEqual([])
    expect(usersApi.getList).toHaveBeenCalledWith({ role:'trainer' })
    expect(recurring.text()).toContain('创建方式：周期排课')
    expect(recurring.find('input[type="radio"]').exists()).toBe(false)
    recurring.unmount()
    routeState.path = '/admin/schedules/edit'
    const single = mount(ScheduleFormView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    expect(single.text()).toContain('创建方式：单次排课')
    expect(single.find('input[type="radio"]').exists()).toBe(false)
  })

  it('T03 keeps trainer booking scoped and never exposes cancellation', async () => {
    const pinia = setRole('trainer')
    const wrapper = mount(BookingView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    expect(schedulesApi.getDetail).toHaveBeenCalledWith('8')
    expect(vi.mocked(studentsApi.getList).mock.calls[0]).toEqual([])
    expect(wrapper.text()).toContain('授课场次详情')
    expect(wrapper.text()).toContain('只可为当前负责学员代预约，不能代取消')
    expect(wrapper.text()).toContain('状态：已发布 · 创建方式：单次创建')
    expect(wrapper.text()).toContain('已保存课程模板快照')
    expect(wrapper.text()).not.toContain('模板快照 31')
    expect(wrapper.text()).toContain('训练师：林教练')
    expect(wrapper.find('.schedule-actions').exists()).toBe(false)
    expect(wrapper.text()).toContain('¥80.00 · 已预占，尚未扣减')
    expect(wrapper.text()).toContain('预占已释放')
    expect(wrapper.text()).toContain('临时出差')
    expect(wrapper.findAll('li')).toHaveLength(5)
    expect(wrapper.findAll('button').some((button) => button.text() === '取消预约')).toBe(false)
  })

  it('T03 derives fulfillment states from independent attendance and record facts',async()=>{
    vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValue([
      existingAttendance,
      {...existingAttendance,id:'62',booking_id:'42',student_id:'52',student_name:'小瑜',status:'late'},
      {...existingAttendance,id:'63',booking_id:'43',student_id:'53',student_name:'小岚',status:'present'},
    ])
    vi.mocked(classRecordsApi.list).mockResolvedValue([{id:'71',attendance_id:'62',status:'draft'},{id:'72',attendance_id:'63',status:'completed'}] as never)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises()
    expect(wrapper.text()).toContain('未点名 1 人');expect(wrapper.text()).toContain('待填写档案 1 人');expect(wrapper.text()).toContain('档案草稿 1 人');expect(wrapper.text()).toContain('档案已完成 1 人')
    expect(attendanceApi.getScheduleAttendances).toHaveBeenCalledWith('8');expect(classRecordsApi.list).toHaveBeenCalledWith({schedule_id:8})
  })

  it('T03 never attributes the previous schedule fulfillment facts to a newly selected schedule',async()=>{
    const scheduleB={...schedule,id:'9',course_name:'阴瑜伽',bookings_count:1}
    routeState.params={};routeState.path='/trainer/schedule'
    vi.mocked(schedulesApi.getList).mockResolvedValue([schedule,scheduleB])
    let rejectRosterB!:(reason?:unknown)=>void,resolveAttendanceB!:(value:Attendance[])=>void,resolveRecordsB!:(value:never[])=>void
    vi.mocked(bookingApi.getScheduleBookings).mockImplementation((id)=>id==='8'?Promise.resolve(bookings):new Promise((_resolve,reject)=>{rejectRosterB=reject}))
    vi.mocked(attendanceApi.getScheduleAttendances).mockImplementation((id)=>id==='8'?Promise.resolve([existingAttendance]):new Promise(resolve=>{resolveAttendanceB=resolve}))
    vi.mocked(classRecordsApi.list).mockImplementation((params)=>params?.schedule_id===8?Promise.resolve([{id:'71',attendance_id:'61',status:'completed'}] as never):new Promise(resolve=>{resolveRecordsB=resolve as (value:never[])=>void}))
    const wrapper=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises()
    expect(wrapper.text()).toContain('阿青');expect(wrapper.text()).toContain('档案已完成 1 人')
    await wrapper.findAll('.course-list button')[1].trigger('click')
    expect(wrapper.text()).toContain('阴瑜伽 · 预约名单');expect(wrapper.text()).not.toContain('阿青');expect(wrapper.text()).not.toContain('档案已完成 1 人')
    rejectRosterB(new Error('b-roster-secret'));resolveAttendanceB([]);resolveRecordsB([]);await flushPromises()
    expect(wrapper.text()).toContain('预约名单暂时无法读取');expect(wrapper.text()).not.toContain('阿青');expect(wrapper.text()).not.toContain('档案已完成 1 人');expect(wrapper.text()).not.toContain('b-roster-secret')
  })

  it('T03 preserves only the current schedule facts during a same-schedule background refresh',async()=>{
    const wrapper=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises()
    let resolveRoster!:(value:CourseBooking[])=>void,resolveAttendance!:(value:Attendance[])=>void,resolveRecords!:(value:never[])=>void
    vi.mocked(bookingApi.getScheduleBookings).mockImplementationOnce(()=>new Promise(resolve=>{resolveRoster=resolve}))
    vi.mocked(attendanceApi.getScheduleAttendances).mockImplementationOnce(()=>new Promise(resolve=>{resolveAttendance=resolve}))
    vi.mocked(classRecordsApi.list).mockImplementationOnce(()=>new Promise(resolve=>{resolveRecords=resolve as (value:never[])=>void}))
    const refresh=(wrapper.vm as unknown as {loadFulfillmentFacts:()=>Promise<boolean>}).loadFulfillmentFacts()
    expect(wrapper.text()).toContain('阿青');expect(wrapper.text()).toContain('未点名 4 人')
    resolveRoster(bookings);resolveAttendance([]);resolveRecords([]);await refresh;await flushPromises()
    expect(wrapper.text()).toContain('阿青');expect(wrapper.text()).toContain('未点名 4 人')
  })

  it('T03 isolates fulfillment facts when loadCore resolves a different requested schedule',async()=>{
    const wrapper=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises()
    const scheduleB={...schedule,id:'9',course_name:'核心切换场次',bookings_count:0}
    routeState.params={id:'9'}
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce(scheduleB)
    vi.mocked(bookingApi.getScheduleBookings).mockRejectedValueOnce(new Error('b-roster-secret'))
    vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValueOnce([])
    vi.mocked(classRecordsApi.list).mockResolvedValueOnce([])
    await (wrapper.vm as unknown as {loadCore:()=>Promise<boolean>}).loadCore();await flushPromises()
    expect(wrapper.text()).toContain('核心切换场次 · 预约名单');expect(wrapper.text()).not.toContain('阿青');expect(wrapper.text()).not.toContain('未点名 4 人')
    expect(wrapper.text()).toContain('预约名单暂时无法读取');expect(wrapper.text()).not.toContain('b-roster-secret')
  })

  it('T03 only offers active account students assigned to the current trainer and clears hidden choices', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    vi.mocked(studentsApi.getList).mockResolvedValue([
      { id:'51',status:'active',account:{id:'151',name:'当前负责',mobile:'13800000051',avatar:'',status:'active'},primary_trainer:{id:'7',name:'林教练'},membership:{validity_status:'active'} },
      { id:'52',status:'active',account:{id:'152',name:'账号停用',mobile:'13800000052',avatar:'',status:'disabled'},primary_trainer:{id:'7',name:'林教练'},membership:{validity_status:'active'} },
      { id:'53',status:'active',account:{id:'153',name:'其他训练师',mobile:'13800000053',avatar:'',status:'active'},primary_trainer:{id:'9',name:'其他教练'},membership:{validity_status:'active'} },
    ] as never)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}})
    await flushPromises()
    const select=wrapper.get('.proxy-form select')
    expect(select.findAll('option').map(option=>option.text())).toEqual(['选择学员','当前负责 · 有效'])
    await select.setValue('51')
    await wrapper.get('.proxy-form input').setValue('不存在')
    await flushPromises()
    expect((select.element as HTMLSelectElement).value).toBe('')
  })

  it('shows cancellation only to management roles', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const pinia = setRole('company_admin')
    const wrapper = mount(BookingView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    expect(wrapper.text()).toContain('预约管理')
    expect(wrapper.text()).toContain('取消预约')
    expect(wrapper.text()).toContain('取消整个场次')
    expect(wrapper.text()).not.toContain('完成场次')
    expect(wrapper.text()).not.toContain('发布场次')
  })

  it('uses one roster write lock across booking and single cancellation',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'}
    vi.mocked(schedulesApi.getDetail).mockResolvedValue(future)
    vi.mocked(studentsApi.getList).mockResolvedValue([{id:'51',status:'active',account:{id:'151',name:'当前学员',mobile:'13800000051',avatar:'',status:'active'},home_store:{id:'11',name:'中心店'},primary_trainer:null,membership:{validity_status:'active'}}] as never)
    let resolveConfirm!:()=>void
    vi.mocked(showConfirmDialog).mockImplementationOnce(()=>new Promise<undefined>(resolve=>{resolveConfirm=()=>resolve(undefined)}))
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises()
    await wrapper.get('.proxy-form select').setValue('51')
    const cancel=wrapper.findAll('button').find(button=>button.text()==='取消预约')!
    await cancel.trigger('click')
    await cancel.trigger('click')
    await (wrapper.vm as unknown as {proxyBook:()=>Promise<void>}).proxyBook()
    expect(showConfirmDialog).toHaveBeenCalledTimes(1);expect(bookingApi.book).not.toHaveBeenCalled();expect(bookingApi.cancel).not.toHaveBeenCalled()
    resolveConfirm();await flushPromises();expect(bookingApi.cancel).toHaveBeenCalledTimes(1);expect(bookingApi.cancel).toHaveBeenCalledWith('41','管理人员代取消')
  })

  it('consumes booking success before a failed authoritative refresh',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'}
    const candidate={id:'59',status:'active',account:{id:'159',name:'新预约学员',mobile:'13800000059',avatar:'',status:'active'},home_store:{id:'11',name:'中心店'},primary_trainer:null,membership:{validity_status:'active'}}
    const created={...bookings[0],id:'99',student:{id:'59',name:'新预约学员',home_store_id:'11'},schedule:{...future,bookings_count:5},hold_type:'count' as const,hold_value:1,hold_status:'held' as const}
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce(future).mockRejectedValueOnce(new Error('refresh-secret'))
    vi.mocked(bookingApi.getScheduleBookings).mockResolvedValueOnce(bookings).mockRejectedValueOnce(new Error('roster-secret'))
    vi.mocked(studentsApi.getList).mockResolvedValue([candidate] as never);vi.mocked(bookingApi.book).mockResolvedValue(created)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();await wrapper.get('.proxy-form select').setValue('59');await wrapper.get('.proxy-form').trigger('submit');await flushPromises()
    expect(bookingApi.book).toHaveBeenCalledWith('8','59');expect(wrapper.text()).toContain('新预约学员');expect(wrapper.text()).toContain('已预占，尚未扣减');expect(wrapper.text()).toContain('预约已成功，名单或容量刷新失败');expect(wrapper.text()).not.toContain('refresh-secret')
  })

  it('consumes a single cancellation without changing the schedule and keeps success when refresh fails',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'}
    const cancelled={...bookings[0],status:'cancelled' as const,hold_status:'released' as const,cancelled_at:'2026-08-27T09:30:00+08:00',cancellation_reason:'管理人员代取消',schedule:future}
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce(future).mockRejectedValueOnce(new Error('refresh-secret'));vi.mocked(bookingApi.getScheduleBookings).mockResolvedValueOnce(bookings).mockRejectedValueOnce(new Error('roster-secret'));vi.mocked(bookingApi.cancel).mockResolvedValue(cancelled)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('store_manager'),Vant]}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='取消预约')!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).toHaveBeenCalledWith('41','管理人员代取消');expect(wrapper.text()).toContain('状态：已发布');expect(wrapper.text()).toContain('预占已释放');expect(wrapper.text()).toContain('预约已取消，名单或容量刷新失败');expect(wrapper.text()).not.toContain('refresh-secret')
  })

  it('uses a safe fallback for unknown hold enums',async()=>{
    vi.mocked(bookingApi.getScheduleBookings).mockResolvedValue([{...bookings[0],hold_type:'technical_type',hold_status:'technical_status'}] as never)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();expect(wrapper.text()).toContain('权益状态暂时无法识别');expect(wrapper.text()).not.toContain('technical_type');expect(wrapper.text()).not.toContain('technical_status')
  })

  it.each(['super_admin','company_admin','store_manager'] as UserRole[])('allows %s to proxy-book only a visible active candidate',async(role)=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future)
    vi.mocked(studentsApi.getList).mockResolvedValue([{id:'59',status:'active',account:{id:'159',name:'范围内学员',mobile:'13800000059',avatar:'',status:'active'},home_store:{id:'11',name:'中心店'},primary_trainer:null,membership:{validity_status:'active'}}] as never)
    const wrapper=mount(BookingView,{global:{plugins:[setRole(role),Vant]}});await flushPromises();await wrapper.get('.proxy-form select').setValue('59');await wrapper.get('.proxy-form').trigger('submit');await flushPromises();expect(bookingApi.book).toHaveBeenCalledTimes(1);expect(bookingApi.book).toHaveBeenCalledWith('8','59')
  })

  it('denies booking and cancellation writes when the employee page is directly mounted as student',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('student'),Vant]}});await flushPromises();expect(wrapper.find('.proxy-form').exists()).toBe(false);expect(wrapper.findAll('button').some(button=>button.text()==='取消预约')).toBe(false)
    const vm=wrapper.vm as unknown as {selectedStudent:string;proxyBook:()=>Promise<void>;cancelBooking:(item:CourseBooking)=>Promise<void>};vm.selectedStudent='51';await vm.proxyBook();await vm.cancelBooking(bookings[0]);expect(bookingApi.book).not.toHaveBeenCalled();expect(bookingApi.cancel).not.toHaveBeenCalled()
  })

  it('maps booking conflicts safely and re-reads authoritative facts without clearing the choice',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future)
    vi.mocked(studentsApi.getList).mockResolvedValue([{id:'59',status:'active',account:{id:'159',name:'范围内学员',mobile:'13800000059',avatar:'',status:'active'},home_store:{id:'11',name:'中心店'},primary_trainer:null,membership:{validity_status:'active'}}] as never)
    vi.mocked(bookingApi.book).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code:'schedule_full',message:'technical-secret',details:{trace:'hidden'}}}}})
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();await wrapper.get('.proxy-form select').setValue('59');await wrapper.get('.proxy-form').trigger('submit');await flushPromises();expect(schedulesApi.getDetail).toHaveBeenCalledTimes(2);expect(bookingApi.getScheduleBookings).toHaveBeenCalledTimes(2);expect(wrapper.text()).toContain('课程容量已满');expect(wrapper.text()).not.toContain('technical-secret');expect((wrapper.get('.proxy-form select').element as HTMLSelectElement).value).toBe('59')
  })

  it('revalidates the current searched candidates synchronously before booking',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future);vi.mocked(studentsApi.getList).mockResolvedValue([{id:'59',status:'active',account:{id:'159',name:'范围内学员',mobile:'13800000059',avatar:'',status:'active'},home_store:{id:'11',name:'中心店'},primary_trainer:null,membership:{validity_status:'active'}}] as never)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();const vm=wrapper.vm as unknown as {selectedStudent:string;studentQuery:string;proxyBook:()=>Promise<void>};vm.selectedStudent='59';vm.studentQuery='隐藏';await vm.proxyBook();expect(bookingApi.book).not.toHaveBeenCalled()
  })

  it('rejects cancellation for a booking outside the current roster and schedule',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();const foreign={...bookings[0],id:'999',schedule:{...future,id:'9'}};await (wrapper.vm as unknown as {cancelBooking:(item:CourseBooking)=>Promise<void>}).cancelBooking(foreign);expect(showConfirmDialog).not.toHaveBeenCalled();expect(bookingApi.cancel).not.toHaveBeenCalled()
  })

  it('prevents schedule switching while a roster write confirmation is pending',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future);let resolveConfirm!:()=>void;vi.mocked(showConfirmDialog).mockImplementationOnce(()=>new Promise<undefined>(resolve=>{resolveConfirm=()=>resolve(undefined)}))
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='取消预约')!.trigger('click');const vm=wrapper.vm as unknown as {selected:CourseSchedule;selectSchedule:(item:CourseSchedule)=>Promise<void>};await vm.selectSchedule({...future,id:'9'});expect(vm.selected.id).toBe('8');expect(wrapper.get('.course-list button').attributes('disabled')).toBeDefined();resolveConfirm();await flushPromises();expect(wrapper.text()).toContain('阿青')
  })

  it('lets the assigned trainer proxy-book but never cancel',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future);vi.mocked(studentsApi.getList).mockResolvedValue([{id:'59',status:'active',account:{id:'159',name:'负责学员',mobile:'13800000059',avatar:'',status:'active'},home_store:{id:'11',name:'中心店'},primary_trainer:{id:'7',name:'林教练'},membership:{validity_status:'active'}}] as never)
    const wrapper=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();await wrapper.get('.proxy-form select').setValue('59');await wrapper.get('.proxy-form').trigger('submit');await flushPromises();expect(bookingApi.book).toHaveBeenCalledWith('8','59');await (wrapper.vm as unknown as {cancelBooking:(item:CourseBooking)=>Promise<void>}).cancelBooking(bookings[0]);expect(bookingApi.cancel).not.toHaveBeenCalled()
  })

  it('maps attendance conflict on single cancellation without exposing backend text',async()=>{
    const future={...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00'};vi.mocked(schedulesApi.getDetail).mockResolvedValue(future);vi.mocked(bookingApi.cancel).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code:'booking_has_attendance',message:'technical-secret'}}}})
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='取消预约')!.trigger('click');await flushPromises();expect(wrapper.text()).toContain('该预约已有签到记录，不能取消');expect(wrapper.text()).not.toContain('technical-secret');expect(bookingApi.getScheduleBookings).toHaveBeenCalledTimes(2)
  })

  it('renders consumed reservation facts without calculating a membership balance',async()=>{
    vi.mocked(bookingApi.getScheduleBookings).mockResolvedValue([{...bookings[0],hold_status:'consumed'}]);const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();expect(wrapper.text()).toContain('1 次 · 出勤后已核销');expect(wrapper.text()).not.toContain('剩余余额')
  })

  it('hides proxy booking and lifecycle writes for terminal schedule states', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule, status:'completed' })
    const pinia = setRole('company_admin')
    const wrapper = mount(BookingView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    expect(wrapper.find('.proxy-form').exists()).toBe(false)
    expect(wrapper.find('.schedule-actions').exists()).toBe(false)
    expect(wrapper.text()).toContain('当前场次不是可预约状态')
    expect(wrapper.findAll('button').some((button) => button.text() === '取消预约')).toBe(false)
  })

  it('offers publish and whole-schedule cancellation for a draft schedule', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule, status:'draft',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const pinia = setRole('company_admin')
    const wrapper = mount(BookingView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    expect(wrapper.text()).toContain('发布场次')
    expect(wrapper.text()).toContain('取消整个场次')
    await wrapper.findAll('button').find((button) => button.text().includes('发布场次'))!.trigger('click')
    await flushPromises()
    expect(schedulesApi.publish).toHaveBeenCalledWith('8')
  })

  it('cancels a draft schedule with a nonblank reason through the same endpoint', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule, status:'draft',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const pinia = setRole('company_admin')
    const wrapper = mount(BookingView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    await wrapper.findAll('button').find((button) => button.text().includes('取消整个场次'))!.trigger('click')
    const form = wrapper.get('.schedule-cancel')
    expect(form.text()).toContain('草稿通常没有有效预约')
    await form.get('textarea').setValue('排课方案作废')
    await form.trigger('submit')
    await flushPromises()
    expect(schedulesApi.cancel).toHaveBeenCalledWith('8', '排课方案作废')
  })

  it('completes a published schedule through the dedicated endpoint', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,starts_at:'2020-08-27T10:00:00+08:00',ends_at:'2020-08-27T11:00:00+08:00' })
    const pinia = setRole('company_admin')
    const wrapper = mount(BookingView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    await wrapper.findAll('button').find((button) => button.text().includes('完成场次'))!.trigger('click')
    await flushPromises()
    expect(schedulesApi.complete).toHaveBeenCalledWith('8')
  })

  it('keeps schedule lifecycle actions separate and requires a reason for whole-schedule cancellation', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const pinia = setRole('company_admin')
    const wrapper = mount(BookingView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    await wrapper.findAll('button').find((button) => button.text().includes('取消整个场次'))!.trigger('click')
    const form = wrapper.get('.schedule-cancel')
    expect(form.text()).toContain('取消本场全部有效预约并释放相应权益预占')
    await form.trigger('submit')
    expect(schedulesApi.cancel).not.toHaveBeenCalled()
    expect(showToast).toHaveBeenCalledWith('取消整个场次必须填写原因')
    await form.get('textarea').setValue('暴雨停课')
    await form.trigger('submit')
    await flushPromises()
    expect(schedulesApi.cancel).toHaveBeenCalledWith('8', '暴雨停课')
  })

  it('keeps authoritative schedule facts visible when roster and student candidates fail independently', async () => {
    vi.mocked(studentsApi.getList).mockRejectedValue(new Error('student-technical'))
    vi.mocked(bookingApi.getScheduleBookings).mockRejectedValue(new Error('roster-technical'))
    const wrapper = mount(BookingView, { global:{ plugins:[setRole('company_admin'),Vant] } })
    await flushPromises()
    expect(wrapper.text()).toContain('流瑜伽 · 预约名单')
    expect(wrapper.text()).toContain('学员选项暂时无法读取')
    expect(wrapper.text()).toContain('预约名单暂时无法读取')
    expect(wrapper.text()).not.toContain('student-technical')
    expect(wrapper.text()).not.toContain('roster-technical')
    expect(wrapper.text()).not.toContain('暂无可管理的已发布课程')
  })

  it.each(['super_admin','company_admin','store_manager'] as UserRole[])('allows %s lifecycle actions but denies student and trainer writes in depth', async (role) => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'draft',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const manager = mount(BookingView, { global:{ plugins:[setRole(role),Vant] } });await flushPromises();expect(manager.text()).toContain('发布场次');manager.unmount()
    for(const denied of ['trainer','student'] as UserRole[]){const wrapper=mount(BookingView,{global:{plugins:[setRole(denied),Vant]}});await flushPromises();expect(wrapper.find('.schedule-actions').exists()).toBe(false);wrapper.unmount()}
    expect(schedulesApi.publish).not.toHaveBeenCalled();expect(schedulesApi.cancel).not.toHaveBeenCalled();expect(schedulesApi.complete).not.toHaveBeenCalled()
  })

  it('enforces the schedule status and time matrix in the rendered actions', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'published',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const future=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();expect(future.text()).toContain('取消整个场次');expect(future.text()).not.toContain('完成场次');future.unmount()
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'published',starts_at:'2020-08-27T10:00:00+08:00',ends_at:'2020-08-27T11:00:00+08:00' })
    const ended=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();expect(ended.text()).toContain('完成场次');expect(ended.text()).not.toContain('取消整个场次')
  })

  it('locks all lifecycle actions before confirmation and sends only one request', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'draft',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    let resolveConfirm!:()=>void;vi.mocked(showConfirmDialog).mockImplementationOnce(()=>new Promise<undefined>(resolve=>{resolveConfirm=()=>resolve(undefined)}))
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();const publish=wrapper.findAll('button').find(button=>button.text().includes('发布场次'))!;await publish.trigger('click');await publish.trigger('click');expect(schedulesApi.publish).not.toHaveBeenCalled();expect(wrapper.findAll('button').find(button=>button.text().includes('取消整个场次'))!.attributes('disabled')).toBeDefined();resolveConfirm();await flushPromises();expect(schedulesApi.publish).toHaveBeenCalledTimes(1)
  })

  it('keeps cancellation success authoritative when roster refresh fails', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'published',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' });vi.mocked(schedulesApi.cancel).mockResolvedValue({ ...schedule,status:'cancelled',cancelled_at:'2026-08-27T09:00:00+08:00',cancellation_reason:'暴雨停课' });vi.mocked(bookingApi.getScheduleBookings).mockResolvedValueOnce(bookings).mockRejectedValueOnce(new Error('roster-down'))
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();await wrapper.findAll('button').find(button=>button.text().includes('取消整个场次'))!.trigger('click');await wrapper.get('.schedule-cancel textarea').setValue(' 暴雨停课 ');await wrapper.get('.schedule-cancel').trigger('submit');await flushPromises();expect(wrapper.text()).toContain('状态：已取消');expect(wrapper.text()).toContain('场次已取消，名单刷新失败');expect(showToast).not.toHaveBeenCalledWith(expect.stringContaining('取消整个场次失败'))
  })

  it('maps attendance cancellation conflict and re-reads the authoritative schedule', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({ ...schedule,status:'published',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' }).mockResolvedValueOnce({ ...schedule,status:'published',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' });vi.mocked(schedulesApi.cancel).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'schedule_has_attendance',message:'technical-secret',details:{trace:'hidden'}}}}})
    const wrapper=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();await wrapper.findAll('button').find(button=>button.text().includes('取消整个场次'))!.trigger('click');await wrapper.get('.schedule-cancel textarea').setValue('停课');await wrapper.get('.schedule-cancel').trigger('submit');await flushPromises();expect(schedulesApi.getDetail).toHaveBeenCalledTimes(2);expect(wrapper.text()).toContain('请先更正出勤或迟到记录');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('schedule_has_attendance')
  })

  it('shows terminal timestamps and removes trainer check-in from non-published schedules', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'completed',completed_at:'2026-08-27T12:00:00+08:00' })
    const completed=mount(BookingView,{global:{plugins:[setRole('company_admin'),Vant]}});await flushPromises();expect(completed.text()).toContain('完成时间');completed.unmount()
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'cancelled',cancelled_at:'2026-08-27T09:00:00+08:00',cancellation_reason:'停课' })
    const cancelled=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();expect(cancelled.text()).toContain('取消时间');expect(cancelled.findAll('button').some(button=>button.text()==='点名签到')).toBe(false)
  })

  it('shows trainer check-in only after a published schedule has started', async () => {
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'published',starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const future=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();expect(future.findAll('button').some(button=>button.text()==='点名签到')).toBe(false);future.unmount()
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,status:'published',starts_at:'2020-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const started=mount(BookingView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();expect(started.findAll('button').some(button=>button.text()==='点名签到')).toBe(true)
  })

  it('T04 submits all four selected statuses in one batch request', async () => {
    const pinia = setRole('trainer')
    const wrapper = mount(CheckInView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    const selects = wrapper.findAll('.student-row select')
    expect(selects[0].findAll('option').map((option) => option.attributes('value'))).toEqual(['present','late','absent','leave'])
    await selects[0].setValue('present')
    await selects[1].setValue('late')
    await selects[2].setValue('absent')
    await selects[3].setValue('leave')
    await wrapper.get('.sticky-action button').trigger('click')
    await flushPromises()
    expect(attendanceApi.batchCheckIn).toHaveBeenCalledTimes(1)
    expect(attendanceApi.batchCheckIn).toHaveBeenCalledWith('8', [
      { booking_id:41, status:'present' }, { booking_id:42, status:'late' },
      { booking_id:43, status:'absent' }, { booking_id:44, status:'leave' },
    ])
    expect(wrapper.text()).toContain('预约仅预占权益；登记出勤或迟到时才实际扣减')
  })

  it.each(['super_admin','company_admin','store_manager','student'] as UserRole[])('keeps T04 read-only for %s even when directly mounted',async(role)=>{
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,starts_at:'2020-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const wrapper=mount(CheckInView,{global:{plugins:[setRole(role),Vant]}})
    await flushPromises()
    expect(wrapper.text()).toContain('仅授课训练师可在开课后点名')
    expect(wrapper.find('.sticky-action').exists()).toBe(false)
    await (wrapper.vm as unknown as {batchCheckIn:()=>Promise<void>}).batchCheckIn()
    expect(attendanceApi.batchCheckIn).not.toHaveBeenCalled()
  })

  it('keeps T04 read-only before start and for another trainer schedule',async()=>{
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,starts_at:'2099-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const future=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();expect(future.text()).toContain('课程尚未开始');expect(future.find('.sticky-action').exists()).toBe(false);future.unmount()
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({ ...schedule,trainer_id:'9',starts_at:'2020-08-27T10:00:00+08:00',ends_at:'2099-08-27T11:00:00+08:00' })
    const other=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();expect(other.text()).toContain('仅当前场次的授课训练师可点名');expect(other.find('.sticky-action').exists()).toBe(false)
  })

  it('separates schedule, attendance facts and class-record auxiliary failures',async()=>{
    vi.mocked(classRecordsApi.list).mockRejectedValueOnce(new Error('record-secret'))
    const auxiliary=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();expect(auxiliary.text()).toContain('流瑜伽');expect(auxiliary.text()).toContain('危险更正前请重试');expect(auxiliary.find('.sticky-action').exists()).toBe(true);expect(auxiliary.text()).not.toContain('record-secret');auxiliary.unmount()
    vi.mocked(bookingApi.getScheduleBookings).mockRejectedValueOnce(new Error('booking-secret'))
    const facts=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();expect(facts.text()).toContain('流瑜伽');expect(facts.text()).toContain('预约名单暂时无法读取');expect(facts.find('.sticky-action').exists()).toBe(false);expect(facts.text()).not.toContain('booking-secret')
  })

  it('allows absence and leave only after the schedule ends and revalidates in the submit function',async()=>{
    vi.useFakeTimers();vi.setSystemTime(new Date('2026-08-27T10:30:00+08:00'))
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises()
    const first=wrapper.findAll('.student-row select')[0]
    expect(first.find('option[value="absent"]').attributes('disabled')).toBeDefined()
    ;(wrapper.vm as unknown as {choices:Record<string,string>}).choices['41']='absent';await (wrapper.vm as unknown as {batchCheckIn:()=>Promise<void>}).batchCheckIn()
    expect(attendanceApi.batchCheckIn).not.toHaveBeenCalled();expect(wrapper.text()).toContain('课程结束后才能登记缺席或请假')
    vi.setSystemTime(new Date('2026-08-27T11:00:00+08:00'));await (wrapper.vm as unknown as {batchCheckIn:()=>Promise<void>}).batchCheckIn()
    expect(attendanceApi.batchCheckIn).toHaveBeenCalled();wrapper.unmount();vi.useRealTimers()
  })

  it('consumes all four batch attendance results before a failed refresh',async()=>{
    const results:Attendance[]=[
      {...existingAttendance,status:'present'},
      {...existingAttendance,id:'62',booking_id:'42',student_id:'52',student_name:'小瑜',status:'late',deduction_type:'stored_value',deduction_value:8000},
      {...existingAttendance,id:'63',booking_id:'43',student_id:'53',student_name:'小岚',status:'absent',checked_in_at:null,deduction_type:null,deduction_value:0,deducted_at:null},
      {...existingAttendance,id:'64',booking_id:'44',student_id:'54',student_name:'阿禾',status:'leave',checked_in_at:null,deduction_type:null,deduction_value:0,deducted_at:null},
    ]
    vi.mocked(attendanceApi.batchCheckIn).mockResolvedValue(results);vi.mocked(bookingApi.getScheduleBookings).mockResolvedValueOnce(bookings).mockRejectedValueOnce(new Error('booking-refresh-secret'));vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValueOnce([]).mockRejectedValueOnce(new Error('attendance-refresh-secret'))
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();await wrapper.get('.sticky-action button').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('已登记 4/4 人 · 出勤或迟到 2 人');expect(wrapper.text()).toContain('已扣 ¥80.00');expect(wrapper.text()).toContain('整批登记已成功，权益或名单刷新失败');expect(wrapper.text()).not.toContain('整批未写入');expect(wrapper.text()).not.toContain('refresh-secret')
  })

  it('uses one attendance write lock across batch and correction',async()=>{
    vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValue([existingAttendance])
    let resolveBatch!:(value:Attendance[])=>void;vi.mocked(attendanceApi.batchCheckIn).mockImplementationOnce(()=>new Promise(resolve=>{resolveBatch=resolve}))
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();await wrapper.findAll('.student-row select')[0].setValue('late');await wrapper.get('.correction-panel textarea').setValue('实际迟到');const actions=wrapper.findAll('.sticky-action button');await actions[actions.length-1].trigger('click');await (wrapper.vm as unknown as {submitCorrection:()=>Promise<void>}).submitCorrection();expect(attendanceApi.correct).not.toHaveBeenCalled();expect(attendanceApi.batchCheckIn).toHaveBeenCalledTimes(1);resolveBatch([]);await flushPromises()
  })

  it('blocks present or late to absence correction when a class record already exists',async()=>{
    vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValue([existingAttendance]);vi.mocked(classRecordsApi.list).mockResolvedValue([{id:'71',attendance_id:'61'}] as never)
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();await wrapper.findAll('.student-row select')[0].setValue('absent');await flushPromises();expect(wrapper.text()).toContain('已有课时档案，不能更正为缺席或请假');expect(wrapper.find('.correction-panel').exists()).toBe(false);expect(attendanceApi.correct).not.toHaveBeenCalled()
  })

  it('blocks a dangerous correction while class-record facts are unavailable but keeps safe attendance actions available',async()=>{
    vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValue([existingAttendance]);vi.mocked(classRecordsApi.list).mockRejectedValueOnce(new Error('record-secret'))
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises()
    await wrapper.findAll('.student-row select')[0].setValue('absent');await flushPromises()
    expect(wrapper.text()).toContain('危险更正前请重试档案事实');expect(wrapper.find('.correction-panel').exists()).toBe(false)
    await (wrapper.vm as unknown as {submitCorrection:()=>Promise<void>}).submitCorrection();expect(attendanceApi.correct).not.toHaveBeenCalled();expect(wrapper.find('.sticky-action').exists()).toBe(true);expect(wrapper.text()).not.toContain('record-secret')
  })

  it('does not expose unknown attendance error messages or codes',async()=>{
    vi.mocked(attendanceApi.batchCheckIn).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'technical_code',message:'<b>technical-secret</b>',details:{trace:'hidden'}}}}})
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();const actions=wrapper.findAll('.sticky-action button');await actions[actions.length-1].trigger('click');await flushPromises();expect(attendanceApi.batchCheckIn).toHaveBeenCalledTimes(1);expect(wrapper.text()).toContain('签到事实已变化，请刷新后重试');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('technical_code')
  })

  it('blocks writes while attendance facts refresh and after a refresh error',async()=>{
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();let resolveBookings!:(value:CourseBooking[])=>void;vi.mocked(bookingApi.getScheduleBookings).mockImplementationOnce(()=>new Promise(resolve=>{resolveBookings=resolve}));const loading=(wrapper.vm as unknown as {loadBookings:()=>Promise<boolean>;batchCheckIn:()=>Promise<void>}).loadBookings();await (wrapper.vm as unknown as {batchCheckIn:()=>Promise<void>}).batchCheckIn();expect(attendanceApi.batchCheckIn).not.toHaveBeenCalled();resolveBookings(bookings);await loading
    vi.mocked(bookingApi.getScheduleBookings).mockRejectedValueOnce(new Error('refresh-secret'));await (wrapper.vm as unknown as {loadBookings:()=>Promise<boolean>}).loadBookings();await (wrapper.vm as unknown as {batchCheckIn:()=>Promise<void>}).batchCheckIn();expect(attendanceApi.batchCheckIn).not.toHaveBeenCalled();expect(wrapper.text()).toContain('预约名单暂时无法读取');expect(wrapper.text()).not.toContain('refresh-secret')
  })

  it('re-reads all attendance facts after 409 and preserves choices when the reread fails',async()=>{
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce(schedule).mockRejectedValueOnce(new Error('schedule-secret'));vi.mocked(bookingApi.getScheduleBookings).mockResolvedValueOnce(bookings).mockRejectedValueOnce(new Error('booking-secret'));vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValueOnce([]).mockRejectedValueOnce(new Error('attendance-secret'));vi.mocked(attendanceApi.batchCheckIn).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code:'membership_balance_changed',message:'technical-secret'}}}})
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();await wrapper.findAll('.student-row select')[0].setValue('leave');const actions=wrapper.findAll('.sticky-action button');await actions[actions.length-1].trigger('click');await flushPromises();expect(schedulesApi.getDetail).toHaveBeenCalledTimes(2);expect(bookingApi.getScheduleBookings).toHaveBeenCalledTimes(2);expect(attendanceApi.getScheduleAttendances).toHaveBeenCalledTimes(2);expect(classRecordsApi.list).toHaveBeenCalledTimes(2);expect((wrapper.findAll('.student-row select')[0].element as HTMLSelectElement).value).toBe('leave');expect(wrapper.text()).toContain('最新签到事实暂时无法确认');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('consumes a correction response before refresh and never reverses success',async()=>{
    const corrected={...existingAttendance,status:'late' as const,checked_in_at:'2026-08-27T10:12:00+08:00'};vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValueOnce([existingAttendance]).mockRejectedValueOnce(new Error('attendance-refresh-secret'));vi.mocked(bookingApi.getScheduleBookings).mockResolvedValueOnce(bookings).mockRejectedValueOnce(new Error('booking-refresh-secret'));vi.mocked(attendanceApi.correct).mockResolvedValue(corrected)
    const wrapper=mount(CheckInView,{global:{plugins:[setRole('trainer'),Vant]}});await flushPromises();await wrapper.findAll('.student-row select')[0].setValue('late');await wrapper.get('.correction-panel textarea').setValue('实际迟到');await wrapper.get('.correction-panel').trigger('submit');await flushPromises();expect(attendanceApi.correct).toHaveBeenCalledWith('61','late','实际迟到');expect(wrapper.text()).toContain('签到已更正为迟到，权益或名单刷新失败');expect(wrapper.text()).toContain('迟到');expect(wrapper.text()).not.toContain('签到更正失败');expect(wrapper.text()).not.toContain('refresh-secret')
  })

  it('requires a user-entered nonblank reason before changing an existing status', async () => {
    vi.mocked(attendanceApi.getScheduleAttendances).mockResolvedValue([existingAttendance])
    const pinia = setRole('trainer')
    const wrapper = mount(CheckInView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    const select = wrapper.findAll('.student-row select')[0]
    await select.setValue('present')
    expect(wrapper.find('.correction-panel').exists()).toBe(false)
    expect(attendanceApi.correct).not.toHaveBeenCalled()
    await select.setValue('late')
    const form = wrapper.get('.correction-panel')
    await form.trigger('submit')
    expect(attendanceApi.correct).not.toHaveBeenCalled()
    expect(showToast).toHaveBeenCalledWith('更正为不同状态必须填写原因')
    await form.get('textarea').setValue('实际迟到')
    await form.trigger('submit')
    await flushPromises()
    expect(attendanceApi.correct).toHaveBeenCalledWith('61', 'late', '实际迟到')
  })

  it('preserves a 409 business reason for an all-or-nothing batch failure', async () => {
    vi.mocked(attendanceApi.batchCheckIn).mockRejectedValue({
      isAxiosError:true, response:{ status:409, data:{ error:{ code:'membership_balance_insufficient', message:'会员可用余额不足' } } },
    })
    const pinia = setRole('trainer')
    const wrapper = mount(CheckInView, { global:{ plugins:[pinia,Vant] } })
    await flushPromises()
    await wrapper.get('.sticky-action button').trigger('click')
    await flushPromises()
    expect(showToast).toHaveBeenCalledWith('会员次数或储值余额不足，整批未写入')
  })
})
