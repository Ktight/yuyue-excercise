import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import type { UserRole } from '@/api/modules/auth'
import { bookingApi, schedulesApi, type CourseBooking, type CourseSchedule } from '@/api/modules/courses'
import { useAuthStore } from '@/stores/auth'
import BookingList from '@/views/student/BookingList.vue'
import CourseDetail from '@/views/student/CourseDetail.vue'
import { showConfirmDialog, showToast } from 'vant'

vi.mock('@/api/modules/courses', async importOriginal => {
  const actual = await importOriginal<typeof import('@/api/modules/courses')>()
  return {
    ...actual,
    schedulesApi: { ...actual.schedulesApi, getDetail: vi.fn() },
    bookingApi: { ...actual.bookingApi, getMyBookings: vi.fn(), cancel: vi.fn(), book: vi.fn() },
  }
})
vi.mock('vant', async importOriginal => {
  const actual = await importOriginal<typeof import('vant')>()
  return { ...actual, showConfirmDialog: vi.fn(), showToast: vi.fn() }
})

const schedule: CourseSchedule = {
  id:'81',company_id:'2',store_id:'4',store_name:'滨江店',room_id:'5',room_name:'一号教室',
  course_template_id:'6',course_name:'超长课程名称·流瑜伽基础与呼吸练习',category:'group',trainer_id:'7',trainer_name:'林教练',
  starts_at:'2099-08-28T10:00:00+08:00',ends_at:'2099-08-28T11:00:00+08:00',capacity:8,bookings_count:2,
  booking_deadline:'2099-08-28T09:00:00+08:00',mode:'single',recurring_batch_key:'',status:'published',
  completed_at:null,cancelled_at:null,cancellation_reason:'',course_description:'呼吸与流动',course_cover:'',course_difficulty:'beginner',
  trainer_avatar:'',viewer_booking_id:'91',viewer_booking_status:'booked',booking_availability:'already_booked',can_book:false,
}
const booking: CourseBooking = {
  id:'91',company_id:'2',status:'booked',booked_at:'2026-08-27T10:00:00+08:00',student:{id:'31',name:'周同学',home_store_id:'4'},
  schedule:{...schedule},hold_type:'count',hold_value:1,hold_status:'held',cancelled_at:null,cancellation_reason:'',attendance:null,
}
const cancelled: CourseBooking = {
  ...booking,status:'cancelled',cancelled_at:'2026-08-27T12:00:00+08:00',cancellation_reason:'学员本人取消',hold_status:'released',
  schedule:{...schedule,bookings_count:1,viewer_booking_status:'cancelled',booking_availability:'open',can_book:true},
}

function activate(role:UserRole='student'){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia)
  auth.token='token';auth.user={id:'9',mobile:'13800000000',name:'测试用户',avatar:'',role,company_id:role==='super_admin'?null:'2',primary_store_id:role==='student'?'4':null,status:'active'}
  return pinia
}
async function routerAt(path='/student/bookings'){
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/bookings',component:BookingList},{path:'/student/courses/:id',component:CourseDetail}]})
  await router.push(path);await router.isReady();return router
}

describe('F-STUDENT-02 personal Booking cancellation',()=>{
  beforeEach(()=>{
    vi.clearAllMocks();vi.mocked(showConfirmDialog).mockResolvedValue(undefined);vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...booking}]);vi.mocked(bookingApi.cancel).mockResolvedValue({...cancelled});vi.mocked(schedulesApi.getDetail).mockResolvedValue({...schedule})
  })

  it('confirms the exact Booking, validates held to released, migrates locally, and preserves success when refresh fails',async()=>{
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([{...booking}]).mockRejectedValueOnce(new Error('refresh-secret'))
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    const confirmation=vi.mocked(showConfirmDialog).mock.calls[0][0]
    expect(confirmation.message).toContain('超长课程名称·流瑜伽基础与呼吸练习')
    expect(confirmation.message).toContain('2099')
    expect(confirmation.message).toContain('仅取消本人预约')
    expect(confirmation.message).toContain('整个场次保持不变')
    expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(3)
    expect(bookingApi.cancel).toHaveBeenCalledWith('91','学员本人取消')
    expect(wrapper.text()).toContain('预约已取消')
    expect(wrapper.text()).toContain('权益预占已释放')
    expect(wrapper.text()).toContain('取消已确认，最新列表刷新失败')
    expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(false)
    expect(wrapper.text()).not.toContain('refresh-secret')
  })

  it('offers S03 cancellation only after viewer_booking_id resolves to the same own Booking and posts that Booking id',async()=>{
    const pinia=activate(),router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    expect(bookingApi.getMyBookings).toHaveBeenCalledWith()
    expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(true)
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([{...booking}]).mockResolvedValueOnce([{...cancelled}])
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).toHaveBeenCalledWith('91','学员本人取消')
    expect(bookingApi.cancel).not.toHaveBeenCalledWith('81',expect.anything())
    expect(wrapper.text()).toContain('你已取消本人预约')
    expect(wrapper.text()).toContain('权益预占已释放')
    expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(false)
  })

  it('discards an A viewer Booking read after S03 route reuse switches to B',async()=>{
    const pinia=activate();let resolveA!:(value:CourseBooking[])=>void
    vi.mocked(bookingApi.getMyBookings).mockImplementationOnce(()=>new Promise(resolve=>{resolveA=resolve}))
    const router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule,id:'82',course_name:'B场次',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'open',can_book:true})
    await router.push('/student/courses/82');await flushPromises();resolveA([{...booking}]);await flushPromises()
    expect(wrapper.text()).toContain('B场次')
    expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(false)
    expect(bookingApi.cancel).not.toHaveBeenCalled()
  })

  it.each<UserRole>(['super_admin','company_admin','store_manager','trainer'])('blocks direct %s cancellation mounts and function calls',async role=>{
    const pinia=activate(role),router=await routerAt(),list=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}}),detail=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    await (list.vm as unknown as {cancel:(item:CourseBooking)=>Promise<void>}).cancel(booking)
    expect(bookingApi.getMyBookings).not.toHaveBeenCalled();expect(schedulesApi.getDetail).not.toHaveBeenCalled();expect(showConfirmDialog).not.toHaveBeenCalled();expect(bookingApi.cancel).not.toHaveBeenCalled()
    expect(list.text()+detail.text()).toContain('仅学员账号可查看')
  })

  it('deduplicates S04 Booking ids and distinguishes partial, all-invalid, and genuine empty responses',async()=>{
    const pinia=activate(),router=await routerAt()
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking,{...booking},{...booking,id:'92',company_id:'foreign'}])
    const partial=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    expect(partial.findAll('.course-card')).toHaveLength(1);expect(partial.text()).toContain('部分预约数据异常或重复，已隐藏')
    partial.unmount();vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([{...booking,company_id:'foreign'}])
    const invalid=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    expect(invalid.text()).toContain('预约数据暂时无法确认');expect(invalid.text()).not.toContain('暂无待上课预约')
    invalid.unmount();vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([])
    const empty=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    expect(empty.text()).toContain('暂无待上课预约');expect(empty.text()).not.toContain('预约数据暂时无法确认')
  })

  it('locks a target before confirmation and rejection performs no write or toast',async()=>{
    const second={...booking,id:'92',schedule:{...schedule,id:'82',course_name:'第二场课',viewer_booking_id:'92'}}
    let rejectConfirm!:(reason?:unknown)=>void
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking,second]);vi.mocked(showConfirmDialog).mockImplementationOnce(()=>new Promise((_resolve,reject)=>{rejectConfirm=reject}))
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    const vm=wrapper.vm as unknown as {items:CourseBooking[];cancel:(item:CourseBooking)=>Promise<void>}
    const first=vm.cancel(vm.items[0]);await flushPromises();await vm.cancel(vm.items[1]);expect(showConfirmDialog).toHaveBeenCalledTimes(1);expect(bookingApi.cancel).not.toHaveBeenCalled()
    rejectConfirm(new Error('user-cancelled'));await first;await flushPromises();expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(1);expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('取消本人预约')
  })

  it('re-reads the target and sends zero POST when attendance or hold facts changed',async()=>{
    const attendance={id:'101',booking_id:'91',schedule_id:'81',student_id:'31',student_name:'周同学',status:'present' as const,checked_in_at:'2099-08-28T10:01:00+08:00',operated_by_id:'7',deduction_type:'count' as const,deduction_value:1,deducted_at:'2099-08-28T10:01:00+08:00',class_record_id:null,feedback_id:null}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([{...booking,hold_status:'consumed',attendance}])
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).not.toHaveBeenCalled();expect(wrapper.text()).toContain('预约事实已变化');expect(wrapper.text()).toContain('已出勤');expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(false)
  })

  it('rejects malformed cancellation 2xx responses without toast or local migration',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking])
    vi.mocked(bookingApi.cancel).mockResolvedValueOnce({...cancelled,schedule:{...cancelled.schedule,status:'cancelled',cancelled_at:'2026-08-27T12:00:00+08:00'}})
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('取消结果暂时无法确认');expect(wrapper.text()).toContain('已预占 1 次');expect(wrapper.text()).not.toContain('权益预占已释放')
  })

  it('accepts none to none without inventing a refund or balance',async()=>{
    const noHold={...booking,hold_type:null,hold_value:0,hold_status:'none' as const},cancelledNoHold={...cancelled,hold_type:null,hold_value:0,hold_status:'none' as const}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([noHold]).mockResolvedValueOnce([noHold]).mockResolvedValueOnce([cancelledNoHold]);vi.mocked(bookingApi.cancel).mockResolvedValueOnce(cancelledNoHold)
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('本次无需预占');expect(wrapper.text()).not.toContain('退款');expect(wrapper.text()).not.toContain('充值');expect(wrapper.text()).not.toContain('余额')
  })

  it('converges an already-cancelled preflight with zero second POST and zero success toast',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([cancelled])
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).not.toHaveBeenCalled();expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('已是取消状态');expect(wrapper.text()).toContain('权益预占已释放')
  })

  it.each([
    ['booking_has_attendance','该预约已有签到记录，不能取消'],
    ['booking_not_cancellable','课程已经开始，不能取消预约'],
  ])('maps stable cancellation conflict %s and re-reads authoritative own facts',async(code,label)=>{
    const started={...booking,schedule:{...schedule,starts_at:'2020-08-28T10:00:00+08:00',ends_at:'2020-08-28T11:00:00+08:00',booking_availability:'started' as const,can_book:false}}
    const attendance={id:'101',booking_id:'91',schedule_id:'81',student_id:'31',student_name:'周同学',status:'present' as const,checked_in_at:'2099-08-28T10:01:00+08:00',operated_by_id:'7',deduction_type:'count' as const,deduction_value:1,deducted_at:'2099-08-28T10:01:00+08:00',class_record_id:null,feedback_id:null}
    const latest=code==='booking_has_attendance'?{...booking,hold_status:'consumed' as const,attendance}:started
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([latest]);vi.mocked(bookingApi.cancel).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code,message:'technical-secret'}}}})
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(3);expect(wrapper.text()).toContain(label);expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(false)
  })

  it('converges a 404 by removing the missing Booking without reporting a second success',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([])
    vi.mocked(bookingApi.cancel).mockRejectedValueOnce({isAxiosError:true,response:{status:404,data:{error:{code:'not_found',message:'technical-secret'}}}})
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(3);expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('已不在本人列表中');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.findAll('.course-card')).toHaveLength(0)
  })

  it('keeps the original Booking and offers retry after a network cancellation failure',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking])
    vi.mocked(bookingApi.cancel).mockRejectedValueOnce({isAxiosError:true,request:{},message:'network-technical-secret'})
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('无法连接服务器');expect(wrapper.text()).not.toContain('network-technical-secret');expect(wrapper.text()).toContain('已预占 1 次');expect(wrapper.findAll('button').some(button=>button.text()==='重试')).toBe(true);expect(showToast).not.toHaveBeenCalled()
    vi.mocked(showConfirmDialog).mockRejectedValueOnce(new Error('user-cancelled'));await wrapper.findAll('button').find(button=>button.text()==='重试')!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).toHaveBeenCalledTimes(1);expect(wrapper.text()).toContain('无法连接服务器');expect(wrapper.findAll('button').some(button=>button.text()==='重试')).toBe(true)
  })

  it('ignores a late S03 cancellation response after route reuse and never clears B state',async()=>{
    let resolveCancel!:(value:CourseBooking)=>void
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([booking]);vi.mocked(bookingApi.cancel).mockImplementationOnce(()=>new Promise(resolve=>{resolveCancel=resolve}))
    const pinia=activate(),router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises();const action=wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...schedule,id:'82',course_name:'B场次',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'open',can_book:true});await router.push('/student/courses/82');await flushPromises();resolveCancel(cancelled);await action;await flushPromises()
    expect(wrapper.text()).toContain('B场次');expect(wrapper.text()).not.toContain('你已取消本人预约');expect(showToast).not.toHaveBeenCalled()
  })

  it('keeps the same Booking id across cancel and the existing restore path',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([cancelled])
    const pinia=activate(),router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises();await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).toHaveBeenCalledWith('91','学员本人取消')
    vi.mocked(schedulesApi.getDetail).mockResolvedValueOnce({...cancelled.schedule});vi.mocked(bookingApi.book).mockResolvedValueOnce({...booking,schedule:{...schedule}})
    await (wrapper.vm as unknown as {book:()=>Promise<void>}).book();await flushPromises()
    expect(bookingApi.book).toHaveBeenCalledWith('81');expect(router.currentRoute.value.fullPath).toBe('/student/bookings?booked=91')
  })

  it('hides impossible cancelled Bookings with attendance or held and consumed reservations',async()=>{
    const attendance={id:'101',booking_id:'91',schedule_id:'81',student_id:'31',student_name:'周同学',status:'present' as const,checked_in_at:'2099-08-28T10:01:00+08:00',operated_by_id:'7',deduction_type:'count' as const,deduction_value:1,deducted_at:'2099-08-28T10:01:00+08:00',class_record_id:null,feedback_id:null}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([
      {...cancelled,attendance},
      {...cancelled,id:'92',hold_status:'held'},
      {...cancelled,id:'93',hold_status:'consumed'},
    ])
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    expect(wrapper.findAll('.course-card')).toHaveLength(0);expect(wrapper.text()).toContain('预约数据暂时无法确认');expect(wrapper.text()).not.toContain('暂无待上课预约')
  })

  it('keeps the last legal S04 Booking when a conflict reread contains an invalid target',async()=>{
    const impossible={...cancelled,hold_status:'held' as const}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([impossible])
    vi.mocked(bookingApi.cancel).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code:'booking_not_cancellable'}}}})
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(wrapper.findAll('.course-card')).toHaveLength(1);expect(wrapper.text()).toContain('最新预约状态暂时无法确认');expect(wrapper.text()).toContain('已预占 1 次');expect(wrapper.text()).not.toContain('已不在本人列表中')
  })

  it('invalidates an S03 confirmation lock when the same route reloads',async()=>{
    let resolveConfirm!:()=>void
    vi.mocked(showConfirmDialog).mockImplementationOnce(()=>new Promise(resolve=>{resolveConfirm=()=>resolve(undefined)}))
    const pinia=activate(),router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    const action=wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    await (wrapper.vm as unknown as {load:()=>Promise<boolean>}).load();await flushPromises();resolveConfirm();await action;await flushPromises()
    expect(bookingApi.cancel).not.toHaveBeenCalled();expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(true);expect(wrapper.text()).not.toContain('取消中…')
  })

  it('invalidates an S03 request lock on same-route reload without letting the old finally clear later work',async()=>{
    let resolveCancel!:(value:CourseBooking)=>void
    vi.mocked(bookingApi.cancel).mockImplementationOnce(()=>new Promise(resolve=>{resolveCancel=resolve}))
    const pinia=activate(),router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    const action=wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    await (wrapper.vm as unknown as {load:()=>Promise<boolean>}).load();await flushPromises()
    let rejectSecond!:(reason?:unknown)=>void;vi.mocked(showConfirmDialog).mockImplementationOnce(()=>new Promise((_resolve,reject)=>{rejectSecond=reject}))
    const second=wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises();resolveCancel(cancelled);await action;await flushPromises()
    expect(showToast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('取消中…')
    rejectSecond(new Error('user-cancelled'));await second;await flushPromises();expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(true)
  })

  it('keeps the verified S04 cancelled result when its refresh contains only an invalid target',async()=>{
    const impossible={...cancelled,hold_status:'consumed' as const}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([impossible])
    const pinia=activate(),router=await routerAt(),wrapper=mount(BookingList,{global:{plugins:[pinia,router],stubs:{RouterLink:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('预约已取消');expect(wrapper.text()).toContain('权益预占已释放');expect(wrapper.text()).toContain('取消已确认，最新列表刷新失败');expect(wrapper.findAll('button').some(button=>button.text()==='取消本人预约')).toBe(false)
  })

  it('retries only S03 synchronization after a confirmed cancellation refresh rejects an invalid target',async()=>{
    const impossible={...cancelled,hold_status:'held' as const}
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([impossible]).mockResolvedValueOnce([cancelled])
    const pinia=activate(),router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('取消已确认');expect(wrapper.text()).toContain('权益预占已释放')
    const retry=wrapper.findAll('button').find(button=>button.text()==='重试同步预约');expect(retry).toBeTruthy();await retry!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).toHaveBeenCalledTimes(1);expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(4);expect(wrapper.text()).not.toContain('最新预约刷新失败')
  })

  it('restores the pre-dialog S03 cancellation error when retry confirmation is rejected',async()=>{
    vi.mocked(bookingApi.cancel).mockRejectedValueOnce({isAxiosError:true,request:{},message:'network-secret'})
    const pinia=activate(),router=await routerAt('/student/courses/81'),wrapper=mount(CourseDetail,{global:{plugins:[pinia,router],stubs:{PrivateMediaImage:true}}});await flushPromises()
    await wrapper.findAll('button').find(button=>button.text()==='取消本人预约')!.trigger('click');await flushPromises();expect(wrapper.text()).toContain('无法连接服务器')
    vi.mocked(showConfirmDialog).mockRejectedValueOnce(new Error('user-cancelled'))
    await wrapper.findAll('button').find(button=>button.text()==='重试取消')!.trigger('click');await flushPromises()
    expect(bookingApi.cancel).toHaveBeenCalledTimes(1);expect(wrapper.text()).toContain('无法连接服务器');expect(wrapper.findAll('button').some(button=>button.text()==='重试取消')).toBe(true)
  })
})
