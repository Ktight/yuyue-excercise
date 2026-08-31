import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { attendanceApi } from '@/api/modules/attendance'
import { courseTemplatesApi, schedulesApi } from '@/api/modules/courses'
import { classMediaApi, classRecordsApi, classTemplatesApi, emptyPoseSequence, type ClassRecord, type ClassTemplate } from '@/api/modules/training'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import ClassRecordMediaUploader from '@/components/trainer/ClassRecordMediaUploader.vue'
import { useAuthStore } from '@/stores/auth'
import BatchRecord from '@/views/trainer/BatchRecord.vue'
import ClassTemplateForm from '@/views/trainer/ClassTemplateForm.vue'
import ClassTemplateList from '@/views/trainer/ClassTemplateList.vue'
import RecordDetail from '@/views/trainer/RecordDetail.vue'
import RecordForm from '@/views/trainer/RecordForm.vue'
import RecordList from '@/views/trainer/RecordList.vue'

vi.mock('vant', async importOriginal => {
  const actual = await importOriginal<typeof import('vant')>()
  return { ...actual, showToast:vi.fn(), showConfirmDialog:vi.fn().mockResolvedValue(undefined) }
})

const pose = emptyPoseSequence()
const record:ClassRecord = {
  id:'91',company_id:'1',attendance_id:'31',attendance_status:'present',schedule_id:'21',student_id:'41',student_name:'小满',trainer_id:'7',trainer_name:'林教练',store_id:'11',store_name:'主门店',plan_id:null,plan:null,source_template_id:null,class_date:'2026-08-26',theme:'肩颈舒缓',session_number:1,pose_sequence:pose,trainer_notes:'呼吸稳定',homework:'每日拉伸',completion_rating:4,improvement_tags:['肩颈'],next_focus:'稳定性',status:'draft',media:[],created_at:'',updated_at:'',
}
const personal=(id:string,status:'active'|'disabled'):ClassTemplate=>({id,company_id:'1',creator_id:'7',creator_name:'林教练',name:`个人模板${id}`,scope:'personal',course_template_id:null,course_template_name:null,pose_sequence:emptyPoseSequence(),notes_template:'',status,created_at:'',updated_at:''})
const shared:ClassTemplate={...personal('13','active'),creator_id:'8',name:'公司共享模板',scope:'company_shared'}

function setupAuth() {
  const pinia=createPinia();setActivePinia(pinia)
  useAuthStore(pinia).user={id:'7',mobile:'13800000000',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active'}
  return pinia
}
function setupRole(role:'company_admin'|'student'){
  const pinia=createPinia();setActivePinia(pinia)
  useAuthStore(pinia).user={id:'99',mobile:'13800000099',name:'非训练师',avatar:'',role,company_id:'1',primary_store_id:null,status:'active'}
  return pinia
}
async function mountAt(component:object,path:string,routes:{path:string;name?:string;component:object}[]) {
  const router=createRouter({history:createMemoryHistory(),routes})
  await router.push(path);await router.isReady()
  const pinia=setupAuth()
  const wrapper=mount(component,{global:{plugins:[pinia,router]}})
  await flushPromises()
  return {wrapper,router}
}

describe('Phase 8 trainer record and template pages',()=>{
  beforeEach(()=>{vi.restoreAllMocks();vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([])})

  it('creates one record from the snake-case attendance binding only',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([])
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue({id:'21',trainer_id:'7',starts_at:'2026-01-01T01:00:00Z',status:'published'} as never)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record)
    vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    const create=vi.spyOn(classRecordsApi,'create').mockResolvedValue({...record,status:'draft'})
    const {wrapper}=await mountAt(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21',[
      {path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},
      {path:'/trainer/records',component:{template:'<div />'}},
      {path:'/trainer/records/:id',component:{template:'<div />'}},
    ])
    await wrapper.get('input[maxlength="200"]').setValue('核心稳定')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(create).toHaveBeenCalledWith(expect.objectContaining({attendance_id:31,theme:'核心稳定',status:'draft'}))
    expect(create.mock.calls[0][0]).not.toHaveProperty('student_id')
    expect(create.mock.calls[0][0]).not.toHaveProperty('schedule_id')
  })

  it('keeps completed records completed and offers revision without delete or draft',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([])
    vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'get').mockResolvedValue({...record,status:'completed'})
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue({id:'21',trainer_id:'7',course_name:'晨间瑜伽',store_name:'主门店',room_name:'一号教室',starts_at:'2026-01-01T01:00:00Z',status:'completed'} as never)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([{...record,status:'completed'}])
    const update=vi.spyOn(classRecordsApi,'update').mockResolvedValue({...record,status:'completed'})
    const {wrapper}=await mountAt(RecordForm,'/trainer/records/91/edit',[
      {path:'/trainer/records/:id/edit',component:RecordForm},
      {path:'/trainer/records',component:{template:'<div />'}},
      {path:'/trainer/records/:id',component:{template:'<div />'}},
    ])
    expect(wrapper.text()).toContain('保存修订')
    expect(wrapper.text()).not.toContain('保存草稿')
    expect(wrapper.text()).not.toContain('删除档案')
    await wrapper.get('input[maxlength="200"]').setValue('完成后修订');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(update).toHaveBeenCalledWith('91',{theme:'完成后修订'})
    expect(update.mock.calls[0][1]).not.toHaveProperty('attendance_id')
    expect(update.mock.calls[0][1]).not.toHaveProperty('plan_id')
  })

  it('links a visible plan in an exact draft update and blocks an injected plan id',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([])
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record)
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue({id:'21',trainer_id:'7',course_name:'晨间瑜伽',store_name:'主门店',room_name:'一号教室',starts_at:'2026-01-01T01:00:00Z',status:'published'} as never)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([record])
    vi.spyOn(trainingPlansApi,'list').mockResolvedValue([{id:'55',company_id:'1',student_id:'41',title:'肩颈计划',status:'active'}] as never)
    const update=vi.spyOn(classRecordsApi,'update').mockResolvedValue({...record,plan_id:'55'})
    const {wrapper}=await mountAt(RecordForm,'/trainer/records/91/edit',[{path:'/trainer/records/:id/edit',component:RecordForm},{path:'/trainer/records/:id',component:{template:'<div />'}}])
    const planSelect=wrapper.findAll('select')[0]
    ;(wrapper.vm as unknown as {planId:string}).planId='999';await (wrapper.vm as unknown as {save:(status:'draft')=>Promise<void>}).save('draft');await flushPromises()
    expect(update).not.toHaveBeenCalled()
    await planSelect.setValue('55');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(update).toHaveBeenCalledWith('91',{plan_id:55})
  })

  it('submits an atomic batch for every present or late attendee without attendance_ids',async()=>{
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue({id:'21',course_name:'晨间瑜伽',store_name:'主门店',trainer_id:'7',starts_at:'2026-01-01T01:00:00Z',status:'published'} as Awaited<ReturnType<typeof schedulesApi.getDetail>>)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([
      {id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'},
      {id:'32',schedule_id:'21',student_id:'42',student_name:'小夏',status:'late'},
      {id:'33',schedule_id:'21',student_id:'43',student_name:'小秋',status:'absent'},
    ] as Awaited<ReturnType<typeof attendanceApi.getScheduleAttendances>>)
    vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const batch=vi.spyOn(classRecordsApi,'batchCreate').mockResolvedValue([{...record},{...record,id:'92',attendance_id:'32',student_id:'42'}])
    const {wrapper}=await mountAt(BatchRecord,'/trainer/batch-record/21',[
      {path:'/trainer/batch-record/:scheduleId',component:BatchRecord},
      {path:'/trainer/schedule/:id',component:{template:'<div />'}},
    ])
    expect(wrapper.text()).toContain('小满')
    expect(wrapper.text()).toContain('小夏')
    expect(wrapper.text()).not.toContain('小秋')
    expect(wrapper.text()).toContain('任一档案失败时整批不创建')
    await wrapper.get('input[required]').setValue('团课核心')
    await wrapper.get('form').trigger('submit');await flushPromises()
    const payload=batch.mock.calls[0][0]
    expect(payload).toEqual(expect.objectContaining({schedule_id:21,common_data:expect.objectContaining({theme:'团课核心',status:'draft'}),student_overrides:{'41':{},'42':{}}}))
    expect(payload).not.toHaveProperty('attendance_ids')
  })

  it('uploads supported media in separate requests and rejects unsupported MIME',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record)
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue({id:'21',trainer_id:'7',status:'published'} as never)
    const upload=vi.spyOn(classMediaApi,'upload').mockResolvedValue({id:'1'} as Awaited<ReturnType<typeof classMediaApi.upload>>)
    const pinia=setupAuth()
    const wrapper=mount(ClassRecordMediaUploader,{props:{recordId:'91'},global:{plugins:[pinia]}})
    const input=wrapper.get('input[type="file"]')
    const files=[new File(['a'],'a.png',{type:'image/png'}),new File(['b'],'b.mp4',{type:'video/mp4'}),new File(['c'],'c.gif',{type:'image/gif'})]
    Object.defineProperty(input.element,'files',{configurable:true,value:files})
    await input.trigger('change')
    await (wrapper.vm as unknown as {uploadAll:()=>Promise<unknown>}).uploadAll()
    expect(upload).toHaveBeenCalledTimes(2)
    expect(upload).toHaveBeenNthCalledWith(1,'91',files[0])
    expect(upload).toHaveBeenNthCalledWith(2,'91',files[1])
    expect(wrapper.text()).toContain('仅支持 JPEG、PNG、WebP、MP4 或 QuickTime')
  })

  it('does not upload when the record belongs to another trainer',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue({...record,trainer_id:'88'})
    const upload=vi.spyOn(classMediaApi,'upload').mockResolvedValue({id:'1'} as never)
    const pinia=setupAuth(),wrapper=mount(ClassRecordMediaUploader,{props:{recordId:'91'},global:{plugins:[pinia]}})
    const input=wrapper.get('input[type="file"]'),file=new File(['a'],'a.png',{type:'image/png'});Object.defineProperty(input.element,'files',{configurable:true,value:[file]});await input.trigger('change')
    await (wrapper.vm as unknown as {uploadAll:()=>Promise<unknown>}).uploadAll();expect(upload).not.toHaveBeenCalled()
  })

  it.each(['company_admin','student'] as const)('performs zero trainer business reads and writes when directly mounted as %s',async role=>{
    const getRecord=vi.spyOn(classRecordsApi,'get'),listRecords=vi.spyOn(classRecordsApi,'list'),listTemplates=vi.spyOn(classTemplatesApi,'list'),createTemplate=vi.spyOn(classTemplatesApi,'create'),batch=vi.spyOn(classRecordsApi,'batchCreate')
    const pinia=setupRole(role),router=createRouter({history:createMemoryHistory(),routes:[{path:'/trainer/records',component:{template:'<div/>'}},{path:'/trainer/records/:id/edit',component:{template:'<div/>'}},{path:'/trainer/records/:id',component:{template:'<div/>'}},{path:'/trainer/batch-record/:scheduleId',component:{template:'<div/>'}},{path:'/trainer/class-templates',component:{template:'<div/>'}},{path:'/trainer/class-templates/:id/edit',component:{template:'<div/>'}}]})
    for(const [component,path] of [[RecordList,'/trainer/records'],[RecordForm,'/trainer/records/91/edit'],[RecordDetail,'/trainer/records/91'],[BatchRecord,'/trainer/batch-record/21'],[ClassTemplateList,'/trainer/class-templates'],[ClassTemplateForm,'/trainer/class-templates/12/edit']] as const){await router.push(path);await router.isReady();const wrapper=mount(component,{global:{plugins:[pinia,router]}});await flushPromises();if(component===ClassTemplateForm)await (wrapper.vm as unknown as {save:()=>Promise<void>}).save();wrapper.unmount()}
    expect(getRecord).not.toHaveBeenCalled();expect(listRecords).not.toHaveBeenCalled();expect(listTemplates).not.toHaveBeenCalled();expect(createTemplate).not.toHaveBeenCalled();expect(batch).not.toHaveBeenCalled()
  })

  it('requires personal templates to be disabled before delete and keeps shared templates read-only',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([personal('11','active'),personal('12','disabled'),shared])
    const {wrapper}=await mountAt(ClassTemplateList,'/trainer/class-templates',[{path:'/trainer/class-templates',component:ClassTemplateList},{path:'/trainer/class-templates/new',component:{template:'<div />'}},{path:'/trainer/class-templates/:id/edit',component:{template:'<div />'}}])
    const rows=wrapper.findAll('article.row')
    expect(rows[0].text()).toContain('停用')
    expect(rows[0].text()).not.toContain('删除')
    expect(rows[1].text()).toContain('删除')
    expect(rows[2].text()).toContain('只读')
    expect(wrapper.find('a[href="/trainer/class-templates/new"]').exists()).toBe(true)
  })
})
