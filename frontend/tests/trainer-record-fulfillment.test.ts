import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { describe, expect, it, vi } from 'vitest'
import axios from 'axios'

import { attendanceApi } from '@/api/modules/attendance'
import { schedulesApi, type CourseSchedule } from '@/api/modules/courses'
import { studentsApi } from '@/api/modules/members'
import { classRecordsApi, classTemplatesApi, emptyPoseSequence, type ClassRecord } from '@/api/modules/training'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import { useAuthStore } from '@/stores/auth'
import BatchRecord from '@/views/trainer/BatchRecord.vue'
import RecordForm from '@/views/trainer/RecordForm.vue'
import RecordList from '@/views/trainer/RecordList.vue'

vi.mock('vant', async importOriginal => ({ ...(await importOriginal<typeof import('vant')>()), showToast: vi.fn() }))

const schedule = { id:'21', trainer_id:'7', trainer_name:'林教练', course_name:'晨间瑜伽', store_name:'主门店', starts_at:'2026-08-27T01:00:00Z', ends_at:'2026-08-27T02:00:00Z', status:'published' } as CourseSchedule
const record = { id:'91', attendance_id:'31', schedule_id:'21', student_id:'41', student_name:'小满', trainer_id:'7', trainer_name:'林教练', store_name:'主门店', class_date:'2026-08-27', theme:'核心稳定', status:'draft', plan_id:null, source_template_id:null, pose_sequence:emptyPoseSequence(), trainer_notes:'', homework:'', completion_rating:null, improvement_tags:[], next_focus:'', media:[] } as unknown as ClassRecord
const student = { id:'41', account:{id:'141',name:'小满',status:'active'}, primary_trainer:{id:'7',name:'林教练'}, status:'active' } as Awaited<ReturnType<typeof studentsApi.getList>>[number]

function pinia() {
  const value=createPinia();setActivePinia(value)
  useAuthStore(value).user={id:'7',mobile:'13800000000',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active'}
  return value
}
async function render(component:object,path:string,routes:{path:string;name?:string;component:object}[]) {
  const router=createRouter({history:createMemoryHistory(),routes});await router.push(path);await router.isReady()
  const wrapper=mount(component,{global:{plugins:[pinia(),router]}});await flushPromises();return {wrapper,router}
}
function deferred<T>(){let resolve!:(value:T)=>void;const promise=new Promise<T>(done=>{resolve=done});return{promise,resolve}}

describe('trainer record fulfillment hard boundaries',()=>{
  it('T11 exposes named student and schedule filters and submits only validated ids',async()=>{
    vi.spyOn(studentsApi,'getList').mockResolvedValue([student])
    vi.spyOn(schedulesApi,'getList').mockResolvedValue([schedule])
    const list=vi.spyOn(classRecordsApi,'list').mockResolvedValue([record])
    const {wrapper}=await render(RecordList,'/trainer/records',[{path:'/trainer/records',component:RecordList},{path:'/trainer/records/:id/edit',component:{template:'<div/>'}},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    expect(wrapper.text()).not.toContain('学员编号');expect(wrapper.text()).not.toContain('场次编号')
    await wrapper.get('[data-testid="record-student-filter"]').setValue('41')
    await wrapper.get('[data-testid="record-schedule-filter"]').setValue('21')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(list).toHaveBeenLastCalledWith(expect.objectContaining({student_id:41,schedule_id:21}))
    ;(wrapper.vm as unknown as {filters:{student_id:string}}).filters.student_id='999'
    await (wrapper.vm as unknown as {load:()=>Promise<boolean>}).load();expect(list).toHaveBeenCalledTimes(2)
  })

  it('T11 keeps visible rows during refresh and ignores an older result',async()=>{
    vi.spyOn(studentsApi,'getList').mockResolvedValue([student]);vi.spyOn(schedulesApi,'getList').mockResolvedValue([schedule])
    const old=deferred<ClassRecord[]>(),fresh=deferred<ClassRecord[]>();vi.spyOn(classRecordsApi,'list').mockResolvedValueOnce([record]).mockReturnValueOnce(old.promise).mockReturnValueOnce(fresh.promise)
    const {wrapper}=await render(RecordList,'/trainer/records',[{path:'/trainer/records',component:RecordList},{path:'/trainer/records/:id/edit',component:{template:'<div/>'}},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    const vm=wrapper.vm as unknown as {load:(background?:boolean)=>Promise<boolean>};const older=vm.load(true),newer=vm.load(true);expect(wrapper.text()).toContain('核心稳定')
    fresh.resolve([{...record,theme:'最新档案'}]);await newer;old.resolve([{...record,theme:'过期档案'}]);await older;await flushPromises()
    expect(wrapper.text()).toContain('最新档案');expect(wrapper.text()).not.toContain('过期档案')
  })

  it('T12 preflights schedule attendance and existing records before creating the exact binding',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',booking_id:'51',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record)
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([])
    vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    const create=vi.spyOn(classRecordsApi,'create').mockResolvedValue(record)
    const {wrapper}=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('核心稳定');expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(true);await wrapper.get('form').trigger('submit');await flushPromises()
    expect(schedulesApi.getDetail).toHaveBeenCalledWith('21')
    expect(attendanceApi.getScheduleAttendances).toHaveBeenCalledWith('21')
    expect(classRecordsApi.list).toHaveBeenCalledWith({schedule_id:21})
    expect(create).toHaveBeenCalledWith(expect.objectContaining({attendance_id:31,theme:'核心稳定'}))
    expect(create.mock.calls[0][0]).not.toHaveProperty('schedule_id')
  })

  it('T12 rejects injected template and plan ids and double submission at the function boundary',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'late'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([])
    vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    const create=vi.spyOn(classRecordsApi,'create').mockResolvedValue(record)
    const {wrapper}=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('核心稳定')
    const vm=wrapper.vm as unknown as {templateId:string;planId:string;save:(s:'draft')=>Promise<void>}
    vm.templateId='999';vm.planId='888';await Promise.all([vm.save('draft'),vm.save('draft')])
    expect(create).not.toHaveBeenCalled()
  })

  it('T12 blocks create when attendance is not present or late or already has a record',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'absent'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([record])
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([])
    const create=vi.spyOn(classRecordsApi,'create')
    const {wrapper}=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('不能建立课时档案');expect(create).not.toHaveBeenCalled()
  })

  it('T12 preserves the draft after a 409 authoritative reread and hides technical details',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule);vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([]);vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    const conflict=new axios.AxiosError('technical-secret','409',undefined,undefined,{status:409,statusText:'Conflict',headers:{},config:{} as never,data:{error:{code:'class_record_conflict',message:'technical-secret'}}})
    vi.spyOn(classRecordsApi,'create').mockRejectedValue(conflict)
    const {wrapper}=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('保留我的草稿');await wrapper.get('form').trigger('submit');await flushPromises()
    expect((wrapper.get('input[maxlength="200"]').element as HTMLInputElement).value).toBe('保留我的草稿');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('T12 single-flights a valid save',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule);vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([]);vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    const request=deferred<ClassRecord>();const create=vi.spyOn(classRecordsApi,'create').mockReturnValue(request.promise)
    const {wrapper}=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('只发一次');const vm=wrapper.vm as unknown as {save:(s:'draft')=>Promise<void>};const first=vm.save('draft');const second=vm.save('draft');await flushPromises();expect(create).toHaveBeenCalledTimes(1);request.resolve(record);await Promise.all([first,second])
  })

  it('T12 maps only safe 400 fields and preserves input',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule);vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([]);vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    const fieldError=new axios.AxiosError('secret','400',undefined,undefined,{status:400,statusText:'Bad Request',headers:{},config:{} as never,data:{error:{details:{fields:{theme:[{code:'secret'}],unknown:['technical-secret']}}}}})
    vi.spyOn(classRecordsApi,'create').mockRejectedValue(fieldError)
    const {wrapper}=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('仍保留');await wrapper.get('form').trigger('submit');await flushPromises()
    expect((wrapper.get('input[maxlength="200"]').element as HTMLInputElement).value).toBe('仍保留');expect(wrapper.text()).toContain('请检查训练主题');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('batch creation requires an owned started schedule and blocks invalid ratings',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const batch=vi.spyOn(classRecordsApi,'batchCreate').mockResolvedValue([record])
    const {wrapper}=await render(BatchRecord,'/trainer/batch-record/21',[{path:'/trainer/batch-record/:scheduleId',component:BatchRecord},{path:'/trainer/schedule/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[required]').setValue('团课核心')
    ;(wrapper.vm as unknown as {overrides:Record<string,{completion_rating:number}>}).overrides['41'].completion_rating=9
    await wrapper.get('form').trigger('submit');await flushPromises();expect(batch).not.toHaveBeenCalled()
  })

  it('batch page keeps drafts while the records fact retries independently',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule);vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce([])
    const {wrapper}=await render(BatchRecord,'/trainer/batch-record/21',[{path:'/trainer/batch-record/:scheduleId',component:BatchRecord},{path:'/trainer/schedule/:id',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('无法连接服务器');await wrapper.get('input[required]').setValue('保留公共草稿');const retry=wrapper.findAll('button').find(button=>button.text()==='重试档案')!;await retry.trigger('click');await flushPromises()
    expect((wrapper.get('input[required]').element as HTMLInputElement).value).toBe('保留公共草稿');expect(wrapper.text()).not.toContain('既有档案暂时无法读取')
  })
})
