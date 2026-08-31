import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { showToast } from 'vant'

import { attendanceApi } from '@/api/modules/attendance'
import { schedulesApi, type CourseSchedule } from '@/api/modules/courses'
import { studentFeedbacksApi } from '@/api/modules/feedback'
import { classMediaApi, classRecordsApi, emptyPoseSequence, type ClassMedia, type ClassRecord } from '@/api/modules/training'
import ClassRecordMediaUploader from '@/components/trainer/ClassRecordMediaUploader.vue'
import { useAuthStore } from '@/stores/auth'
import BatchRecord from '@/views/trainer/BatchRecord.vue'
import RecordDetail from '@/views/trainer/RecordDetail.vue'

vi.mock('vant',async importOriginal=>({...await importOriginal<typeof import('vant')>(),showToast:vi.fn(),showConfirmDialog:vi.fn().mockResolvedValue(undefined)}))

const schedule=(overrides:Partial<CourseSchedule>={}):CourseSchedule=>({id:'21',company_id:'1',store_id:'11',store_name:'主门店',room_id:'3',room_name:'一号教室',course_template_id:'5',course_name:'晨间瑜伽',category:'group',trainer_id:'7',trainer_name:'林教练',starts_at:'2026-01-01T01:00:00Z',ends_at:'2026-01-01T02:00:00Z',capacity:12,bookings_count:2,booking_deadline:null,mode:'single',recurring_batch_key:'',status:'published',completed_at:null,cancelled_at:null,cancellation_reason:'',course_description:'',course_cover:'',course_difficulty:'beginner',trainer_avatar:'',viewer_booking_id:null,viewer_booking_status:null,booking_availability:'started',can_book:false,...overrides})
const attendance=(id:string,studentId:string,scheduleId='21')=>({id,booking_id:`b${id}`,schedule_id:scheduleId,student_id:studentId,student_name:`学员${studentId}`,status:'present' as const,checked_in_at:null,operated_by_id:'7',deduction_type:'count' as const,deduction_value:1,deducted_at:null})
const record=(id='91',overrides:Partial<ClassRecord>={}):ClassRecord=>({id,company_id:'1',attendance_id:'31',attendance_status:'present',schedule_id:'21',student_id:'41',student_name:'学员41',trainer_id:'7',trainer_name:'林教练',store_id:'11',store_name:'主门店',plan_id:null,plan:null,source_template_id:null,class_date:'2026-08-27',theme:'核心稳定',session_number:1,pose_sequence:emptyPoseSequence(),trainer_notes:'',homework:'',completion_rating:4,improvement_tags:[],next_focus:'',status:'completed',media:[],created_at:'',updated_at:'',...overrides})
const media=(id:string,state:ClassMedia['storage_state'],sort:number):ClassMedia=>({id,media_type:'image',original_filename:`${id}.png`,file_size:20,caption:`媒体${id}`,annotations:null,sort_order:sort,storage_state:state,access_url:state==='available'?`https://temp/${id}`:null,thumbnail_access_url:null,expires_at:null})
function pinia(){const value=createPinia();setActivePinia(value);useAuthStore(value).user={id:'7',mobile:'13800000007',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active'};return value}
async function render(component:object,path:string,routes:{path:string;component:object}[]){const router=createRouter({history:createMemoryHistory(),routes});await router.push(path);await router.isReady();const wrapper=mount(component,{global:{plugins:[pinia(),router]}});await flushPromises();return{wrapper,router}}

describe('F-TRAINER-04 batch and media hardening',()=>{
  beforeEach(()=>vi.restoreAllMocks())

  it('batch excludes cross-schedule attendance and rechecks all facts before writing',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValueOnce(schedule()).mockResolvedValueOnce({...schedule(),trainer_id:'8'})
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([attendance('31','41'),attendance('99','99','22')] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const create=vi.spyOn(classRecordsApi,'batchCreate')
    const {wrapper}=await render(BatchRecord,'/trainer/batch-record/21',[{path:'/trainer/batch-record/:scheduleId',component:BatchRecord},{path:'/trainer/schedule/:id',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('学员41');expect(wrapper.text()).not.toContain('学员99')
    await wrapper.get('input[required]').setValue('团课核心');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(schedulesApi.getDetail).toHaveBeenCalledTimes(2);expect(create).not.toHaveBeenCalled()
  })

  it('treats an incomplete batch response as not atomically confirmed and rereads facts',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule())
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([attendance('31','41'),attendance('32','42')] as never)
    const list=vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'batchCreate').mockResolvedValue([record('91')])
    const {wrapper}=await render(BatchRecord,'/trainer/batch-record/21',[{path:'/trainer/batch-record/:scheduleId',component:BatchRecord},{path:'/trainer/schedule/:id',component:{template:'<div/>'}}])
    await wrapper.get('input[required]').setValue('团课核心');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(showToast).toHaveBeenCalledWith('未能确认整批成功，按整批未创建处理')
    expect(list.mock.calls.length).toBeGreaterThanOrEqual(3)
  })

  it('T13 shows course and student but makes a cancelled schedule read-only',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record())
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule({status:'cancelled'}))
    vi.spyOn(classMediaApi,'list').mockResolvedValue([media('51','available',0)])
    vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([])
    const {wrapper}=await render(RecordDetail,'/trainer/records/91',[{path:'/trainer/records/:id',component:RecordDetail},{path:'/trainer/records/:id/edit',component:{template:'<div/>'}},{path:'/trainer/records',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('晨间瑜伽');expect(wrapper.text()).toContain('学员41');expect(wrapper.text()).toContain('本场已取消')
    expect(wrapper.text()).not.toContain('修订档案');expect(wrapper.text()).not.toContain('编辑说明');expect(wrapper.text()).not.toContain('删除媒体')
  })

  it('T13 distinguishes four storage states and persists reorder through PATCH responses',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record())
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule())
    const values=[media('51','available',0),media('52','uploading',1),media('53','pending_delete',2),media('54','upload_failed',3)]
    vi.spyOn(classMediaApi,'list').mockResolvedValue(values);vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([])
    const update=vi.spyOn(classMediaApi,'update').mockImplementation(async(_recordId,id,payload)=>({...values.find(item=>item.id===id)!,sort_order:payload.sort_order??0}))
    const {wrapper}=await render(RecordDetail,'/trainer/records/91',[{path:'/trainer/records/:id',component:RecordDetail},{path:'/trainer/records/:id/edit',component:{template:'<div/>'}},{path:'/trainer/records',component:{template:'<div/>'}}])
    expect(wrapper.text()).toContain('媒体处理中');expect(wrapper.text()).toContain('媒体等待删除');expect(wrapper.text()).toContain('上传失败，重新获取状态');expect(wrapper.text()).toContain('可查看')
    const down=wrapper.findAll('button').find(button=>button.text()==='下移')!;await down.trigger('click');await flushPromises()
    expect(update).toHaveBeenCalledWith('91','51',{sort_order:1});expect(update).toHaveBeenCalledWith('91','52',{sort_order:0})
  })

  it('uploader reports queue dirty and keeps a successful item when another returns 503',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record());vi.spyOn(schedulesApi,'getDetail').mockResolvedValue(schedule())
    vi.spyOn(classMediaApi,'upload').mockResolvedValueOnce(media('51','available',0)).mockRejectedValueOnce({isAxiosError:true,response:{status:503}})
    const wrapper=mount(ClassRecordMediaUploader,{props:{recordId:'91'},global:{plugins:[pinia()]}}),input=wrapper.get('input[type="file"]')
    const files=[new File(['a'],'ok.png',{type:'image/png'}),new File(['b'],'retry.png',{type:'image/png'})];Object.defineProperty(input.element,'files',{configurable:true,value:files});await input.trigger('change')
    expect(wrapper.emitted('dirty-change')?.at(-1)).toEqual([true])
    await (wrapper.vm as unknown as {uploadAll:()=>Promise<unknown>}).uploadAll();await flushPromises()
    expect(wrapper.findAll('[data-upload-state="success"]')).toHaveLength(1);expect(wrapper.findAll('[data-upload-state="failed"]')).toHaveLength(1)
    expect(wrapper.text()).toContain('媒体服务暂时不可用');expect(wrapper.emitted('dirty-change')?.at(-1)).toEqual([true])
  })
})
