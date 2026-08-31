import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { dashboardApi, type StudentDashboard } from '@/api/modules/dashboard'
import { bookingApi, schedulesApi, type CourseBooking, type CourseSchedule } from '@/api/modules/courses'
import type { UserRole } from '@/api/modules/auth'
import { useAuthStore } from '@/stores/auth'
import StudentHome from '@/views/student/StudentHome.vue'
import CourseList from '@/views/student/CourseList.vue'
import CourseDetail from '@/views/student/CourseDetail.vue'
import BookingList from '@/views/student/BookingList.vue'
import { showToast } from 'vant'

vi.mock('@/api/modules/dashboard', async importOriginal => {
  const actual = await importOriginal<typeof import('@/api/modules/dashboard')>()
  return { ...actual, dashboardApi: { get: vi.fn() } }
})
vi.mock('@/api/modules/courses', async importOriginal => {
  const actual = await importOriginal<typeof import('@/api/modules/courses')>()
  return {
    ...actual,
    schedulesApi: { ...actual.schedulesApi, getList: vi.fn(), getDetail: vi.fn() },
    bookingApi: { ...actual.bookingApi, getMyBookings: vi.fn(), book: vi.fn(), cancel: vi.fn() },
  }
})
vi.mock('vant', async importOriginal => {
  const actual = await importOriginal<typeof import('vant')>()
  return { ...actual, showToast: vi.fn(), showConfirmDialog: vi.fn() }
})

const schedule: CourseSchedule = {
  id:'81', company_id:'2', store_id:'4', store_name:'滨江店', room_id:'5', room_name:'一号教室',
  course_template_id:'6', course_name:'流瑜伽', category:'group', trainer_id:'7', trainer_name:'林教练',
  starts_at:'2099-08-28T10:00:00+08:00', ends_at:'2099-08-28T11:00:00+08:00', capacity:8,
  bookings_count:2, booking_deadline:'2099-08-28T09:00:00+08:00', mode:'single', recurring_batch_key:'',
  status:'published', completed_at:null, cancelled_at:null, cancellation_reason:'', course_description:'呼吸与流动',
  course_cover:'media:course-cover', course_difficulty:'beginner', trainer_avatar:'', viewer_booking_id:null,
  viewer_booking_status:null, booking_availability:'open', can_book:true,
}
const shanghaiToday=new Date(Date.now()+8*60*60*1000).toISOString().slice(0,10)
const shanghaiMonthStart=`${shanghaiToday.slice(0,7)}-01`
const dashboard: StudentDashboard = {
  kind:'student', role:'student', scope:{type:'student',student_id:'31',company_id:'2'},
  period:{start_date:shanghaiMonthStart,end_date:shanghaiToday},
  summary:{completed_record_count:3,average_rating:4.5,attendance:{present:2,late:1,absent:0,leave:0,total:3,attendance_rate:100}},
  rating_trend:[], next_booking:null, active_plan:null,
}
const booking: CourseBooking = {
  id:'91', company_id:'2', status:'booked', booked_at:'2026-08-27T10:00:00+08:00',
  student:{id:'31',name:'周同学',home_store_id:'4'}, schedule:{...schedule},
  hold_type:'count', hold_value:1, hold_status:'held', cancelled_at:null, cancellation_reason:'', attendance:null,
}

function activate(role: UserRole) {
  const pinia=createPinia(); setActivePinia(pinia)
  const auth=useAuthStore(pinia)
  auth.token='token'
  auth.user={id:'9',mobile:'13800000000',name:'测试用户',avatar:'',role,company_id:role==='super_admin'?null:'2',primary_store_id:role==='student'?'4':null,status:'active'}
  return pinia
}

async function detailRouter(path='/student/courses/81') {
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/student/courses',component:CourseList},
    {path:'/student/courses/:id',component:CourseDetail},
    {path:'/student/bookings',component:BookingList},
  ]})
  await router.push(path); await router.isReady(); return router
}

describe('F-STUDENT-01 browse and booking hardening',()=>{
  beforeEach(()=>{
    vi.clearAllMocks()
    vi.mocked(dashboardApi.get).mockResolvedValue(dashboard)
    vi.mocked(schedulesApi.getList).mockResolvedValue([{...schedule}])
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({...schedule})
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...booking}])
    vi.mocked(bookingApi.book).mockResolvedValue({...booking})
  })

  it.each<UserRole>(['super_admin','company_admin','store_manager','trainer'])('blocks direct %s mounts from all student browse and booking reads',async role=>{
    const pinia=activate(role)
    const home=mount(StudentHome,{global:{plugins:[pinia],stubs:{RouterLink:true}}})
    const list=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:true,PrivateMediaImage:true}}})
    const router=await detailRouter()
    const detail=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}})
    const bookings=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}})
    await flushPromises()
    expect(dashboardApi.get).not.toHaveBeenCalled()
    expect(schedulesApi.getList).not.toHaveBeenCalled()
    expect(schedulesApi.getDetail).not.toHaveBeenCalled()
    expect(bookingApi.getMyBookings).not.toHaveBeenCalled()
    expect(bookingApi.book).not.toHaveBeenCalled()
    expect(home.text()+list.text()+detail.text()+bookings.text()).toContain('仅学员账号可查看')
  })

  it('rejects a foreign or malformed student dashboard without exposing response details',async()=>{
    const pinia=activate('student')
    vi.mocked(dashboardApi.get).mockResolvedValue({...dashboard,scope:{type:'student',student_id:'31',company_id:'foreign'},next_booking:{booking_id:'secret-id',schedule_id:'81',name:'<b>secret</b>',store_name:'门店',trainer_name:'教练',starts_at:schedule.starts_at,ends_at:schedule.ends_at}})
    const wrapper=mount(StudentHome,{global:{plugins:[pinia],stubs:{RouterLink:true}}});await flushPromises()
    expect(dashboardApi.get).toHaveBeenCalledWith()
    expect(wrapper.text()).toContain('数据暂时无法确认')
    expect(wrapper.text()).not.toContain('secret')
    expect(wrapper.text()).not.toContain('foreign')
  })

  it('accepts only the default Shanghai month period and rejects inconsistent attendance or trend facts',async()=>{
    const pinia=activate('student')
    const validTrend=[{week_start:'2026-08-03',average_rating:4.2},{week_start:'2026-08-10',average_rating:4.6}]
    vi.mocked(dashboardApi.get).mockResolvedValue({...dashboard,rating_trend:validTrend})
    const valid=mount(StudentHome,{global:{plugins:[pinia],stubs:{RouterLink:true}}});await flushPromises()
    expect(valid.text()).toContain('2026-08-03');expect(valid.text()).toContain('2026-08-10')
    valid.unmount()

    for(const malformed of [
      {...dashboard,period:{start_date:'2000-01-01',end_date:shanghaiToday}},
      {...dashboard,summary:{...dashboard.summary,attendance:{...dashboard.summary.attendance,total:4}}},
      {...dashboard,rating_trend:[validTrend[0],validTrend[0]]},
      {...dashboard,rating_trend:[validTrend[1],validTrend[0]]},
    ]){
      vi.mocked(dashboardApi.get).mockResolvedValueOnce(malformed as StudentDashboard)
      const wrapper=mount(StudentHome,{global:{plugins:[pinia],stubs:{RouterLink:true}}});await flushPromises()
      expect(wrapper.text()).toContain('数据暂时无法确认')
      expect(wrapper.text()).not.toContain('2026-08-03')
      wrapper.unmount()
    }
  })

  it('keeps only authenticated available schedules and resolves private covers through the shared media component',async()=>{
    const pinia=activate('student')
    vi.mocked(schedulesApi.getList).mockResolvedValue([{...schedule,company_id:'foreign'},schedule,{...schedule}])
    const wrapper=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:{template:'<a class="course-card"><slot /></a>'},PrivateMediaImage:{props:['reference'],template:'<div data-testid="private-cover" :data-reference="reference" />'}}}});await flushPromises()
    expect(wrapper.findAll('.course-card')).toHaveLength(1)
    expect(wrapper.text()).toContain('部分场次数据异常，已隐藏')
    expect(wrapper.get('[data-testid="private-cover"]').attributes('data-reference')).toBe('media:course-cover')
    expect(wrapper.html()).not.toContain('background-image')
  })

  it('distinguishes an all-invalid response from a genuinely empty schedule list',async()=>{
    const pinia=activate('student');vi.mocked(schedulesApi.getList).mockResolvedValue([{...schedule,company_id:'foreign'}])
    const invalid=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:true,PrivateMediaImage:true}}});await flushPromises()
    expect(invalid.text()).toContain('数据暂时无法确认');expect(invalid.text()).not.toContain('当前筛选暂无可预约课程')
    vi.mocked(schedulesApi.getList).mockResolvedValue([])
    const empty=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:true,PrivateMediaImage:true}}});await flushPromises()
    expect(empty.text()).toContain('当前筛选暂无可预约课程');expect(empty.text()).not.toContain('数据暂时无法确认')
  })

  it('validates filters before requests and sends exact Shanghai day boundaries',async()=>{
    const pinia=activate('student'),wrapper=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:true,PrivateMediaImage:true}}});await flushPromises()
    const vm=wrapper.vm as unknown as {date:string;storeId:string;category:string;load:()=>Promise<boolean>}
    const initial=vi.mocked(schedulesApi.getList).mock.calls.length
    vm.date='2026-02-30';await vm.load();vm.date='';vm.storeId='999';await vm.load();vm.storeId='';vm.category='private<script>';await vm.load()
    expect(schedulesApi.getList).toHaveBeenCalledTimes(initial)
    expect(wrapper.text()).not.toContain('<script>')
    vm.category='group';vm.date='2026-08-27';await vm.load()
    expect(schedulesApi.getList).toHaveBeenLastCalledWith({available:true,ordering:'starts_at',starts_from:'2026-08-27T00:00:00+08:00',starts_before:'2026-08-28T00:00:00+08:00',category:'group'})
  })

  it('deduplicates identical filters and makes the latest different filter authoritative',async()=>{
    const pinia=activate('student'),wrapper=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:{template:'<a><slot /></a>'},PrivateMediaImage:true}}});await flushPromises()
    const vm=wrapper.vm as unknown as {date:string;load:()=>Promise<boolean>}
    let resolveA!:(value:CourseSchedule[])=>void,resolveB!:(value:CourseSchedule[])=>void
    vi.mocked(schedulesApi.getList).mockImplementationOnce(()=>new Promise(resolve=>{resolveA=resolve})).mockImplementationOnce(()=>new Promise(resolve=>{resolveB=resolve}))
    vm.date='2026-08-28';const a=vm.load(),same=vm.load();expect(schedulesApi.getList).toHaveBeenCalledTimes(2)
    vm.date='2026-08-29';const b=vm.load();expect(schedulesApi.getList).toHaveBeenCalledTimes(3)
    resolveB([{...schedule,id:'83',course_name:'最新筛选'}]);await b;resolveA([{...schedule,id:'82',course_name:'旧筛选'}]);await Promise.all([a,same]);await flushPromises()
    expect(wrapper.text()).toContain('最新筛选');expect(wrapper.text()).not.toContain('旧筛选')
  })

  it('makes the final controls authoritative when A to B to the same pending A key races',async()=>{
    const pinia=activate('student'),wrapper=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:{template:'<a><slot /></a>'},PrivateMediaImage:true}}});await flushPromises()
    const vm=wrapper.vm as unknown as {date:string;load:()=>Promise<boolean>}
    let resolveA!:(value:CourseSchedule[])=>void,resolveB!:(value:CourseSchedule[])=>void
    vi.mocked(schedulesApi.getList).mockImplementationOnce(()=>new Promise(resolve=>{resolveA=resolve})).mockImplementationOnce(()=>new Promise(resolve=>{resolveB=resolve}))
    vm.date='2026-08-28';const firstA=vm.load()
    vm.date='2026-08-29';const b=vm.load()
    vm.date='2026-08-28';const finalA=vm.load()
    expect(schedulesApi.getList).toHaveBeenCalledTimes(3)
    resolveA([{...schedule,id:'82',course_name:'最终 A 筛选'}]);await Promise.all([firstA,finalA]);await flushPromises()
    expect(wrapper.text()).toContain('最终 A 筛选')
    resolveB([{...schedule,id:'83',course_name:'过期 B 筛选'}]);await b;await flushPromises()
    expect(wrapper.text()).toContain('最终 A 筛选');expect(wrapper.text()).not.toContain('过期 B 筛选')
  })

  it('preserves the last successful list on background failure and retries the frozen failed filter',async()=>{
    const pinia=activate('student'),wrapper=mount(CourseList,{global:{plugins:[pinia],stubs:{RouterLink:{template:'<a><slot /></a>'},PrivateMediaImage:true}}});await flushPromises()
    const vm=wrapper.vm as unknown as {date:string;load:()=>Promise<boolean>;retry:()=>Promise<boolean>}
    vi.mocked(schedulesApi.getList).mockRejectedValueOnce({isAxiosError:true,response:{status:500,data:{error:{message:'technical-secret'}}}})
    vm.date='2026-08-28';await vm.load();await flushPromises();expect(wrapper.text()).toContain('流瑜伽');expect(wrapper.text()).toContain('课程加载失败');expect(wrapper.text()).not.toContain('technical-secret')
    vm.date='2026-08-29';vi.mocked(schedulesApi.getList).mockResolvedValueOnce([{...schedule,id:'82',course_name:'重试结果'}]);await vm.retry();await flushPromises()
    expect(schedulesApi.getList).toHaveBeenLastCalledWith(expect.objectContaining({starts_from:'2026-08-28T00:00:00+08:00'}));expect(wrapper.text()).toContain('重试结果')
  })

  it('rejects invalid route ids and clears A facts during A to B route reuse',async()=>{
    const pinia=activate('student'),invalidRouter=await detailRouter('/student/courses/not-an-id')
    const invalid=mount(CourseDetail,{global:{plugins:[pinia,invalidRouter],stubs:{PrivateMediaImage:true}}});await flushPromises()
    expect(schedulesApi.getDetail).not.toHaveBeenCalled();expect(invalid.text()).toContain('场次编号无效')
    vi.clearAllMocks();let resolveB!:(value:CourseSchedule)=>void
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule}).mockImplementationOnce(()=>new Promise(resolve=>{resolveB=resolve}))
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises();expect(wrapper.text()).toContain('流瑜伽')
    await router.push('/student/courses/82');await flushPromises();expect(wrapper.text()).not.toContain('流瑜伽')
    resolveB({...schedule,id:'82',course_name:'新场次'});await flushPromises();expect(wrapper.text()).toContain('新场次')
  })

  it('re-reads authoritative schedule facts before booking and sends no POST after closure',async()=>{
    const pinia=activate('student'),closed={...schedule,booking_availability:'full' as const,can_book:false,bookings_count:8}
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule}).mockResolvedValueOnce(closed)
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    await (wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises()
    expect(schedulesApi.getDetail).toHaveBeenCalledTimes(2);expect(bookingApi.book).not.toHaveBeenCalled();expect(wrapper.text()).toContain('预约状态已变化');expect(wrapper.text()).toContain('已满员')
  })

  it('abandons an A preflight when the route switches to B without posting or leaking A write state',async()=>{
    const pinia=activate('student');let resolveA!:(value:CourseSchedule)=>void
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule}).mockImplementationOnce(()=>new Promise(resolve=>{resolveA=resolve}))
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    const pending=(wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises()
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule,id:'82',course_name:'B场次'})
    await router.push('/student/courses/82');await flushPromises();resolveA({...schedule});await pending;await flushPromises()
    expect(bookingApi.book).not.toHaveBeenCalled();expect(wrapper.text()).toContain('B场次');expect(wrapper.text()).not.toContain('预约未完成');expect(showToast).not.toHaveBeenCalled()
  })

  it('does not let an A conflict reread overwrite B after route reuse',async()=>{
    const pinia=activate('student');let rejectA!:(reason:unknown)=>void,resolveConflict!:(value:CourseSchedule)=>void
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule}).mockResolvedValueOnce({...schedule}).mockImplementationOnce(()=>new Promise(resolve=>{resolveConflict=resolve}))
    vi.mocked(bookingApi.book).mockImplementationOnce(()=>new Promise((_resolve,reject)=>{rejectA=reject}))
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    const pending=(wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises();rejectA({isAxiosError:true,response:{status:409,data:{error:{code:'schedule_full'}}}});await flushPromises()
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule,id:'82',course_name:'B场次'})
    await router.push('/student/courses/82');await flushPromises();resolveConflict({...schedule,booking_availability:'full',can_book:false,bookings_count:8});await pending;await flushPromises()
    expect(wrapper.text()).toContain('B场次');expect(wrapper.text()).not.toContain('已同步最新场次状态');expect(wrapper.text()).not.toContain('场次已满员');expect(showToast).not.toHaveBeenCalled()
  })

  it('single-flights booking, validates the 2xx Booking and navigates with the same identity',async()=>{
    const pinia=activate('student');let resolvePreflight!:(value:CourseSchedule)=>void
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule}).mockImplementationOnce(()=>new Promise(resolve=>{resolvePreflight=resolve}))
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    const vm=wrapper.vm as unknown as {book:()=>Promise<void>};const first=vm.book(),duplicate=vm.book();resolvePreflight({...schedule});await Promise.all([first,duplicate]);await flushPromises()
    expect(bookingApi.book).toHaveBeenCalledTimes(1);expect(bookingApi.book).toHaveBeenCalledWith('81');expect(showToast).toHaveBeenCalledWith('预约成功');expect(router.currentRoute.value.fullPath).toBe('/student/bookings?booked=91')
  })

  it('does not toast or navigate for a malformed successful Booking response',async()=>{
    const pinia=activate('student');vi.mocked(schedulesApi.getDetail).mockResolvedValue({...schedule});vi.mocked(bookingApi.book).mockResolvedValue({...booking,company_id:'foreign'})
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises();await (wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises()
    expect(showToast).not.toHaveBeenCalled();expect(router.currentRoute.value.path).toBe('/student/courses/81');expect(wrapper.text()).toContain('预约结果暂时无法确认');expect(wrapper.text()).not.toContain('foreign')
  })

  it('ignores a late A booking response after route reuse switches to B',async()=>{
    const pinia=activate('student');let resolveBooking!:(value:CourseBooking)=>void
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({...schedule});vi.mocked(bookingApi.book).mockImplementation(()=>new Promise(resolve=>{resolveBooking=resolve}))
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises();const pending=(wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises()
    vi.mocked(schedulesApi.getDetail).mockResolvedValue({...schedule,id:'82',course_name:'B场次'});await router.push('/student/courses/82');await flushPromises();resolveBooking({...booking});await pending;await flushPromises()
    expect(router.currentRoute.value.path).toBe('/student/courses/82');expect(wrapper.text()).toContain('B场次');expect(showToast).not.toHaveBeenCalled()
  })

  it('requires a restored booking to preserve the previous Booking id',async()=>{
    const pinia=activate('student'),restorable={...schedule,viewer_booking_id:'91',viewer_booking_status:'cancelled' as const}
    vi.mocked(schedulesApi.getDetail).mockResolvedValue(restorable);vi.mocked(bookingApi.book).mockResolvedValue({...booking,id:'92'})
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises();await (wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises()
    expect(router.currentRoute.value.path).toBe('/student/courses/81');expect(wrapper.text()).toContain('预约结果暂时无法确认')
    vi.mocked(bookingApi.book).mockResolvedValue({...booking,id:'91'});await (wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises();expect(router.currentRoute.value.fullPath).toBe('/student/bookings?booked=91')
  })

  it.each([
    ['schedule_full','场次已满员'],['schedule_not_bookable','当前不可预约'],['membership_not_valid','会员权益在本场次日期无效'],
    ['membership_balance_insufficient','会员可用权益不足'],['student_time_conflict','该时间段已有其他预约'],['booking_deadline_passed','已超过预约截止时间'],['booking_already_exists','你已预约该场次'],
  ])('maps stable booking conflict %s and re-reads schedule facts',async(code,label)=>{
    const pinia=activate('student');vi.mocked(schedulesApi.getDetail).mockResolvedValue({...schedule});vi.mocked(bookingApi.book).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code,message:'technical-secret'}}}})
    const router=await detailRouter(),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises();await (wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises()
    expect(schedulesApi.getDetail).toHaveBeenCalledTimes(3);expect(wrapper.text()).toContain(label);expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('makes S04 confirm the same Booking and display hold without calling it consumption',async()=>{
    const pinia=activate('student'),router=await detailRouter('/student/bookings?booked=91')
    const wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    expect(bookingApi.getMyBookings).toHaveBeenCalledWith();expect(wrapper.get('[data-success-booking="true"]')).toBeTruthy();expect(wrapper.text()).toContain('预约成功：流瑜伽');expect(wrapper.text()).toContain('已预占 1 次（尚未消费）');expect(wrapper.text()).not.toContain('已消费')
  })

  it('does not claim booking success when S04 cannot find the handed-off identity',async()=>{
    const pinia=activate('student'),router=await detailRouter('/student/bookings?booked=92'),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    expect(wrapper.text()).toContain('同一预约暂时无法确认');expect(wrapper.text()).not.toContain('预约成功：');expect(wrapper.text()).not.toContain('technical')
  })
})
