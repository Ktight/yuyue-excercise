import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { bookingApi, type CourseBooking } from '@/api/modules/courses'
import { studentFeedbacksApi, type StudentFeedback } from '@/api/modules/feedback'
import { classMediaApi, classRecordsApi, type ClassMedia, type ClassRecord } from '@/api/modules/training'
import { mediaApi } from '@/api/modules/media'
import PrivateImageUploader from '@/components/common/PrivateImageUploader.vue'
import { useAuthStore } from '@/stores/auth'
import RecordDetail from '@/views/student/RecordDetail.vue'
import RecordList from '@/views/student/RecordList.vue'

const toast = vi.fn()
vi.mock('vant', () => ({ showToast:(message:string)=>toast(message) }))
vi.mock('@/api/modules/courses', async (importOriginal) => {
  const actual=await importOriginal<typeof import('@/api/modules/courses')>()
  return {...actual,bookingApi:{...actual.bookingApi,getMyBookings:vi.fn()}}
})
vi.mock('@/api/modules/training', async (importOriginal) => {
  const actual=await importOriginal<typeof import('@/api/modules/training')>()
  return {...actual,classRecordsApi:{...actual.classRecordsApi,list:vi.fn(),get:vi.fn()},classMediaApi:{...actual.classMediaApi,list:vi.fn(),upload:vi.fn(),update:vi.fn(),remove:vi.fn()}}
})
vi.mock('@/api/modules/feedback', async (importOriginal) => {
  const actual=await importOriginal<typeof import('@/api/modules/feedback')>()
  return {...actual,studentFeedbacksApi:{...actual.studentFeedbacksApi,list:vi.fn(),create:vi.fn(),update:vi.fn()}}
})
vi.mock('@/api/modules/media', async (importOriginal) => {
  const actual=await importOriginal<typeof import('@/api/modules/media')>()
  return {...actual,mediaApi:{...actual.mediaApi,uploadImage:vi.fn(),getAccess:vi.fn(),discard:vi.fn()}}
})

const schedule={id:'81',company_id:'2',store_id:'4',store_name:'滨江店',room_id:'5',room_name:'一号教室',course_template_id:'6',course_name:'流瑜伽',category:'group' as const,trainer_id:'7',trainer_name:'林教练',starts_at:'2026-08-27T10:00:00+08:00',ends_at:'2026-08-27T11:00:00+08:00',capacity:8,bookings_count:1,booking_deadline:'2026-08-27T09:00:00+08:00',mode:'single' as const,recurring_batch_key:'',status:'completed' as const,completed_at:'2026-08-27T11:00:00+08:00',cancelled_at:null,cancellation_reason:'',course_description:'呼吸与流动',course_cover:'',course_difficulty:'beginner' as const,trainer_avatar:'',viewer_booking_id:'91',viewer_booking_status:'booked' as const,booking_availability:'started' as const,can_book:false}
const attendance={id:'101',booking_id:'91',schedule_id:'81',student_id:'31',student_name:'周同学',status:'present' as const,checked_in_at:'2026-08-27T10:02:00+08:00',operated_by_id:'7',deduction_type:'count' as const,deduction_value:1,deducted_at:'2026-08-27T10:02:00+08:00',class_record_id:'111',feedback_id:null as string|null}
const booking:CourseBooking={id:'91',company_id:'2',status:'booked',booked_at:'2026-08-26T12:00:00+08:00',student:{id:'31',name:'周同学',home_store_id:'4'},schedule,hold_type:'count',hold_value:1,hold_status:'consumed',cancelled_at:null,cancellation_reason:'',attendance}
const record:ClassRecord={id:'111',company_id:'2',attendance_id:'101',attendance_status:'present',schedule_id:'81',student_id:'31',student_name:'周同学',trainer_id:'7',trainer_name:'林教练',store_id:'4',store_name:'滨江店',plan_id:null,plan:null,source_template_id:null,class_date:'2026-08-27',theme:'核心稳定',session_number:3,pose_sequence:{warmup:[{name:'猫牛式',duration:3,notes:'',variations:'',assists:''}],main:[{name:'平板式',duration:3,notes:'保持呼吸',variations:'',assists:''}],cooldown:[]},trainer_notes:'呼吸稳定',homework:'每日练习',completion_rating:4,improvement_tags:['核心'],next_focus:'肩颈',status:'completed',media:[],created_at:'2026-08-27T10:00:00+08:00',updated_at:'2026-08-27T11:00:00+08:00'}
const feedback:StudentFeedback={id:'121',company_id:'2',class_record_id:'111',class_record:{id:'111',class_date:'2026-08-27',theme:'核心稳定',trainer_id:'7',trainer_name:'林教练'},student_id:'31',student:{id:'31',name:'周同学',mobile:'+8613800000000'},feeling:'moderate',improvement_note:'更稳定',comment:'节奏合适',photos:[],created_at:'2026-08-27T12:00:00+08:00',updated_at:'2026-08-27T12:00:00+08:00'}
const media:ClassMedia={id:'201',media_type:'image',original_filename:'练习.jpg',file_size:1024,caption:'平板式练习',annotations:null,sort_order:1,storage_state:'available',access_url:'/signed/original',thumbnail_access_url:'/signed/thumb',expires_at:'2026-08-28T00:04:00Z'}
const noEntitlementBooking:CourseBooking={...booking,hold_type:null,hold_value:0,hold_status:'none',attendance:{...attendance,deduction_type:null,deduction_value:0,deducted_at:null}}

function deferred<T>(){let resolve!:(value:T)=>void;const promise=new Promise<T>((done)=>{resolve=done});return{promise,resolve}}
function pinia(role='student') {const value=createPinia();setActivePinia(value);const auth=useAuthStore(value);auth.token='token';auth.user={id:'9',mobile:'+8613800000000',name:'周同学',avatar:'',role:role as any,company_id:'2',primary_store_id:'4',status:'active'};return value}
async function detailMount(path='/student/records/111',role='student'){
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/records/:id',component:RecordDetail}]})
  await router.push(path);await router.isReady()
  const markBound=vi.fn()
  const wrapper=mount(RecordDetail,{global:{plugins:[pinia(role),router],stubs:{PrivateImageUploader:{props:['modelValue'],emits:['update:modelValue','busy','invalid'],setup(_p,ctx){ctx.expose({markBound})},template:'<div data-testid="feedback-uploader"><button data-testid="photo" type="button" @click="$emit(\'update:modelValue\',[\'media:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\'])">图片</button></div>'}}}})
  await flushPromises();return{wrapper,router,markBound}
}

describe('F-STUDENT-04 records and one feedback',()=>{
  beforeEach(()=>{
    vi.clearAllMocks();toast.mockClear()
    vi.mocked(classRecordsApi.list).mockResolvedValue([record])
    vi.mocked(classRecordsApi.get).mockResolvedValue(record)
    vi.mocked(classMediaApi.list).mockResolvedValue([{...media,expires_at:new Date(Date.now()+4*60*1000).toISOString()}])
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([booking])
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([])
    vi.mocked(studentFeedbacksApi.create).mockResolvedValue(feedback)
    vi.mocked(studentFeedbacksApi.update).mockResolvedValue(feedback)
  })

  it.each(['super_admin','company_admin','store_manager','trainer'])('blocks %s from every S06/S07 API seam',async(role)=>{
    const list=mount(RecordList,{global:{plugins:[pinia(role)],stubs:{RouterLink:true}}});await flushPromises()
    const detail=await detailMount('/student/records/111',role)
    expect(classRecordsApi.list).not.toHaveBeenCalled();expect(classRecordsApi.get).not.toHaveBeenCalled();expect(bookingApi.getMyBookings).not.toHaveBeenCalled()
    expect(list.text()+detail.wrapper.text()).toContain('当前账号无法查看')
  })

  it('validates a real month and keeps the latest response when A and B finish out of order',async()=>{
    const a=deferred<ClassRecord[]>(),b=deferred<ClassRecord[]>()
    vi.mocked(classRecordsApi.list).mockResolvedValueOnce([record]).mockReturnValueOnce(a.promise).mockReturnValueOnce(b.promise)
    const wrapper=mount(RecordList,{global:{plugins:[pinia()],stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises()
    const input=wrapper.get('input[type="month"]');await input.setValue('2026-07');await input.setValue('2026-08')
    b.resolve([{...record,id:'112',theme:'八月课程',class_date:'2026-08-28'}]);await flushPromises();a.resolve([{...record,id:'110',theme:'七月课程',class_date:'2026-07-28'}]);await flushPromises()
    expect(classRecordsApi.list).toHaveBeenLastCalledWith({status:'completed',ordering:'-class_date',date_from:'2026-08-01',date_to:'2026-08-31'})
    expect(wrapper.text()).toContain('八月课程');expect(wrapper.text()).not.toContain('七月课程')
    const exposed=wrapper.vm as unknown as {month:string;load:()=>Promise<void>};exposed.month='2026-13';await exposed.load();await flushPromises();expect(classRecordsApi.list).toHaveBeenCalledTimes(3);expect(wrapper.text()).toContain('请选择有效月份')
  })

  it('isolates malformed, duplicate and technical list rows and uses Chinese attendance text',async()=>{
    vi.mocked(classRecordsApi.list).mockResolvedValue([{...record,attendance_status:'late'},{...record,theme:'重复技术值'},{...record,id:'bad',theme:'technical-secret'}] as ClassRecord[])
    const wrapper=mount(RecordList,{global:{plugins:[pinia()],stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises()
    expect(wrapper.text()).toContain('迟到');expect(wrapper.text()).toContain('部分档案暂时无法显示');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('重复技术值')
  })

  it('uses own Booking attendance as the create truth and loads signed class media',async()=>{
    const {wrapper}=await detailMount()
    expect(bookingApi.getMyBookings).toHaveBeenCalledWith();expect(classRecordsApi.get).toHaveBeenCalledWith('111');expect(studentFeedbacksApi.list).toHaveBeenCalledWith({class_record_id:111});expect(classMediaApi.list).toHaveBeenCalledWith('111')
    expect(wrapper.text()).toContain('核心稳定');expect(wrapper.get('[data-testid="class-media-image"]').attributes('src')).toBe('/signed/thumb');expect(wrapper.text()).toContain('提交适中反馈')
  })

  it.each([
    ['create',null,[]],
    ['edit','121',[feedback]],
  ] as const)('accepts a no-entitlement completed Booking for %s of the same feedback',async(_mode,feedbackId,feedbacks)=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...noEntitlementBooking,attendance:{...noEntitlementBooking.attendance!,feedback_id:feedbackId}}])
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([...feedbacks])
    const {wrapper}=await detailMount();expect(wrapper.find('form').exists()).toBe(true)
    if(feedbackId===null){await wrapper.get('form').trigger('submit');await flushPromises();expect(studentFeedbacksApi.create).toHaveBeenCalledWith(expect.objectContaining({class_record_id:111}))}
    else{expect(wrapper.text()).toContain('可继续修改');expect(studentFeedbacksApi.create).not.toHaveBeenCalled()}
  })

  it.each([
    ['attendance booking mismatch',{attendance:{...attendance,booking_id:'999'}}],
    ['schedule company mismatch',{schedule:{...schedule,company_id:'999'}}],
    ['paid type mismatch',{attendance:{...attendance,deduction_type:'stored_value' as const}}],
    ['paid value mismatch',{attendance:{...attendance,deduction_value:2}}],
  ])('locks feedback writes when %s is returned',async(_label,change)=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...booking,...change} as CourseBooking])
    const {wrapper}=await detailMount();expect(wrapper.find('form').exists()).toBe(false);expect(wrapper.text()).toContain('反馈状态暂时无法确认');expect(studentFeedbacksApi.create).not.toHaveBeenCalled();expect(studentFeedbacksApi.update).not.toHaveBeenCalled()
  })

  it('isolates impossible calendar dates from both S06 and S07 normal facts',async()=>{
    const impossible={...record,class_date:'2026-02-30'}
    vi.mocked(classRecordsApi.list).mockResolvedValue([impossible]);const list=mount(RecordList,{global:{plugins:[pinia()],stubs:{RouterLink:true}}});await flushPromises();expect(list.text()).not.toContain('核心稳定');expect(list.text()).toContain('部分档案暂时无法显示')
    vi.mocked(classRecordsApi.get).mockResolvedValue(impossible);const {wrapper}=await detailMount();expect(wrapper.text()).not.toContain('核心稳定');expect(wrapper.find('form').exists()).toBe(false);expect(wrapper.text()).toContain('暂时无法确认')
  })

  it('rejects a non-positive record route before every read and write seam',async()=>{
    const {wrapper}=await detailMount('/student/records/0')
    expect(bookingApi.getMyBookings).not.toHaveBeenCalled();expect(classRecordsApi.get).not.toHaveBeenCalled();expect(studentFeedbacksApi.list).not.toHaveBeenCalled();expect(classMediaApi.list).not.toHaveBeenCalled();expect(wrapper.text()).toContain('缺少有效档案信息')
  })

  it('locks write when feedback facts are multiple or disagree with Booking',async()=>{
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([feedback,{...feedback,id:'122'}])
    const {wrapper}=await detailMount();expect(wrapper.find('form').exists()).toBe(false);expect(wrapper.text()).toContain('反馈状态暂时无法确认')
    expect(studentFeedbacksApi.create).not.toHaveBeenCalled()
  })

  it('preflights create, accepts exact body, validates 2xx, binds photos and converges to edit',async()=>{
    const photoFeedback={...feedback,photos:['media:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa']};vi.mocked(studentFeedbacksApi.create).mockResolvedValue(photoFeedback)
    const {wrapper,markBound}=await detailMount();await wrapper.get('[data-testid="photo"]').trigger('click');await wrapper.get('textarea').setValue('  更稳定  ');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(bookingApi.getMyBookings).toHaveBeenCalledTimes(2);expect(classRecordsApi.get).toHaveBeenCalledTimes(2);expect(studentFeedbacksApi.list).toHaveBeenCalledTimes(2)
    expect(studentFeedbacksApi.create).toHaveBeenCalledWith({class_record_id:111,feeling:'moderate',improvement_note:'更稳定',comment:'',photos:['media:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa']})
    expect(markBound).toHaveBeenCalledWith(photoFeedback.photos);expect(toast).toHaveBeenCalledWith('反馈已提交');expect(wrapper.text()).toContain('可继续修改')
  })

  it('updates only changed fields and sends no PATCH or success toast for zero changes',async()=>{
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...booking,attendance:{...attendance,feedback_id:'121'}}]);vi.mocked(studentFeedbacksApi.list).mockResolvedValue([feedback])
    const {wrapper}=await detailMount();await wrapper.get('form').trigger('submit');await flushPromises();expect(studentFeedbacksApi.update).not.toHaveBeenCalled();expect(toast).not.toHaveBeenCalled()
    const textareas=wrapper.findAll('textarea');await textareas[1]!.setValue(' 新说明 ');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(studentFeedbacksApi.update).toHaveBeenCalledWith('121',{comment:'新说明'})
  })

  it('rejects malformed 2xx without binding or reporting success',async()=>{
    vi.mocked(studentFeedbacksApi.create).mockResolvedValue({...feedback,student_id:'999'})
    const {wrapper,markBound}=await detailMount();await wrapper.get('form').trigger('submit');await flushPromises()
    expect(markBound).not.toHaveBeenCalled();expect(toast).not.toHaveBeenCalled();expect(wrapper.text()).toContain('保存结果暂时无法确认')
  })

  it('keeps feedback save single-flight even when submit is triggered twice',async()=>{
    const pending=deferred<StudentFeedback>();vi.mocked(studentFeedbacksApi.create).mockReturnValue(pending.promise)
    const {wrapper}=await detailMount();const form=wrapper.get('form');void form.trigger('submit');void form.trigger('submit');await flushPromises()
    expect(studentFeedbacksApi.create).toHaveBeenCalledTimes(1);pending.resolve(feedback);await flushPromises();expect(toast).toHaveBeenCalledTimes(1)
  })

  it('converges student_feedback_exists to the same existing feedback without a second create',async()=>{
    vi.mocked(studentFeedbacksApi.create).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'student_feedback_exists',message:'technical-secret'}}}})
    vi.mocked(bookingApi.getMyBookings).mockResolvedValueOnce([booking]).mockResolvedValueOnce([booking]).mockResolvedValueOnce([{...booking,attendance:{...attendance,feedback_id:'121'}}])
    vi.mocked(studentFeedbacksApi.list).mockResolvedValueOnce([]).mockResolvedValueOnce([]).mockResolvedValueOnce([feedback])
    const {wrapper}=await detailMount();await wrapper.get('form').trigger('submit');await flushPromises()
    expect(studentFeedbacksApi.create).toHaveBeenCalledTimes(1);expect(wrapper.text()).toContain('已找到这节课的原反馈');expect(wrapper.text()).not.toContain('technical-secret')
    await wrapper.get('form').trigger('submit');await flushPromises();expect(studentFeedbacksApi.create).toHaveBeenCalledTimes(1)
  })

  it('clears A facts on route reuse and ignores late A completion',async()=>{
    const lateA=deferred<ClassRecord>(),recordB={...record,id:'222',attendance_id:'202',schedule_id:'82',theme:'B课程'}
    vi.mocked(classRecordsApi.get).mockReturnValueOnce(lateA.promise).mockResolvedValueOnce(recordB)
    vi.mocked(bookingApi.getMyBookings).mockResolvedValue([{...booking,id:'92',schedule:{...schedule,id:'82'},attendance:{...attendance,id:'202',booking_id:'92',schedule_id:'82',class_record_id:'222'}}])
    const {wrapper,router}=await detailMount();await router.push('/student/records/222');await flushPromises();expect(wrapper.text()).toContain('B课程');lateA.resolve(record);await flushPromises();expect(wrapper.text()).toContain('B课程');expect(wrapper.text()).not.toContain('核心稳定')
  })

  it('isolates invalid media, retries one failed item and never exposes media writes',async()=>{
    const validExpiry=new Date(Date.now()+4*60*1000).toISOString()
    vi.mocked(classMediaApi.list).mockResolvedValueOnce([{...media,expires_at:validExpiry},{...media,id:'202',expires_at:validExpiry,storage_state:'pending_delete'},{...media,id:'203',expires_at:validExpiry,file_size:10*1024*1024+1}]).mockResolvedValueOnce([{...media,expires_at:validExpiry,access_url:'/signed/new',thumbnail_access_url:'/signed/new-thumb'}])
    const {wrapper}=await detailMount();expect(wrapper.text()).toContain('部分课时媒体暂时无法显示');expect(wrapper.text()).not.toContain('pending_delete')
    await wrapper.get('[data-testid="class-media-image"]').trigger('error');await flushPromises();expect(wrapper.text()).toContain('这项媒体暂时无法显示');await wrapper.get('[data-testid="media-retry"]').trigger('click');await flushPromises();expect(classMediaApi.list).toHaveBeenCalledTimes(2);expect(wrapper.get('[data-testid="class-media-image"]').attributes('src')).toBe('/signed/new-thumb')
    expect(classMediaApi.upload).not.toHaveBeenCalled();expect(classMediaApi.update).not.toHaveBeenCalled();expect(classMediaApi.remove).not.toHaveBeenCalled()
  })

  it('refreshes short-lived class media before its signed address expires',async()=>{
    vi.useFakeTimers();vi.setSystemTime(new Date('2026-08-28T00:00:00Z'))
    try{
      vi.mocked(classMediaApi.list).mockResolvedValueOnce([{...media,expires_at:'2026-08-28T00:00:20Z'}]).mockResolvedValue([{...media,expires_at:'2026-08-28T00:04:00Z'}])
      await detailMount();expect(classMediaApi.list).toHaveBeenCalledTimes(1);expect(vi.getTimerCount()).toBeGreaterThan(0);await vi.advanceTimersByTimeAsync(6_000);await flushPromises();expect(classMediaApi.list).toHaveBeenCalledTimes(2)
    }finally{vi.useRealTimers()}
  })

  it.each([
    ['expired','2026-08-27T23:59:59Z'],
    ['too long','2026-08-28T00:30:00Z'],
  ])('keeps %s signed media out of DOM and performs one bounded authoritative recovery',async(_label,expiresAt)=>{
    vi.useFakeTimers();vi.setSystemTime(new Date('2026-08-28T00:00:00Z'))
    try{
      vi.mocked(classMediaApi.list).mockResolvedValueOnce([{...media,expires_at:expiresAt,thumbnail_access_url:'/unsafe-stale'}]).mockResolvedValueOnce([{...media,expires_at:'2026-08-28T00:04:00Z',thumbnail_access_url:'/signed/recovered'}])
      const mounted=await detailMount();expect(mounted.wrapper.text()).toContain('媒体地址暂时无法确认');expect(mounted.wrapper.html()).not.toContain('/unsafe-stale');expect(classMediaApi.list).toHaveBeenCalledTimes(1)
      await vi.advanceTimersByTimeAsync(999);expect(classMediaApi.list).toHaveBeenCalledTimes(1);await vi.advanceTimersByTimeAsync(1);await flushPromises();expect(classMediaApi.list).toHaveBeenCalledTimes(2);expect(mounted.wrapper.get('[data-testid="class-media-image"]').attributes('src')).toBe('/signed/recovered')
      await vi.advanceTimersByTimeAsync(1_000);expect(classMediaApi.list).toHaveBeenCalledTimes(2);mounted.wrapper.unmount()
    }finally{vi.useRealTimers()}
  })

  it('reports a failed private upload to the feedback form without changing upload semantics',async()=>{
    Object.defineProperty(URL,'createObjectURL',{value:vi.fn(()=>'/blob'),configurable:true});Object.defineProperty(URL,'revokeObjectURL',{value:vi.fn(),configurable:true})
    vi.mocked(mediaApi.uploadImage).mockRejectedValue(new Error('storage failure'))
    const wrapper=mount(PrivateImageUploader,{props:{modelValue:[],purpose:'student_feedback',maxCount:9}})
    const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['x'],'failed.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises()
    expect(wrapper.emitted('invalid')?.at(-1)).toEqual([true]);expect(wrapper.text()).toContain('上传失败')
  })
})
