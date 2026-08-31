import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { attendanceApi } from '@/api/modules/attendance'
import { schedulesApi, type CourseSchedule } from '@/api/modules/courses'
import { studentsApi } from '@/api/modules/members'
import { classRecordsApi, classTemplatesApi, emptyPoseSequence, type ClassRecord } from '@/api/modules/training'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import { useAuthStore } from '@/stores/auth'
import RecordForm from '@/views/trainer/RecordForm.vue'
import RecordList from '@/views/trainer/RecordList.vue'

vi.mock('vant', async importOriginal => ({ ...(await importOriginal<typeof import('vant')>()), showToast:vi.fn() }))

const schedule:CourseSchedule = {
  id:'21',company_id:'1',store_id:'11',store_name:'主门店',room_id:'3',room_name:'一号教室',course_template_id:'5',course_name:'晨间瑜伽',category:'group',trainer_id:'7',trainer_name:'林教练',starts_at:'2026-01-01T01:00:00Z',ends_at:'2026-01-01T02:00:00Z',capacity:12,bookings_count:1,booking_deadline:null,mode:'single',recurring_batch_key:'',status:'published',completed_at:null,cancelled_at:null,cancellation_reason:'',course_description:'',course_cover:'',course_difficulty:'beginner',trainer_avatar:'',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'started',can_book:false,
}
const attendance = {id:'31',booking_id:'51',schedule_id:'21',student_id:'41',student_name:'小满',status:'present',checked_in_at:null,operated_by_id:'7',deduction_type:'count',deduction_value:1,deducted_at:null} as const
const record:ClassRecord = {id:'91',company_id:'1',attendance_id:'31',attendance_status:'present',schedule_id:'21',student_id:'41',student_name:'小满',trainer_id:'7',trainer_name:'林教练',store_id:'11',store_name:'主门店',plan_id:null,plan:null,source_template_id:null,class_date:'2026-08-27',theme:'核心稳定',session_number:1,pose_sequence:emptyPoseSequence(),trainer_notes:'',homework:'',completion_rating:null,improvement_tags:[],next_focus:'',status:'draft',media:[],created_at:'',updated_at:''}

function pinia(){const value=createPinia();setActivePinia(value);useAuthStore(value).user={id:'7',mobile:'13800000007',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active'};return value}
async function render(component:object,path:string,routes:{path:string;name?:string;component:object}[]){const router=createRouter({history:createMemoryHistory(),routes});await router.push(path);await router.isReady();const wrapper=mount(component,{global:{plugins:[pinia(),router]}});await flushPromises();return wrapper}

describe('F-TRAINER-04 hardening',()=>{
  beforeEach(()=>vi.restoreAllMocks())

  it('T11 excludes another trainer response and leaves an unknown status without a navigation link',async()=>{
    vi.spyOn(studentsApi,'getList').mockResolvedValue([]);vi.spyOn(schedulesApi,'getList').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([{...record,trainer_id:'88',theme:'他人隐私'},{...record,id:'92',status:'unexpected' as never,theme:'未知状态'}])
    const wrapper=await render(RecordList,'/trainer/records',[{path:'/trainer/records',component:RecordList},{path:'/trainer/records/:id/edit',component:{template:'<div/>'}},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    expect(wrapper.text()).not.toContain('他人隐私')
    expect(wrapper.text()).toContain('未知状态')
    expect(wrapper.find('a[href="/trainer/records/92"]').exists()).toBe(false)
  })

  it('T11 keeps schedule references usable when the student reference independently fails',async()=>{
    vi.spyOn(studentsApi,'getList').mockRejectedValue(new Error('technical-secret'))
    vi.spyOn(schedulesApi,'getList').mockResolvedValue([schedule]);vi.spyOn(classRecordsApi,'list').mockResolvedValue([record])
    const wrapper=await render(RecordList,'/trainer/records',[{path:'/trainer/records',component:RecordList},{path:'/trainer/records/:id/edit',component:{template:'<div/>'}},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('学员选项暂时无法读取')
    expect(wrapper.get('[data-testid="record-schedule-filter"]').text()).toContain('晨间瑜伽')
    expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('T12 rereads authoritative facts before create and sends no POST after trainer reassignment',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValueOnce(schedule).mockResolvedValueOnce({...schedule,trainer_id:'8'})
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([attendance] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const create=vi.spyOn(classRecordsApi,'create')
    const wrapper=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('晨间瑜伽')
    expect(wrapper.text()).toContain('小满')
    await wrapper.get('input[maxlength="200"]').setValue('保留输入')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(schedulesApi.getDetail).toHaveBeenCalledTimes(2)
    expect(create).not.toHaveBeenCalled()
    expect((wrapper.get('input[maxlength="200"]').element as HTMLInputElement).value).toBe('保留输入')
  })

  it('T12 edit rereads binding facts and PATCHes only the changed field',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record)
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([attendance] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([record])
    const update=vi.spyOn(classRecordsApi,'update').mockResolvedValue({...record,theme:'新主题'})
    const wrapper=await render(RecordForm,'/trainer/records/91/edit',[{path:'/trainer/records/:id/edit',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('新主题')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(update).toHaveBeenCalledWith('91',{theme:'新主题'})
  })

  it('T12 sends only the irreversible status change when completing an unchanged draft',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record);vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([attendance] as never);vi.spyOn(classRecordsApi,'list').mockResolvedValue([record])
    const update=vi.spyOn(classRecordsApi,'update').mockResolvedValue({...record,status:'completed'})
    const wrapper=await render(RecordForm,'/trainer/records/91/edit',[{path:'/trainer/records/:id/edit',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    await (wrapper.vm as unknown as {save:(status:'completed')=>Promise<void>}).save('completed');await flushPromises()
    expect(update).toHaveBeenCalledWith('91',{status:'completed'})
  })

  it('T12 includes a queued media file in dirty state until it is explicitly removed',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule);vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([attendance] as never);vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const wrapper=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    const input=wrapper.get('input[type="file"]'),file=new File(['a'],'queued.png',{type:'image/png'});Object.defineProperty(input.element,'files',{configurable:true,value:[file]});await input.trigger('change');await wrapper.vm.$nextTick()
    expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(true)
    await wrapper.findAll('button').find(button=>button.text()==='移除')!.trigger('click');await wrapper.vm.$nextTick()
    expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(false)
  })
})
