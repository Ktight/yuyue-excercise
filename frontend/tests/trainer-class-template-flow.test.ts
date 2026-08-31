import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { showToast } from 'vant'

import { attendanceApi } from '@/api/modules/attendance'
import { courseTemplatesApi, schedulesApi, type CourseTemplate, type CourseSchedule } from '@/api/modules/courses'
import { classRecordsApi, classTemplatesApi, emptyPoseSequence, type ClassTemplate } from '@/api/modules/training'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import { useAuthStore } from '@/stores/auth'
import ClassTemplateForm from '@/views/trainer/ClassTemplateForm.vue'
import ClassTemplateList from '@/views/trainer/ClassTemplateList.vue'
import RecordForm from '@/views/trainer/RecordForm.vue'

const confirmDialog=vi.fn().mockResolvedValue(undefined)
vi.mock('vant',async importOriginal=>({...await importOriginal<typeof import('vant')>(),showToast:vi.fn(),showConfirmDialog:(...args:unknown[])=>confirmDialog(...args)}))

const pose={warmup:[{name:'猫牛式',duration:5,notes:'慢',variations:'',assists:''}],main:[],cooldown:[]}
const template=(id='11',overrides:Partial<ClassTemplate>={}):ClassTemplate=>({id,company_id:'1',creator_id:'7',creator_name:'林教练',name:`模板${id}`,scope:'personal',course_template_id:'31',course_template_name:'基础流瑜伽',pose_sequence:structuredClone(pose),notes_template:'稳定呼吸',status:'active',created_at:'',updated_at:'',...overrides})
const course=(id='31',overrides:Partial<CourseTemplate>={}):CourseTemplate=>({id,company_id:'1',name:`课程${id}`,category:'group',default_duration_minutes:60,default_capacity:10,difficulty:'beginner',description:'',cover:'',count_cost:1,stored_value_cost:1,status:'active',created_at:'',updated_at:'',...overrides})
function pinia(role:'super_admin'|'company_admin'|'store_manager'|'trainer'|'student'='trainer'){const value=createPinia();setActivePinia(value);useAuthStore(value).user={id:role==='trainer'?'7':'99',mobile:'13800000007',name:'用户',avatar:'',role,company_id:'1',primary_store_id:'11',status:'active'};return value}
async function render(component:object,path:string,role:Parameters<typeof pinia>[0]='trainer'){
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/trainer/class-templates',component:ClassTemplateList},
    {path:'/trainer/class-templates/new',name:'trainer-class-template-create',component:ClassTemplateForm},
    {path:'/trainer/class-templates/:id/edit',component:ClassTemplateForm},
    {path:'/trainer/records/create',name:'trainer-record-create',component:RecordForm},
    {path:'/trainer/records/:id',component:{template:'<div/>'}},
    {path:'/trainer/records',component:{template:'<div/>'}},
  ]});await router.push(path);await router.isReady();const wrapper=mount(component,{global:{plugins:[pinia(role),router]}});await flushPromises();return{wrapper,router}
}
function deferred<T>(){let resolve!:(value:T)=>void;const promise=new Promise<T>(r=>resolve=r);return{promise,resolve}}

describe('F-TRAINER-05 personal class templates',()=>{
  beforeEach(()=>{vi.restoreAllMocks();confirmDialog.mockReset().mockResolvedValue(undefined)})

  it.each(['super_admin','company_admin','store_manager','student'] as const)('does zero template and course reads or writes for %s',async role=>{
    const list=vi.spyOn(classTemplatesApi,'list'),get=vi.spyOn(classTemplatesApi,'get'),create=vi.spyOn(classTemplatesApi,'create'),update=vi.spyOn(classTemplatesApi,'update'),remove=vi.spyOn(classTemplatesApi,'remove'),courses=vi.spyOn(courseTemplatesApi,'getList')
    const one=await render(ClassTemplateList,'/trainer/class-templates',role);one.wrapper.unmount()
    const two=await render(ClassTemplateForm,'/trainer/class-templates/11/edit',role);await (two.wrapper.vm as unknown as {save:()=>Promise<void>}).save();two.wrapper.unmount()
    expect(list).not.toHaveBeenCalled();expect(get).not.toHaveBeenCalled();expect(create).not.toHaveBeenCalled();expect(update).not.toHaveBeenCalled();expect(remove).not.toHaveBeenCalled();expect(courses).not.toHaveBeenCalled()
  })

  it('keeps only own personal and active same-company shared templates and uses real course names',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course(),course('32',{company_id:'2'}),course('33',{status:'disabled'})])
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([
      template('11'),template('12',{creator_id:'8'}),template('13',{company_id:'2'}),template('14',{scope:'company_shared',creator_id:'8'}),template('15',{scope:'company_shared',status:'disabled'}),template('16',{scope:'company_shared',company_id:'2'}),template('17',{scope:'mystery' as never}),
    ])
    const {wrapper}=await render(ClassTemplateList,'/trainer/class-templates')
    expect(wrapper.text()).toContain('模板11');expect(wrapper.text()).toContain('模板14')
    for(const hidden of ['模板12','模板13','模板15','模板16','模板17'])expect(wrapper.text()).not.toContain(hidden)
    expect(wrapper.text()).not.toContain('课程编号');expect(wrapper.find('[data-testid="course-filter"]').text()).toContain('课程31');expect(wrapper.find('[data-testid="course-filter"]').text()).not.toContain('课程32')
  })

  it('keeps list and course failures isolated and makes the latest filter request win',async()=>{
    const first=deferred<ClassTemplate[]>()
    vi.spyOn(courseTemplatesApi,'getList').mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce([course()])
    vi.spyOn(classTemplatesApi,'list').mockReturnValueOnce(first.promise).mockResolvedValue([])
    const pending=render(ClassTemplateList,'/trainer/class-templates');await flushPromises();first.resolve([template('11')]);const {wrapper}=await pending;await flushPromises()
    expect(wrapper.text()).toContain('模板11');expect(wrapper.text()).toContain('课程选项暂时无法读取')
    await wrapper.get('[data-testid="retry-courses"]').trigger('click');await flushPromises();expect(wrapper.text()).toContain('课程31')
    const calls=vi.spyOn(classTemplatesApi,'list');const old=deferred<ClassTemplate[]>(),fresh=deferred<ClassTemplate[]>();calls.mockReset().mockReturnValueOnce(old.promise).mockReturnValueOnce(fresh.promise)
    const vm=wrapper.vm as unknown as {load:()=>Promise<boolean>};const oldLoad=vm.load(),freshLoad=vm.load();fresh.resolve([template('22')]);await freshLoad;old.resolve([template('21')]);await oldLoad;await flushPromises();expect(wrapper.text()).toContain('模板22');expect(wrapper.text()).not.toContain('模板21')
  })

  it('creates an exact personal body and rejects an injected cross-company course',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course(),course('32',{company_id:'2'})]);const create=vi.spyOn(classTemplatesApi,'create').mockResolvedValue(template())
    const {wrapper}=await render(ClassTemplateForm,'/trainer/class-templates/new')
    await wrapper.get('[data-testid="template-name"]').setValue('  个人流动  ');await wrapper.get('[data-testid="course-select"]').setValue('31');await wrapper.get('button[data-testid="add-warmup"]').trigger('click')
    const poseInputs=wrapper.findAll('.pose-row input');await poseInputs[0].setValue('战士式');await poseInputs[1].setValue('6');await wrapper.get('[data-testid="notes-template"]').setValue('  关注呼吸  ');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(create).toHaveBeenCalledWith({name:'个人流动',scope:'personal',course_template_id:31,pose_sequence:{warmup:[{name:'战士式',duration:6,notes:'',variations:'',assists:''}],main:[],cooldown:[]},notes_template:'关注呼吸'})
    expect(create.mock.calls[0][0]).not.toHaveProperty('company_id');expect(create.mock.calls[0][0]).not.toHaveProperty('status')
    create.mockClear();(wrapper.vm as unknown as {form:{course_template_id:string}}).form.course_template_id='32';await (wrapper.vm as unknown as {save:()=>Promise<void>}).save();expect(create).not.toHaveBeenCalled()
  })

  it('re-reads an owned personal template and patches changed fields only',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course()]);const get=vi.spyOn(classTemplatesApi,'get').mockResolvedValue(template());const update=vi.spyOn(classTemplatesApi,'update').mockResolvedValue(template('11',{name:'新名称'}))
    const {wrapper}=await render(ClassTemplateForm,'/trainer/class-templates/11/edit')
    await wrapper.get('form').trigger('submit');await flushPromises();expect(update).not.toHaveBeenCalled()
    await wrapper.get('[data-testid="template-name"]').setValue('新名称');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(get).toHaveBeenCalledTimes(3);expect(update).toHaveBeenCalledWith('11',{name:'新名称'})
  })

  it('converges a zero-patch save to the latest server baseline before a later notes-only save',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course()])
    const initial=template('11',{name:'A',notes_template:'原评语'})
    const concurrent=template('11',{name:'B',notes_template:'原评语'})
    vi.spyOn(classTemplatesApi,'get').mockResolvedValueOnce(initial).mockResolvedValueOnce(concurrent).mockResolvedValueOnce(concurrent)
    const update=vi.spyOn(classTemplatesApi,'update').mockResolvedValue(template('11',{name:'B',notes_template:'只改评语'}))
    const {wrapper}=await render(ClassTemplateForm,'/trainer/class-templates/11/edit')

    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(update).not.toHaveBeenCalled()
    expect((wrapper.get('[data-testid="template-name"]').element as HTMLInputElement).value).toBe('B')

    await wrapper.get('[data-testid="notes-template"]').setValue('只改评语')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(update).toHaveBeenCalledTimes(1)
    expect(update).toHaveBeenCalledWith('11',{notes_template:'只改评语'})
  })

  it('invalidates an in-flight removed-course filter and finishes with an unfiltered list',async()=>{
    const courseList=vi.spyOn(courseTemplatesApi,'getList').mockResolvedValueOnce([course()])
    const list=vi.spyOn(classTemplatesApi,'list').mockResolvedValueOnce([])
    const {wrapper}=await render(ClassTemplateList,'/trainer/class-templates')
    await wrapper.get('[data-testid="course-filter"]').setValue('31')

    const old=deferred<ClassTemplate[]>(),fresh=deferred<ClassTemplate[]>()
    list.mockReset().mockReturnValueOnce(old.promise).mockReturnValueOnce(fresh.promise)
    courseList.mockReset().mockResolvedValue([])
    const vm=wrapper.vm as unknown as {load:()=>Promise<boolean>;loadCourses:()=>Promise<boolean>}
    const oldLoad=vm.load();await flushPromises()
    expect(list).toHaveBeenNthCalledWith(1,{course_template_id:31})
    await vm.loadCourses();await flushPromises()
    expect(list).toHaveBeenNthCalledWith(2,{})

    fresh.resolve([template('22',{course_template_id:null,course_template_name:''})]);await flushPromises()
    old.resolve([template('21')]);await oldLoad;await flushPromises()
    expect((wrapper.get('[data-testid="course-filter"]').element as HTMLSelectElement).value).toBe('')
    expect(wrapper.text()).toContain('模板22')
    expect(wrapper.text()).not.toContain('模板21')
  })

  it('blocks an edit when the write preflight changes owner and keeps the draft',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course()]);vi.spyOn(classTemplatesApi,'get').mockResolvedValueOnce(template()).mockResolvedValueOnce(template('11',{creator_id:'8'}));const update=vi.spyOn(classTemplatesApi,'update')
    const {wrapper}=await render(ClassTemplateForm,'/trainer/class-templates/11/edit');await wrapper.get('[data-testid="template-name"]').setValue('未保存名称');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(update).not.toHaveBeenCalled();expect((wrapper.get('[data-testid="template-name"]').element as HTMLInputElement).value).toBe('未保存名称');expect(wrapper.text()).toContain('当前输入已保留但不能继续保存')
  })

  it('re-reads before status and delete, and cancellation performs no detail/delete request',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course()]);vi.spyOn(classTemplatesApi,'list').mockResolvedValue([template('11'),template('12',{status:'disabled'})]);const get=vi.spyOn(classTemplatesApi,'get').mockImplementation(id=>Promise.resolve(template(id,{status:id==='12'?'disabled':'active'})));const update=vi.spyOn(classTemplatesApi,'update').mockResolvedValue(template('11',{status:'disabled'}));const remove=vi.spyOn(classTemplatesApi,'remove').mockResolvedValue()
    const {wrapper}=await render(ClassTemplateList,'/trainer/class-templates');const rows=wrapper.findAll('article.row');await rows[0].findAll('button').find(b=>b.text()==='停用')!.trigger('click');await flushPromises();expect(get).toHaveBeenCalledWith('11');expect(update).toHaveBeenCalledWith('11',{status:'disabled'})
    confirmDialog.mockRejectedValueOnce(new Error('cancel'));get.mockClear();await rows[1].findAll('button').find(b=>b.text()==='删除')!.trigger('click');await flushPromises();expect(get).not.toHaveBeenCalled();expect(remove).not.toHaveBeenCalled()
    confirmDialog.mockResolvedValueOnce(undefined);await rows[1].findAll('button').find(b=>b.text()==='删除')!.trigger('click');await flushPromises();expect(get).toHaveBeenCalledWith('12');expect(remove).toHaveBeenCalledWith('12')
  })

  it('rejects an anomalous status response without rendering it or reporting success',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course()])
    vi.spyOn(classTemplatesApi,'list').mockResolvedValueOnce([template('11')]).mockRejectedValueOnce(new Error('refresh failed'))
    vi.spyOn(classTemplatesApi,'get').mockResolvedValue(template('11'))
    vi.spyOn(classTemplatesApi,'update').mockResolvedValue(template('99',{company_id:'2',name:'越界响应',status:'disabled'}))
    const {wrapper}=await render(ClassTemplateList,'/trainer/class-templates')
    await wrapper.findAll('article.row')[0].findAll('button').find(button=>button.text()==='停用')!.trigger('click');await flushPromises()
    expect(wrapper.text()).not.toContain('越界响应')
    expect(wrapper.text()).toContain('模板11')
    expect(wrapper.text()).toContain('写入结果无法确认')
    expect(showToast).not.toHaveBeenCalled()
  })

  it('rejects an anomalous edit response without hydrating it or reporting success',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course()])
    vi.spyOn(classTemplatesApi,'get').mockResolvedValue(template('11',{name:'原模板'}))
    vi.spyOn(classTemplatesApi,'update').mockResolvedValue(template('11',{company_id:'2',name:'越界响应'}))
    const {wrapper,router}=await render(ClassTemplateForm,'/trainer/class-templates/11/edit')
    await wrapper.get('[data-testid="template-name"]').setValue('用户草稿')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect((wrapper.get('[data-testid="template-name"]').element as HTMLInputElement).value).toBe('用户草稿')
    expect(wrapper.text()).not.toContain('越界响应')
    expect(wrapper.text()).toContain('写入结果无法确认')
    expect(showToast).not.toHaveBeenCalled()
    expect(router.currentRoute.value.path).toBe('/trainer/class-templates/11/edit')
  })

  it('clears edit A on route reuse while a same-route retry preserves draft and dirty',async()=>{
    vi.spyOn(courseTemplatesApi,'getList').mockResolvedValue([course()]);vi.spyOn(classTemplatesApi,'get').mockImplementation(id=>Promise.resolve(template(id,{name:`服务端${id}`})))
    const {wrapper,router}=await render(ClassTemplateForm,'/trainer/class-templates/11/edit');await wrapper.get('[data-testid="template-name"]').setValue('A草稿');expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(true)
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect((wrapper.get('[data-testid="template-name"]').element as HTMLInputElement).value).toBe('A草稿');expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(true)
    vi.spyOn(window,'confirm').mockReturnValue(true);await router.push('/trainer/class-templates/new');await flushPromises();expect((wrapper.get('[data-testid="template-name"]').element as HTMLInputElement).value).toBe('');expect((wrapper.vm as unknown as {dirty:boolean}).dirty).toBe(false)
  })

  it('copies a template into an independent record snapshot and clearing source keeps copied content',async()=>{
    vi.spyOn(classTemplatesApi,'list').mockResolvedValue([template()]);vi.spyOn(trainingPlansApi,'list').mockResolvedValue([])
    vi.spyOn(schedulesApi,'getDetail').mockResolvedValue({id:'21',company_id:'1',trainer_id:'7',trainer_name:'林教练',course_name:'流瑜伽',store_name:'主门店',room_name:'一号教室',starts_at:'2026-01-01T01:00:00Z',status:'published'} as CourseSchedule)
    vi.spyOn(attendanceApi,'getScheduleAttendances').mockResolvedValue([{id:'31',schedule_id:'21',student_id:'41',student_name:'小满',status:'present'}] as never);vi.spyOn(classRecordsApi,'list').mockResolvedValue([])
    const create=vi.spyOn(classRecordsApi,'create').mockResolvedValue({id:'91',schedule_id:'21',attendance_id:'31',status:'draft',media:[]} as never);vi.spyOn(classRecordsApi,'get').mockResolvedValue({id:'91',trainer_id:'7'} as never);const recordUpdate=vi.spyOn(classRecordsApi,'update'),updateTemplate=vi.spyOn(classTemplatesApi,'update')
    const {wrapper}=await render(RecordForm,'/trainer/records/create?attendance_id=31&schedule_id=21');const select=wrapper.get('select[data-testid="record-template-select"]');await select.setValue('11');expect(wrapper.text()).toContain('副本')
    await wrapper.find('.pose-row input').setValue('清除后保留');await select.setValue('');expect(wrapper.text()).toContain('保留已复制内容');expect((wrapper.find('.pose-row input').element as HTMLInputElement).value).toBe('清除后保留')
    await select.setValue('11');await wrapper.find('.pose-row input').setValue('已编辑副本');updateTemplate.mockResolvedValue(template('11',{name:'外部已改名'}));await classTemplatesApi.update('11',{name:'外部已改名'});expect((wrapper.find('.pose-row input').element as HTMLInputElement).value).toBe('已编辑副本')
    await wrapper.get('input[maxlength="200"]').setValue('快照课');await wrapper.get('form').trigger('submit');await flushPromises()
    const payload=create.mock.calls[0][0];expect(payload).toEqual(expect.objectContaining({source_template_id:11,pose_sequence:expect.objectContaining({warmup:[expect.objectContaining({name:'已编辑副本'})]}),trainer_notes:'稳定呼吸'}));expect(recordUpdate).not.toHaveBeenCalled()
  })
})
