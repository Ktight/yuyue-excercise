import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { studentFeedbacksApi, type StudentFeedback } from '@/api/modules/feedback'
import { schedulesApi } from '@/api/modules/courses'
import { classMediaApi, classRecordsApi, emptyPoseSequence, type ClassMedia, type ClassRecord } from '@/api/modules/training'
import ClassRecordMediaUploader from '@/components/trainer/ClassRecordMediaUploader.vue'
import { useAuthStore } from '@/stores/auth'
import RecordDetail from '@/views/trainer/RecordDetail.vue'

vi.mock('vant', async importOriginal => {
  const actual = await importOriginal<typeof import('vant')>()
  return { ...actual, showToast:vi.fn(), showConfirmDialog:vi.fn().mockResolvedValue(undefined) }
})

const record = (id='91'):ClassRecord => ({
  id, company_id:'1', attendance_id:'31', attendance_status:'present', schedule_id:'21',
  student_id:'41', student_name:`学员${id}`, trainer_id:'7', trainer_name:'林教练',
  store_id:'11', store_name:'主门店', plan_id:null, plan:null, source_template_id:null,
  class_date:'2026-08-27', theme:`主题${id}`, session_number:1, pose_sequence:emptyPoseSequence(),
  trainer_notes:'稳定呼吸', homework:'每日拉伸', completion_rating:4,
  improvement_tags:['稳定'], next_focus:'核心', status:'draft', media:[], created_at:'', updated_at:'',
})
const media = (id='51', overrides:Partial<ClassMedia>={}):ClassMedia => ({
  id, media_type:'image', original_filename:'练习照片.jpg', file_size:1024, caption:'正面体式',
  annotations:null, sort_order:0, storage_state:'available', access_url:'https://temporary.example/original',
  thumbnail_access_url:'https://temporary.example/thumb', expires_at:'2026-08-27T12:05:00+08:00', ...overrides,
})
const feedback = (id='61'):StudentFeedback => ({
  id, company_id:'1', class_record_id:'91', class_record:{id:'91',class_date:'2026-08-27',theme:'主题91',trainer_id:'7',trainer_name:'林教练'},
  student_id:'41', student:{id:'41',name:'学员91',mobile:'13800000041'}, feeling:'moderate', improvement_note:'肩颈放松', comment:'很好', photos:[], created_at:'', updated_at:'',
})

function deferred<T>() {
  let resolve!:(value:T)=>void, reject!:(reason?:unknown)=>void
  const promise=new Promise<T>((yes,no)=>{resolve=yes;reject=no})
  return {promise,resolve,reject}
}
function pinia() {
  const value=createPinia();setActivePinia(value)
  useAuthStore(value).user={id:'7',mobile:'13800000007',name:'林教练',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active'}
  return value
}
async function mountDetail(path='/trainer/records/91') {
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/trainer/records/:id',component:RecordDetail},
    {path:'/trainer/records/:id/edit',component:{template:'<div />'}},
    {path:'/trainer/records',component:{template:'<div />'}},
  ]})
  await router.push(path);await router.isReady()
  const wrapper=mount(RecordDetail,{global:{plugins:[pinia(),router]}})
  return {wrapper,router}
}

describe('T13 record detail facts and media',()=>{
  beforeEach(()=>{vi.restoreAllMocks();vi.spyOn(schedulesApi,'getDetail').mockResolvedValue({id:'21',trainer_id:'7',course_name:'晨间瑜伽',store_name:'主门店',status:'published'} as never)})

  it('keeps the core record visible while media fails and feedback is not unique',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record())
    vi.spyOn(classMediaApi,'list').mockRejectedValue(new Error('media technical-secret'))
    vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([feedback('61'),feedback('62')])
    const {wrapper}=await mountDetail();await flushPromises()
    expect(wrapper.text()).toContain('学员91 · 主题91')
    expect(wrapper.text()).toContain('媒体加载失败')
    expect(wrapper.text()).toContain('重试媒体')
    expect(wrapper.text()).toContain('反馈数据暂时无法确认')
    expect(wrapper.text()).toContain('重试反馈')
    expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('uses latest record facts after route changes without attributing the old core to the new route',async()=>{
    const later=deferred<ClassRecord>()
    vi.spyOn(classRecordsApi,'get').mockImplementation(id=>id==='92'?later.promise:Promise.resolve(record(id)))
    vi.spyOn(classMediaApi,'list').mockResolvedValue([])
    vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([])
    const {wrapper,router}=await mountDetail();await flushPromises()
    expect(wrapper.text()).toContain('学员91 · 主题91')
    await router.push('/trainer/records/92');await wrapper.vm.$nextTick()
    expect(wrapper.text()).toContain('正在加载档案')
    expect(wrapper.text()).not.toContain('学员91 · 主题91')
    later.resolve(record('92'));await flushPromises()
    expect(wrapper.text()).toContain('学员92 · 主题92')
  })

  it('ignores stale media and feedback responses after navigating to another record',async()=>{
    const oldMedia=deferred<ClassMedia[]>(),oldFeedback=deferred<StudentFeedback[]>()
    vi.spyOn(classRecordsApi,'get').mockImplementation(id=>Promise.resolve(record(id)))
    vi.spyOn(classMediaApi,'list').mockImplementation(id=>id==='91'?oldMedia.promise:Promise.resolve([media('52',{caption:'新档案媒体'})]))
    vi.spyOn(studentFeedbacksApi,'list').mockImplementation(params=>params?.class_record_id===91?oldFeedback.promise:Promise.resolve([{...feedback('63'),class_record_id:'92',comment:'新档案反馈'}]))
    const {wrapper,router}=await mountDetail();await wrapper.vm.$nextTick()
    await router.push('/trainer/records/92');await wrapper.vm.$nextTick();await Promise.resolve();await wrapper.vm.$nextTick()
    oldMedia.resolve([media('51',{caption:'旧档案媒体'})]);oldFeedback.resolve([feedback('61')]);await flushPromises()
    expect(wrapper.text()).toContain('新档案媒体')
    expect(wrapper.text()).toContain('新档案反馈')
    expect(wrapper.text()).not.toContain('旧档案媒体')
    expect(wrapper.text()).not.toContain('很好')
  })

  it('never renders an empty media src and refreshes short-lived addresses through one shared media lock',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record())
    const missing=media('51',{access_url:null,thumbnail_access_url:null})
    const list=vi.spyOn(classMediaApi,'list').mockResolvedValueOnce([missing]).mockResolvedValueOnce([media('51')])
    vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([])
    const {wrapper}=await mountDetail();await flushPromises()
    expect(wrapper.find('img').exists()).toBe(false)
    expect(wrapper.find('video').exists()).toBe(false)
    const retry=wrapper.get('[data-testid="retry-media-51"]')
    expect(retry.text()).toContain('重新获取')
    await Promise.all([retry.trigger('click'),retry.trigger('click')]);await flushPromises()
    expect(list).toHaveBeenCalledTimes(2)
    expect(wrapper.get('img').attributes('src')).toBe('https://temporary.example/thumb')
  })

  it('keeps known media facts when refreshing an expired address fails',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record())
    const list=vi.spyOn(classMediaApi,'list').mockResolvedValueOnce([media('51',{access_url:null,thumbnail_access_url:null})]).mockRejectedValueOnce(new Error('secret-storage-error'))
    vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([])
    const {wrapper}=await mountDetail();await flushPromises()
    await wrapper.get('[data-testid="retry-media-51"]').trigger('click');await flushPromises()
    expect(list).toHaveBeenCalledTimes(2)
    expect(wrapper.text()).toContain('正面体式')
    expect(wrapper.text()).toContain('媒体加载失败，请稍后重试')
    expect(wrapper.text()).not.toContain('secret-storage-error')
  })

  it('rechecks ownership and shares one lock across caption and delete writes',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record())
    vi.spyOn(classMediaApi,'list').mockResolvedValue([media()])
    vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([])
    const updateGate=deferred<ClassMedia>()
    const update=vi.spyOn(classMediaApi,'update').mockReturnValue(updateGate.promise)
    const remove=vi.spyOn(classMediaApi,'remove').mockResolvedValue(undefined)
    vi.spyOn(window,'prompt').mockReturnValue('新说明')
    const {wrapper}=await mountDetail();await flushPromises()
    const buttons=wrapper.findAll('button')
    const caption=buttons.find(button=>button.text()==='编辑说明')!
    const deletion=buttons.find(button=>button.text()==='删除媒体')!
    await caption.trigger('click');await wrapper.vm.$nextTick()
    await deletion.trigger('click');await wrapper.vm.$nextTick()
    expect(update).toHaveBeenCalledTimes(1)
    expect(remove).not.toHaveBeenCalled()
    expect(classRecordsApi.get).toHaveBeenCalledTimes(2)
    expect(caption.attributes('disabled')).toBeDefined()
    expect(deletion.attributes('disabled')).toBeDefined()
    updateGate.resolve(media('51',{caption:'新说明'}));await flushPromises()
  })

  it('accepts exactly 10 MiB, rejects larger files, and never queues beyond 20 total items',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue(record())
    const upload=vi.spyOn(classMediaApi,'upload').mockResolvedValue(media())
    const wrapper=mount(ClassRecordMediaUploader,{props:{recordId:'91',existingCount:19},global:{plugins:[pinia()]}})
    const input=wrapper.get('input[type="file"]')
    const exact=new File(['ok'],'exact.png',{type:'image/png'})
    const tooLarge=new File(['ok'],'large.png',{type:'image/png'})
    Object.defineProperty(exact,'size',{value:10*1024*1024})
    Object.defineProperty(tooLarge,'size',{value:10*1024*1024+1})
    const overflow=new File(['ok'],'overflow.png',{type:'image/png'})
    Object.defineProperty(input.element,'files',{configurable:true,value:[exact,tooLarge,overflow]})
    await input.trigger('change')
    expect(wrapper.text()).toContain('单个文件不能超过 10 MiB')
    expect(wrapper.text()).toContain('每份档案最多添加 20 个媒体文件')
    await (wrapper.vm as unknown as {uploadAll:()=>Promise<unknown>}).uploadAll();await flushPromises()
    expect(upload).toHaveBeenCalledTimes(1)
    expect(upload).toHaveBeenCalledWith('91',exact)
    const second=new File(['ok'],'second.png',{type:'image/png'})
    Object.defineProperty(input.element,'files',{configurable:true,value:[second]})
    await input.trigger('change')
    expect(wrapper.text()).toContain('每份档案最多添加 20 个媒体文件')
    await (wrapper.vm as unknown as {uploadAll:()=>Promise<unknown>}).uploadAll();await flushPromises()
    expect(upload).toHaveBeenCalledTimes(1)
  })

  it('uses one uploader ownership check and one upload when upload-all is triggered concurrently',async()=>{
    const ownership=deferred<ClassRecord>()
    const get=vi.spyOn(classRecordsApi,'get').mockReturnValue(ownership.promise)
    const upload=vi.spyOn(classMediaApi,'upload').mockResolvedValue(media())
    const wrapper=mount(ClassRecordMediaUploader,{props:{recordId:'91'},global:{plugins:[pinia()]}})
    const input=wrapper.get('input[type="file"]'),file=new File(['ok'],'one.png',{type:'image/png'})
    Object.defineProperty(input.element,'files',{configurable:true,value:[file]});await input.trigger('change')
    const component=wrapper.vm as unknown as {uploadAll:()=>Promise<unknown>}
    const first=component.uploadAll(),second=component.uploadAll()
    expect(get).toHaveBeenCalledTimes(1)
    ownership.resolve(record());await Promise.all([first,second]);await flushPromises()
    expect(upload).toHaveBeenCalledTimes(1)
  })

  it('does not render another trainer record or expose media writes',async()=>{
    vi.spyOn(classRecordsApi,'get').mockResolvedValue({...record(),status:'completed',trainer_id:'8'})
    vi.spyOn(classMediaApi,'list').mockResolvedValue([media()])
    vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([])
    const update=vi.spyOn(classMediaApi,'update'),remove=vi.spyOn(classMediaApi,'remove')
    const {wrapper}=await mountDetail();await flushPromises()
    expect(wrapper.text()).toContain('不在当前训练师范围')
    expect(wrapper.text()).not.toContain('主题91')
    expect(wrapper.text()).not.toContain('修订档案')
    expect(wrapper.text()).not.toContain('编辑说明')
    expect(wrapper.text()).not.toContain('删除媒体')
    expect(update).not.toHaveBeenCalled();expect(remove).not.toHaveBeenCalled()
  })
})
