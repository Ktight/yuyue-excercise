import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { UserRole } from '@/api/modules/auth'
import { bookingApi, type Attendance, type CourseBooking, type CourseSchedule } from '@/api/modules/courses'
import { useAuthStore } from '@/stores/auth'
import BookingList from '@/views/student/BookingList.vue'
import CheckIn from '@/views/student/CheckIn.vue'
import { showToast } from 'vant'

vi.mock('@/api/modules/courses', async importOriginal=>{
  const actual=await importOriginal<typeof import('@/api/modules/courses')>()
  return{...actual,bookingApi:{...actual.bookingApi,getMyBookings:vi.fn(),checkIn:vi.fn()}}
})
vi.mock('vant',async importOriginal=>{const actual=await importOriginal<typeof import('vant')>();return{...actual,showToast:vi.fn()}})

const schedule:CourseSchedule={id:'81',company_id:'2',store_id:'4',store_name:'滨江店',room_id:'5',room_name:'一号教室',course_template_id:'6',course_name:'流瑜伽长课程名称',category:'group',trainer_id:'7',trainer_name:'林教练',starts_at:'2026-08-27T10:00:00+08:00',ends_at:'2026-08-27T11:00:00+08:00',capacity:8,bookings_count:1,booking_deadline:'2026-08-27T09:00:00+08:00',mode:'single',recurring_batch_key:'',status:'published',completed_at:null,cancelled_at:null,cancellation_reason:'',course_description:'呼吸与流动',course_cover:'',course_difficulty:'beginner',trainer_avatar:'',viewer_booking_id:'91',viewer_booking_status:'booked',booking_availability:'already_booked',can_book:false}
const booking:CourseBooking={id:'91',company_id:'2',status:'booked',booked_at:'2026-08-20T10:00:00+08:00',student:{id:'31',name:'周同学',home_store_id:'4'},schedule:{...schedule},hold_type:'count',hold_value:1,hold_status:'held',cancelled_at:null,cancellation_reason:'',attendance:null}
const present:Attendance={id:'101',booking_id:'91',schedule_id:'81',student_id:'31',student_name:'周同学',status:'present',checked_in_at:'2026-08-27T09:55:00+08:00',operated_by_id:'9',deduction_type:'count',deduction_value:1,deducted_at:'2026-08-27T09:55:00+08:00'}
const consumed:CourseBooking={...booking,hold_status:'consumed',attendance:{...present,class_record_id:null,feedback_id:null}}

function activate(role:UserRole='student'){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia)
  auth.token='token';auth.user={id:'9',mobile:'13800000000',name:'周同学',avatar:'',role,company_id:role==='super_admin'?null:'2',primary_store_id:role==='student'?'4':null,status:'active'}
  return pinia
}
async function routerAt(path='/student/bookings/91/check-in'){
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/bookings',component:BookingList},{path:'/student/bookings/:id/check-in',component:CheckIn}]})
  await router.push(path);await router.isReady();return router
}
function mountCheckIn(pinia:ReturnType<typeof activate>,router:Awaited<ReturnType<typeof routerAt>>){return mount(CheckIn,{global:{plugins:[pinia,router],stubs:{LoadingSpinner:true}}})}

describe('F-STUDENT-03 self check-in',()=>{
  beforeEach(()=>{
    vi.useFakeTimers();vi.setSystemTime(new Date('2026-08-27T09:40:00+08:00'));vi.clearAllMocks()
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...booking}]);vi.mocked(bookingApi.checkIn).mockResolvedValue({...present})
  })
  afterEach(()=>vi.useRealTimers())

  it('shows the S04 affordance only from 30 minutes before start until before end',async()=>{
    const pinia=activate(),router=await routerAt('/student/bookings')
    vi.setSystemTime(new Date('2026-08-27T09:29:59+08:00'));const early=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:{template:'<a><slot /></a>'},LoadingSpinner:true}}});await flushPromises();expect(early.text()).toContain('签到尚未开放');expect(early.text()).not.toContain('自助签到');early.unmount()
    vi.setSystemTime(new Date('2026-08-27T09:30:00+08:00'));const open=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:{template:'<a><slot /></a>'},LoadingSpinner:true}}});await flushPromises();expect(open.text()).toContain('自助签到');open.unmount()
    vi.setSystemTime(new Date('2026-08-27T10:30:00+08:00'));const running=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:{template:'<a><slot /></a>'},LoadingSpinner:true}}});await flushPromises();expect(running.text()).toContain('自助签到');running.unmount()
    vi.setSystemTime(new Date('2026-08-27T11:00:00+08:00'));const ended=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:{template:'<a><slot /></a>'},LoadingSpinner:true}}});await flushPromises();await ended.findAll('button').find(button=>button.text()==='历史记录')!.trigger('click');expect(ended.text()).toContain('签到时间已结束');expect(ended.text()).not.toContain('自助签到');ended.unmount()
  })

  it.each<UserRole>(['super_admin','company_admin','store_manager','trainer'])('blocks direct %s mounts and function calls with zero requests',async role=>{
    const pinia=activate(role),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await (wrapper.vm as unknown as {load:()=>Promise<boolean>;checkIn:()=>Promise<void>}).load();await (wrapper.vm as unknown as {checkIn:()=>Promise<void>}).checkIn()
    expect(bookingApi.getMyBookings).not.toHaveBeenCalled();expect(bookingApi.checkIn).not.toHaveBeenCalled();expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('仅学员账号可使用')
  })

  it.each(['/student/bookings/0/check-in','/student/bookings/-1/check-in','/student/bookings/1.5/check-in','/student/bookings/abc/check-in'])('rejects invalid route %s locally with zero requests',async path=>{
    const pinia=activate(),router=await routerAt(path),wrapper=mountCheckIn(pinia,router);await flushPromises();expect(bookingApi.getMyBookings).not.toHaveBeenCalled();expect(wrapper.text()).toContain('预约编号无效');expect(wrapper.text()).not.toContain('重试加载')
  })

  it('discards A reads when route reuse switches to B',async()=>{
    let resolveA!:(value:CourseBooking[])=>void;vi.mocked(bookingApi.getMyBookings).mockImplementationOnce(()=>new Promise(resolve=>{resolveA=resolve})).mockResolvedValueOnce([{...booking,id:'92',schedule:{...schedule,id:'82',course_name:'B课程'}}])
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await router.push('/student/bookings/92/check-in');await flushPromises();resolveA([{...booking}]);await flushPromises();expect(wrapper.text()).toContain('B课程');expect(wrapper.text()).not.toContain('流瑜伽长课程名称')
  })

  it('re-reads the own Booking before writing and blocks changed facts',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([{...booking,status:'cancelled',cancelled_at:'2026-08-27T09:35:00+08:00',cancellation_reason:'本人取消',hold_status:'released'}])
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='确认签到')!.trigger('click');await flushPromises();expect(bookingApi.checkIn).not.toHaveBeenCalled();expect(wrapper.text()).toContain('预约事实已变化')
  })

  it('converges an existing legal Attendance with zero POST and zero success toast',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([consumed])
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await (wrapper.vm as unknown as {checkIn:()=>Promise<void>}).checkIn();expect(bookingApi.checkIn).not.toHaveBeenCalled();expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('出勤');expect(wrapper.text()).toContain('已核销 1 次')
  })

  it('validates a held to consumed present response and synchronizes the same Booking',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([consumed])
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='确认签到')!.trigger('click');await flushPromises()
    expect(bookingApi.checkIn).toHaveBeenCalledWith('91');expect(showToast).toHaveBeenCalledTimes(1);expect(wrapper.text()).toContain('出勤');expect(wrapper.text()).toContain('已核销 1 次');expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(3)
  })

  it('single-flights concurrent confirmations for the same route identity',async()=>{
    let resolvePost!:(value:Attendance)=>void;vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([consumed]);vi.mocked(bookingApi.checkIn).mockImplementationOnce(()=>new Promise(resolve=>{resolvePost=resolve}))
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();const vm=wrapper.vm as unknown as{checkIn:()=>Promise<void>};const first=vm.checkIn(),second=vm.checkIn();await flushPromises();expect(bookingApi.checkIn).toHaveBeenCalledTimes(1);resolvePost(present);await Promise.all([first,second]);expect(showToast).toHaveBeenCalledTimes(1)
  })

  it('accepts a server-decided late result with an exact stored-value deduction',async()=>{
    const held={...booking,hold_type:'stored_value' as const,hold_value:120},late={...present,status:'late' as const,checked_in_at:'2026-08-27T10:20:00+08:00',deduction_type:'stored_value' as const,deduction_value:120,deducted_at:'2026-08-27T10:20:00+08:00'},done={...held,hold_status:'consumed' as const,attendance:{...late,class_record_id:null,feedback_id:null}}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([held]).mockResolvedValueOnce([held]).mockResolvedValueOnce([done]);vi.mocked(bookingApi.checkIn).mockResolvedValueOnce(late)
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await (wrapper.vm as unknown as{checkIn:()=>Promise<void>}).checkIn();expect(wrapper.text()).toContain('迟到');expect(wrapper.text()).toContain('已核销 120 分')
  })

  it('accepts a no-entitlement result only as null zero null',async()=>{
    const none={...booking,hold_type:null,hold_value:0,hold_status:'none' as const},free={...present,deduction_type:null,deduction_value:0,deducted_at:null},done={...none,attendance:{...free,class_record_id:null,feedback_id:null}}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([none]).mockResolvedValueOnce([none]).mockResolvedValueOnce([done]);vi.mocked(bookingApi.checkIn).mockResolvedValueOnce(free)
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await (wrapper.vm as unknown as{checkIn:()=>Promise<void>}).checkIn();expect(wrapper.text()).toContain('本次无需核销')
  })

  it('does not let an A write response or finally overwrite route B',async()=>{
    const b={...booking,id:'92',schedule:{...schedule,id:'82',course_name:'B课程',viewer_booking_id:'92'}};let resolvePost!:(value:Attendance)=>void
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([b]);vi.mocked(bookingApi.checkIn).mockImplementationOnce(()=>new Promise(resolve=>{resolvePost=resolve}))
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();const pending=(wrapper.vm as unknown as{checkIn:()=>Promise<void>}).checkIn();await flushPromises();await router.push('/student/bookings/92/check-in');await flushPromises();resolvePost(present);await pending;await flushPromises();expect(wrapper.text()).toContain('B课程');expect(wrapper.text()).not.toContain('签到已确认');expect(showToast).not.toHaveBeenCalled()
  })

  it('keeps a valid 2xx result unsynchronized when GET returns a different Attendance',async()=>{
    const other={...consumed,attendance:{...consumed.attendance!,id:'102'}};vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([other])
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await (wrapper.vm as unknown as{checkIn:()=>Promise<void>}).checkIn();expect(wrapper.text()).toContain('签到已确认');expect(wrapper.text()).toContain('重试同步')
  })

  it('shows the same Attendance and deduction on S04 and removes cancellation',async()=>{
    vi.setSystemTime(new Date('2026-08-27T10:30:00+08:00'));vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([consumed]);const pinia=activate(),router=await routerAt('/student/bookings'),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:{template:'<a><slot /></a>'},LoadingSpinner:true}}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='历史记录')!.trigger('click');expect(wrapper.text()).toContain('已出勤');expect(wrapper.text()).toContain('权益已按出勤核销');expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(false);wrapper.unmount()
  })

  it('rejects malformed 2xx Attendance without success or technical values',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]);vi.mocked(bookingApi.checkIn).mockResolvedValueOnce({...present,status:'absent',operated_by_id:'technical-secret'})
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='确认签到')!.trigger('click');await flushPromises();expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('签到结果暂时无法确认');expect(wrapper.text()).not.toContain('absent');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('keeps verified Attendance when synchronization fails and retries only GET',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockRejectedValueOnce(new Error('sync-secret')).mockResolvedValueOnce([consumed])
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='确认签到')!.trigger('click');await flushPromises();expect(wrapper.text()).toContain('签到已确认');expect(wrapper.text()).toContain('重试同步');expect(wrapper.text()).toContain('出勤')
    await wrapper.findAll('button').find(button=>button.text()==='重试同步')!.trigger('click');await flushPromises();expect(bookingApi.checkIn).toHaveBeenCalledTimes(1);expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(4);expect(wrapper.text()).toContain('已核销 1 次')
  })

  it.each<UserRole>(['super_admin','company_admin','store_manager','trainer'])('blocks sync retry after auth changes from student to %s',async role=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockRejectedValueOnce(new Error('sync-secret'))
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await (wrapper.vm as unknown as{checkIn:()=>Promise<void>}).checkIn();expect(wrapper.text()).toContain('重试同步');const reads=vi.mocked(bookingApi.getMyBookings).mock.calls.length,writes=vi.mocked(bookingApi.checkIn).mock.calls.length;useAuthStore(pinia).user={...useAuthStore(pinia).user!,role};await (wrapper.vm as unknown as{retry:()=>Promise<void>}).retry();expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(reads);expect(bookingApi.checkIn).toHaveBeenCalledTimes(writes);expect(showToast).toHaveBeenCalledTimes(1)
  })

  it('recovers a lost POST response through GET without a second POST or success toast',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([consumed]);vi.mocked(bookingApi.checkIn).mockRejectedValueOnce({isAxiosError:true,request:{},message:'network-secret'})
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='确认签到')!.trigger('click');await flushPromises();expect(bookingApi.checkIn).toHaveBeenCalledTimes(1);expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('已同步签到事实');expect(wrapper.text()).toContain('出勤')
  })

  it.each([
    ['self_checkin_window_closed','当前不在自助签到时间窗内'],['booking_not_active','预约当前不能签到'],['schedule_not_attendable','场次当前不能签到'],['student_account_disabled','学员账号已停用'],['student_disabled','学员档案已停用'],['membership_balance_changed','会员权益余额已变化'],['attendance_requires_correction','已有签到事实需要由工作人员更正'],
  ])('maps stable code %s safely after authoritative reread',async(code,label)=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]);vi.mocked(bookingApi.checkIn).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code,message:'<b>technical-secret</b>'}}}})
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='确认签到')!.trigger('click');await flushPromises();expect(wrapper.text()).toContain(label);expect(wrapper.text()).not.toContain('technical-secret');expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(3)
  })

  it.each([
    ['booking_not_active',{...booking,status:'cancelled' as const,cancelled_at:'2026-08-27T09:45:00+08:00',cancellation_reason:'状态变化',hold_status:'released' as const},'预约当前不能签到'],
    ['schedule_not_attendable',{...booking,schedule:{...schedule,status:'cancelled' as const,cancelled_at:'2026-08-27T09:45:00+08:00',cancellation_reason:'场次取消'}},'场次当前不能签到'],
  ])('preserves stable %s while explaining an authoritative fact change',async(code,changed,label)=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([changed]);vi.mocked(bookingApi.checkIn).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code,message:'technical-secret'}}}})
    const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();await (wrapper.vm as unknown as{checkIn:()=>Promise<void>}).checkIn();expect(wrapper.text()).toContain(label);expect(wrapper.text()).toContain('预约事实已变化');expect(wrapper.text()).not.toContain('数据异常');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('reacts across the open and end boundaries and clears its lightweight clock',async()=>{
    vi.setSystemTime(new Date('2026-08-27T09:29:30+08:00'));const clearSpy=vi.spyOn(window,'clearInterval');const pinia=activate(),router=await routerAt(),wrapper=mountCheckIn(pinia,router);await flushPromises();expect(wrapper.text()).toContain('签到尚未开放');expect(wrapper.text()).not.toContain('确认签到');await vi.advanceTimersByTimeAsync(30_000);expect(wrapper.text()).toContain('确认签到');await vi.advanceTimersByTimeAsync(90*60*1000);expect(wrapper.text()).toContain('签到时间已结束');expect(wrapper.text()).not.toContain('确认签到');wrapper.unmount();expect(clearSpy).toHaveBeenCalled();clearSpy.mockRestore()
  })
})
