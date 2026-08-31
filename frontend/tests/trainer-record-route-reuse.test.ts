import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { attendanceApi } from '@/api/modules/attendance'
import { schedulesApi, type CourseSchedule } from '@/api/modules/courses'
import { classRecordsApi, classTemplatesApi, emptyPoseSequence, type ClassRecord } from '@/api/modules/training'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import { useAuthStore } from '@/stores/auth'
import BatchRecord from '@/views/trainer/BatchRecord.vue'
import RecordForm from '@/views/trainer/RecordForm.vue'

vi.mock('vant',async importOriginal=>({...await importOriginal<typeof import('vant')>(),showToast:vi.fn(),showConfirmDialog:vi.fn().mockResolvedValue(undefined)}))

const schedule=(id:string,overrides:Partial<CourseSchedule>={}):CourseSchedule=>({id,company_id:'1',store_id:'11',store_name:'主门店',room_id:'3',room_name:'一号教室',course_template_id:'5',course_name:`课程${id}`,category:'group',trainer_id:'7',trainer_name:'林教练',starts_at:'2026-01-01T01:00:00Z',ends_at:'2026-01-01T02:00:00Z',capacity:12,bookings_count:1,booking_deadline:null,mode:'single',recurring_batch_key:'',status:'published',completed_at:null,cancelled_at:null,cancellation_reason:'',course_description:'',course_cover:'',course_difficulty:'beginner',trainer_avatar:'',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'started',can_book:false,...overrides})
const attendance=(id:string,scheduleId:string,studentId='41')=>({id,booking_id:`b${id}`,schedule_id:scheduleId,student_id:studentId,student_name:`学员${studentId}`,status:'present' as const,checked_in_at:null,operated_by_id:'7',deduction_type:'count' as const,deduction_value:1,deducted_at:null})
const record=(id:string,scheduleId:string,attendanceId:string,status:'draft'|'completed'='draft'):ClassRecord=>({id,company_id:'1',attendance_id:attendanceId,attendance_status:'present',schedule_id:scheduleId,student_id:'41',student_name:'学员41',trainer_id:'7',trainer_name:'林教练',store_id:'11',store_name:'主门店',plan_id:null,plan:null,source_template_id:null,class_date:'2026-08-27',theme:`旧档案${id}`,session_number:1,pose_sequence:emptyPoseSequence(),trainer_notes:'旧评语',homework:'旧作业',completion_rating:4,improvement_tags:['旧标签'],next_focus:'旧重点',status,media:[{id:'m1'} as never],created_at:'',updated_at:''})
function pinia(){const value=createPinia();setActivePinia(value);useAuthStore(value).user={id:'7',mobile:'13800000007',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active'};return value}
async function routerFor(component:object,path:string,routes:{path:string;name?:string;component:object}[]){const router=createRouter({history:createMemoryHistory(),routes});await router.push(path);await router.isReady();const wrapper=mount(component,{global:{plugins:[pinia(),router]}});await flushPromises();return{wrapper,router}}

describe('F-TRAINER-04 route reuse boundaries',()=>{
  beforeEach(()=>vi.restoreAllMocks())

  it('clears completed edit A before create B and posts B as a fresh draft without patching A',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record('91','21','31','completed'))
    vi.spyOn(schedulesApi,'getDetail').mockImplementation(id=>Promise.resolve(schedule(id)))
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockImplementation(id=>Promise.resolve([attendance(id==='21'?'31':'32',id)] as never))
    vi.spyOn(classRecordsApi,'list').mockImplementation(params=>Promise.resolve(params?.schedule_id===21?[record('91','21','31','completed')]:[]))
    const create=vi.spyOn(classRecordsApi,'create').mockResolvedValue(record('92','22','32','draft')),update=vi.spyOn(classRecordsApi,'update')
    const {wrapper,router}=await routerFor(RecordForm,'/trainer/records/91/edit',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id/edit',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}},{path:'/trainer/records',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('修订已完成档案');expect((wrapper.get('input[maxlength="200"]').element as HTMLInputElement).value).toBe('旧档案91')
    await router.push('/trainer/records/create?attendance_id=32&schedule_id=22');await flushPromises()
    expect(wrapper.text()).toContain('新建课时档案');expect(wrapper.text()).toContain('课程22 · 学员41');expect((wrapper.get('input[maxlength="200"]').element as HTMLInputElement).value).toBe('')
    expect((wrapper.vm as unknown as {persistedRecordId:string;originalStatus:string;existingMediaCount:number}).persistedRecordId).toBe('');expect((wrapper.vm as unknown as {originalStatus:string}).originalStatus).toBe('draft');expect((wrapper.vm as unknown as {existingMediaCount:number}).existingMediaCount).toBe(0)
    await wrapper.get('input[maxlength="200"]').setValue('B 新草稿');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(update).not.toHaveBeenCalled();expect(create).toHaveBeenCalledWith(expect.objectContaining({attendance_id:32,theme:'B 新草稿',status:'draft'}))
  })

  it('clears create A draft, selected references and media queue before create B for the same student',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(schedulesApi,'getDetail').mockImplementation(id=>Promise.resolve(schedule(id)))
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockImplementation(id=>Promise.resolve([attendance(id==='21'?'31':'32',id)] as never));vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const {wrapper,router}=await routerFor(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[{path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}},{path:'/trainer/records',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('A 草稿');const fileInput=wrapper.get('input[type="file"]'),file=new File(['a'],'a.png',{type:'image/png'});Object.defineProperty(fileInput.element,'files',{configurable:true,value:[file]});await fileInput.trigger('change');expect(wrapper.text()).toContain('a.png')
    await router.push('/trainer/records/create?attendance_id=32&schedule_id=22');await flushPromises()
    expect(wrapper.text()).toContain('课程22 · 学员41');expect(wrapper.text()).not.toContain('A 草稿');expect(wrapper.text()).not.toContain('a.png');expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(false)
  })

  it('clears batch A values for B even with the same student while same-route fact retry preserves dirty',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockImplementation(id=>Promise.resolve(schedule(id)))
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockImplementation(id=>Promise.resolve([attendance(id==='21'?'31':'32',id)] as never));vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const {wrapper,router}=await routerFor(BatchRecord,'/trainer/batch-record/21',[{path:'/trainer/batch-record/:scheduleId',component:BatchRecord},{path:'/trainer/schedule/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[required]').setValue('A 公共内容');(wrapper.vm as unknown as {overrides:Record<string,{trainer_notes:string}>}).overrides['41'].trainer_notes='A 私人点评'
    await router.push('/trainer/batch-record/22');await flushPromises()
    expect(wrapper.text()).toContain('课程22');expect((wrapper.get('input[required]').element as HTMLInputElement).value).toBe('');expect(wrapper.text()).not.toContain('A 私人点评');expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(false)
    await wrapper.get('input[required]').setValue('B 草稿');await (wrapper.vm as unknown as {loadRecords:()=>Promise<boolean>}).loadRecords();await flushPromises()
    expect((wrapper.get('input[required]').element as HTMLInputElement).value).toBe('B 草稿');expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(true)
  })

  it('disables PoseSequenceEditor after authoritative facts lock the form and performs zero writes',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([]);vi.spyOn(classRecordsApi,'get').mockResolvedValue(record('91','21','31'))
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValueOnce(schedule('21')).mockResolvedValueOnce(schedule('21',{trainer_id:'8'}))
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([attendance('31','21')] as never);vi.spyOn(classRecordsApi,'list').mockResolvedValue([record('91','21','31')])
    const update=vi.spyOn(classRecordsApi,'update'),create=vi.spyOn(classRecordsApi,'create')
    const {wrapper}=await routerFor(RecordForm,'/trainer/records/91/edit',[{path:'/trainer/records/:id/edit',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div/>'}},{path:'/trainer/records',component:{template:'<div/>'}}])
    await wrapper.get('input[maxlength="200"]').setValue('待保存');await wrapper.get('form').trigger('submit');await flushPromises()
    const add=wrapper.findAll('.pose-group button').find(button=>button.text()==='添加体式')!;expect(add.attributes('disabled')).toBeDefined();await add.trigger('click')
    expect(wrapper.findAll('.pose-row')).toHaveLength(0);expect(update).not.toHaveBeenCalled();expect(create).not.toHaveBeenCalled()
  })
})
