import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { showToast } from 'vant'

import { studentFeedbacksApi, type StudentFeedback } from '@/api/modules/feedback'
import { mediaApi } from '@/api/modules/media'
import { studentsApi, type StudentProfile } from '@/api/modules/members'
import { stageReportsApi, type StageReport, type StageReportSnapshot } from '@/api/modules/reports'
import { useAuthStore } from '@/stores/auth'
import FeedbackInbox from '@/views/trainer/FeedbackInbox.vue'
import ReportList from '@/views/trainer/ReportList.vue'
import ReportForm from '@/views/trainer/ReportForm.vue'
import ReportDetail from '@/views/trainer/ReportDetail.vue'

const confirmDialog=vi.fn().mockResolvedValue(undefined)
vi.mock('vant',async importOriginal=>({...await importOriginal<typeof import('vant')>(),showToast:vi.fn(),showConfirmDialog:(...args:unknown[])=>confirmDialog(...args)}))

const student=(id='3',overrides:Partial<StudentProfile>={}):StudentProfile=>({id,company_id:'1',account:{id:`a${id}`,mobile:`1380000000${id}`,name:`学员${id}`,avatar:'',status:'active'},home_store:{id:'11',name:'主门店'},primary_trainer:{id:'7',name:'林教练'},gender:'unspecified',birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'',preferred_style:'',status:'active',membership:{kind:'count',starts_on:'2026-01-01',expires_on:'2027-01-01',balance:8,validity_status:'active'},latest_assessment:null,latest_class_date:null,created_at:'',updated_at:'',...overrides})
const snapshot=(overrides:Partial<StageReportSnapshot>={}):StageReportSnapshot=>({schema_version:1,generated_at:'2026-08-27T08:00:00Z',period:{start_date:'2026-08-01',end_date:'2026-08-27'},total_sessions:2,attendance:{present:1,late:1,absent:0,leave:0,total:2,attendance_rate:100},rating_trend:[{date:'2026-08-12',rating:4}],assessment_comparison:{before:{id:'51',assess_date:'2026-08-01',height:165,weight:55,posture_spine:'中立',posture_pelvis:'稳定',posture_shoulder:'平衡',flexibility_score:70,core_strength_score:65,photos:['media:before'],notes:'期初'},after:{id:'52',assess_date:'2026-08-27',height:165,weight:54,posture_spine:'改善',posture_pelvis:'稳定',posture_shoulder:'平衡',flexibility_score:80,core_strength_score:75,photos:['media:after'],notes:'期末'}},feedback_distribution:{easy:1,moderate:1,hard:0,total:2},trainer_comment_summary:[{class_record_id:'81',date:'2026-08-12',trainer_id:'7',trainer_name:'林教练',comment:'核心稳定'}],student_feedback_summary:[{feedback_id:'91',class_record_id:'81',date:'2026-08-12',feeling:'moderate',improvement_note:'呼吸顺畅',comment:'强度合适'}],...overrides})
const report=(id='8',overrides:Partial<StageReport>={}):StageReport=>({id,company_id:'1',student_id:'3',student:{id:'3',name:'学员3',mobile:'13800000003'},generated_by_id:'7',generated_by:{id:'7',name:'林教练'},version:1,start_date:'2026-08-01',end_date:'2026-08-27',snapshot:snapshot(),trainer_comment:'保持练习',next_stage_advice:'稳定呼吸',status:'draft',published_at:null,created_at:'2026-08-27T08:00:00Z',updated_at:'2026-08-27T08:00:00Z',...overrides})
const feedback=(id='9',overrides:Partial<StudentFeedback>={}):StudentFeedback=>({id,company_id:'1',class_record_id:'81',class_record:{id:'81',class_date:'2026-08-12',theme:'核心课',trainer_id:'7',trainer_name:'林教练'},student_id:'3',student:{id:'3',name:'学员3',mobile:'13800000003'},feeling:'moderate',improvement_note:'呼吸顺畅',comment:'强度合适',photos:['media:feedback'],created_at:'',updated_at:'',...overrides})

type Role='super_admin'|'company_admin'|'store_manager'|'trainer'|'student'
function pinia(role:Role='trainer'){const value=createPinia();setActivePinia(value);useAuthStore(value).user={id:role==='trainer'?'7':'99',mobile:'13800000000',name:'用户',avatar:'',role,company_id:'1',primary_store_id:'11',status:'active'};return value}
async function render(component:object,path:string,role:Role='trainer'){
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/trainer/feedback',component:FeedbackInbox},{path:'/trainer/reports',component:ReportList},{path:'/trainer/reports/new',component:ReportForm},{path:'/trainer/reports/:id',component:ReportDetail},{path:'/done',component:{template:'<div>done</div>'}}]})
  await router.push(path);await router.isReady();const wrapper=mount(component,{global:{plugins:[pinia(role),router],stubs:{'van-loading':true}}});await flushPromises();return{wrapper,router}
}
function deferred<T>(){let resolve!:(value:T)=>void,reject!:(reason?:unknown)=>void;const promise=new Promise<T>((ok,no)=>{resolve=ok;reject=no});return{promise,resolve,reject}}

describe('F-TRAINER-06 feedback and stage reports',()=>{
  beforeEach(()=>{vi.restoreAllMocks();confirmDialog.mockReset().mockResolvedValue(undefined);vi.spyOn(studentsApi,'getList').mockResolvedValue([student()]);vi.spyOn(mediaApi,'getAccess').mockResolvedValue({reference:'media:x',purpose:'body_assessment',state:'available',object_id:51,content_type:'image/jpeg',file_size:1024,access_url:'blob:full',thumbnail_access_url:'blob:thumb',expires_at:new Date(Date.now()+20*60_000).toISOString()})})

  it.each(['super_admin','company_admin','store_manager','student'] as const)('performs zero business reads, writes and prints for %s',async role=>{
    const feedbackList=vi.spyOn(studentFeedbacksApi,'list'),reportList=vi.spyOn(stageReportsApi,'list'),get=vi.spyOn(stageReportsApi,'get'),preview=vi.spyOn(stageReportsApi,'preview'),create=vi.spyOn(stageReportsApi,'create'),update=vi.spyOn(stageReportsApi,'update'),refresh=vi.spyOn(stageReportsApi,'refresh'),publish=vi.spyOn(stageReportsApi,'publish'),print=vi.spyOn(window,'print').mockImplementation(()=>{})
    for(const [component,path] of [[FeedbackInbox,'/trainer/feedback'],[ReportList,'/trainer/reports'],[ReportForm,'/trainer/reports/new'],[ReportDetail,'/trainer/reports/8']] as const){const {wrapper}=await render(component,path,role);for(const name of ['load','preview','save','refresh','publish','printReport']){const fn=(wrapper.vm as Record<string,unknown>)[name];if(typeof fn==='function')await (fn as ()=>Promise<unknown>)()}wrapper.unmount()}
    expect(feedbackList).not.toHaveBeenCalled();expect(reportList).not.toHaveBeenCalled();expect(get).not.toHaveBeenCalled();expect(studentsApi.getList).not.toHaveBeenCalled();expect(preview).not.toHaveBeenCalled();expect(create).not.toHaveBeenCalled();expect(update).not.toHaveBeenCalled();expect(refresh).not.toHaveBeenCalled();expect(publish).not.toHaveBeenCalled();expect(mediaApi.getAccess).not.toHaveBeenCalled();expect(print).not.toHaveBeenCalled()
  })

  it('filters malformed and duplicate feedback, sends exact filters, and isolates private image failure',async()=>{
    vi.mocked(mediaApi.getAccess).mockRejectedValue(new Error('expired'))
    const list=vi.spyOn(studentFeedbacksApi,'list').mockResolvedValue([feedback(),feedback('10'),feedback('11',{company_id:'2'}),feedback('12',{student_id:'4'}),feedback('13',{class_record:{...feedback().class_record,id:'99'}}),feedback('14',{feeling:'secret' as never}),feedback('15',{class_record:{...feedback().class_record,trainer_id:'8'},student_id:'4',student:{id:'4',name:'越界',mobile:''}})])
    const {wrapper}=await render(FeedbackInbox,'/trainer/feedback')
    expect(wrapper.text()).not.toContain('强度合适')
    expect(wrapper.text()).toContain('反馈数据存在异常')
    expect(wrapper.text()).not.toContain('越界')
    await wrapper.get('[data-testid="feedback-student"]').setValue('3');await wrapper.get('[data-testid="feedback-feeling"]').setValue('moderate');await wrapper.get('[data-testid="feedback-has-photos"]').setValue('true');await wrapper.get('[data-testid="feedback-scope"]').setValue('mine');await wrapper.get('[data-testid="feedback-search"]').trigger('click');await flushPromises()
    expect(list).toHaveBeenLastCalledWith({student_id:3,trainer_id:7,feeling:'moderate',has_photos:true})
    list.mockResolvedValue([feedback('16')]);await (wrapper.vm as unknown as {load:()=>Promise<boolean>}).load();await flushPromises();expect(wrapper.text()).toContain('图片不可用，点击重试');expect(wrapper.text()).toContain('强度合适')
  })

  it('keeps only current-student reports while allowing a historical generator only when published',async()=>{
    const list=vi.spyOn(stageReportsApi,'list').mockResolvedValue([report('8'),report('9',{status:'published',published_at:'2026-08-27T09:00:00Z',generated_by_id:'6',generated_by:{id:'6',name:'历史教练'}}),report('10',{generated_by_id:'6'}),report('11',{company_id:'2'}),report('12',{student_id:'4'}),report('13',{status:'mystery' as never}),report('14',{version:0})])
    const {wrapper}=await render(ReportList,'/trainer/reports')
    expect(wrapper.text()).toContain('历史教练');expect(wrapper.text()).toContain('报告工作区');for(const hidden of ['报告10','报告11','报告12','报告13','报告14'])expect(wrapper.text()).not.toContain(hidden)
    await wrapper.get('[data-testid="report-student"]').setValue('3');await wrapper.get('[data-testid="report-status"]').setValue('published');await wrapper.get('[data-testid="report-scope"]').setValue('mine');await wrapper.get('[data-testid="report-search"]').trigger('click');await flushPromises();expect(list).toHaveBeenLastCalledWith({student_id:3,trainer_id:7,status:'published'})
  })

  it('makes only the latest report filter response visible',async()=>{
    const first=deferred<StageReport[]>(),second=deferred<StageReport[]>();const list=vi.spyOn(stageReportsApi,'list').mockResolvedValueOnce([])
    const {wrapper}=await render(ReportList,'/trainer/reports');list.mockReset().mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise)
    const vm=wrapper.vm as unknown as {load:()=>Promise<boolean>};const old=vm.load(),fresh=vm.load();second.resolve([report('22',{student:{id:'3',name:'最新报告',mobile:''}})]);await fresh;first.resolve([report('21',{student:{id:'3',name:'旧报告',mobile:''}})]);await old;await flushPromises();expect(wrapper.text()).toContain('最新报告');expect(wrapper.text()).not.toContain('旧报告')
  })

  it('rereads T16 with authoritative all-student filters when the selected student leaves the reference set',async()=>{
    const stale=deferred<StudentFeedback[]>();vi.mocked(studentsApi.getList).mockReset().mockResolvedValueOnce([student()]).mockResolvedValueOnce([student('4')]);const list=vi.spyOn(studentFeedbacksApi,'list').mockResolvedValueOnce([]).mockReturnValueOnce(stale.promise).mockResolvedValueOnce([feedback('20',{student_id:'4',student:{id:'4',name:'最新全部反馈',mobile:''},class_record:{...feedback().class_record,trainer_id:'7'}})])
    const {wrapper}=await render(FeedbackInbox,'/trainer/feedback');await wrapper.get('[data-testid="feedback-student"]').setValue('3');const old=(wrapper.vm as unknown as {load:()=>Promise<boolean>}).load();await flushPromises();await (wrapper.vm as unknown as {loadStudents:()=>Promise<boolean>}).loadStudents();await flushPromises();expect(list).toHaveBeenLastCalledWith();stale.resolve([feedback('21',{student:{id:'3',name:'旧学员筛选',mobile:''}})]);await old;await flushPromises();expect(wrapper.text()).toContain('最新全部反馈');expect(wrapper.text()).not.toContain('旧学员筛选');expect((wrapper.get('[data-testid="feedback-student"]').element as HTMLSelectElement).value).toBe('')
  })

  it('rereads T17 with authoritative all-student filters when the selected student leaves the reference set',async()=>{
    const stale=deferred<StageReport[]>();vi.mocked(studentsApi.getList).mockReset().mockResolvedValueOnce([student()]).mockResolvedValueOnce([student('4')]);const list=vi.spyOn(stageReportsApi,'list').mockResolvedValueOnce([]).mockReturnValueOnce(stale.promise).mockResolvedValueOnce([report('20',{student_id:'4',student:{id:'4',name:'最新全部报告',mobile:''}})])
    const {wrapper}=await render(ReportList,'/trainer/reports');await wrapper.get('[data-testid="report-student"]').setValue('3');const old=(wrapper.vm as unknown as {load:()=>Promise<boolean>}).load();await flushPromises();await (wrapper.vm as unknown as {loadStudents:()=>Promise<boolean>}).loadStudents();await flushPromises();expect(list).toHaveBeenLastCalledWith();stale.resolve([report('21',{student:{id:'3',name:'旧学员报告',mobile:''}})]);await old;await flushPromises();expect(wrapper.text()).toContain('最新全部报告');expect(wrapper.text()).not.toContain('旧学员报告');expect((wrapper.get('[data-testid="report-student"]').element as HTMLSelectElement).value).toBe('')
  })

  it('blocks injected students and stale previews while sending exact preview identity',async()=>{
    const old=deferred<StageReportSnapshot>(),fresh=deferred<StageReportSnapshot>();const preview=vi.spyOn(stageReportsApi,'preview').mockReturnValueOnce(old.promise).mockReturnValueOnce(fresh.promise);const create=vi.spyOn(stageReportsApi,'create')
    const {wrapper}=await render(ReportForm,'/trainer/reports/new');const vm=wrapper.vm as unknown as {form:{student_id:string;start_date:string;end_date:string};preview:()=>Promise<void>;save:()=>Promise<void>}
    Object.assign(vm.form,{student_id:'999',start_date:'2026-08-01',end_date:'2026-08-27'});await vm.preview();await vm.save();Object.assign(vm.form,{student_id:'3',start_date:'invalid',end_date:'2099-01-01'});await vm.preview();await vm.save();expect(preview).not.toHaveBeenCalled();expect(create).not.toHaveBeenCalled()
    Object.assign(vm.form,{student_id:'3',start_date:'2026-08-01',end_date:'2026-08-27'});const p1=vm.preview();await flushPromises();vm.form.end_date='2026-08-26';const p2=vm.preview();fresh.resolve(snapshot({total_sessions:3,period:{start_date:'2026-08-01',end_date:'2026-08-26'}}));await p2;old.resolve(snapshot({total_sessions:99}));await p1;await flushPromises();expect(preview).toHaveBeenNthCalledWith(1,{student_id:3,start_date:'2026-08-01',end_date:'2026-08-27'});expect(wrapper.text()).toContain('总课次3');expect(wrapper.text()).not.toContain('99')
  })

  it('rechecks the student and accepts only an exact valid create response',async()=>{
    const students=vi.spyOn(studentsApi,'getList').mockResolvedValue([student()]);const create=vi.spyOn(stageReportsApi,'create').mockResolvedValue(report('8'));const {wrapper,router}=await render(ReportForm,'/trainer/reports/new');const vm=wrapper.vm as unknown as {form:{student_id:string;start_date:string;end_date:string;trainer_comment:string;next_stage_advice:string};save:()=>Promise<void>};Object.assign(vm.form,{student_id:'3',start_date:'2026-08-01',end_date:'2026-08-27',trainer_comment:'  总结  ',next_stage_advice:'  建议  '});const beforeSave=students.mock.calls.length;await vm.save();const createOrder=create.mock.invocationCallOrder[0];expect(students.mock.invocationCallOrder.slice(beforeSave).filter(order=>order<createOrder)).toHaveLength(1);expect(create).toHaveBeenCalledWith({student_id:3,start_date:'2026-08-01',end_date:'2026-08-27',trainer_comment:'总结',next_stage_advice:'建议'});expect(router.currentRoute.value.path).toBe('/trainer/reports/8')
    await router.push('/trainer/reports/new');await flushPromises();create.mockResolvedValue(report('99',{company_id:'2'}));Object.assign(vm.form,{student_id:'3',start_date:'2026-08-01',end_date:'2026-08-27',trainer_comment:'总结',next_stage_advice:'建议'});await vm.save();await flushPromises();expect(wrapper.text()).toContain('保存结果无法确认');expect(showToast).toHaveBeenCalledTimes(1)
  })

  it('edits with report and student preflight, changed-only patch, and three-way convergence',async()=>{
    const initial=report('8',{trainer_comment:'A',next_stage_advice:'原建议'}),concurrent=report('8',{trainer_comment:'B',next_stage_advice:'原建议'});const get=vi.spyOn(stageReportsApi,'get').mockResolvedValueOnce(initial).mockResolvedValueOnce(concurrent).mockResolvedValueOnce(concurrent);const update=vi.spyOn(stageReportsApi,'update').mockResolvedValue(report('8',{trainer_comment:'B',next_stage_advice:'新建议'}));vi.spyOn(studentsApi,'getList').mockResolvedValue([student()])
    const {wrapper}=await render(ReportForm,'/trainer/reports/new?edit=8');const vm=wrapper.vm as unknown as {form:{trainer_comment:string;next_stage_advice:string};save:()=>Promise<void>;dirty:boolean};await vm.save();expect(update).not.toHaveBeenCalled();expect(vm.form.trainer_comment).toBe('B');vm.form.next_stage_advice='新建议';await vm.save();expect(get).toHaveBeenCalledTimes(3);expect(update).toHaveBeenCalledWith('8',{next_stage_advice:'新建议'});expect((update.mock.calls[0][1] as object)).not.toHaveProperty('student_id')
  })

  it('clears report form facts across route identities while same-route retry preserves dirty',async()=>{
    vi.spyOn(stageReportsApi,'get').mockImplementation(id=>Promise.resolve(report(id,{trainer_comment:`报告${id}`})));const {wrapper,router}=await render(ReportForm,'/trainer/reports/new?edit=8');const vm=wrapper.vm as unknown as {form:{trainer_comment:string};dirty:boolean;initialize:()=>Promise<void>};const textarea=wrapper.findAll('textarea')[0];await textarea.setValue('草稿A');expect(vm.dirty).toBe(true);await vm.initialize();await flushPromises();expect(vm.form.trainer_comment).toBe('草稿A');vi.spyOn(window,'confirm').mockReturnValue(true);await router.push('/trainer/reports/new?edit=9');await flushPromises();expect(vm.form.trainer_comment).toBe('报告9');expect(vm.form.trainer_comment).not.toBe('草稿A')
  })

  it('locks report fields while a save response is in flight so a late response cannot overwrite new edits',async()=>{
    const saved=deferred<StageReport>();vi.spyOn(stageReportsApi,'get').mockResolvedValue(report('8'));vi.spyOn(stageReportsApi,'update').mockReturnValue(saved.promise);const {wrapper}=await render(ReportForm,'/trainer/reports/new?edit=8');await wrapper.get('[data-testid="report-advice"]').setValue('本次保存');const pending=(wrapper.vm as unknown as {save:()=>Promise<void>}).save();await flushPromises();expect(wrapper.get('[data-testid="report-advice"]').attributes('disabled')).toBeDefined();saved.resolve(report('8',{next_stage_advice:'本次保存'}));await pending
  })

  it('rejects a new-report save response after route reuse has moved the form to edit B',async()=>{
    const savedA=deferred<StageReport>();vi.spyOn(stageReportsApi,'get').mockImplementation(id=>Promise.resolve(report(id,{trainer_comment:`报告${id}`})));vi.spyOn(stageReportsApi,'create').mockReturnValue(savedA.promise);const {wrapper,router}=await render(ReportForm,'/trainer/reports/new');Object.assign((wrapper.vm as unknown as {form:Record<string,string>}).form,{student_id:'3',start_date:'2026-08-01',end_date:'2026-08-27',trainer_comment:'保存A'});const pending=(wrapper.vm as unknown as {save:()=>Promise<void>}).save();await flushPromises();vi.spyOn(window,'confirm').mockReturnValue(true);await router.push('/trainer/reports/new?edit=9');await flushPromises();savedA.resolve(report('8',{trainer_comment:'保存A'}));await pending;await flushPromises();expect(router.currentRoute.value.fullPath).toBe('/trainer/reports/new?edit=9');expect((wrapper.get('[data-testid="report-comment"]').element as HTMLTextAreaElement).value).toBe('报告9')
  })

  it('clears A immediately on detail route reuse and allows historical-generator published reports',async()=>{
    const next=deferred<StageReport>();vi.spyOn(stageReportsApi,'get').mockResolvedValueOnce(report('8')).mockReturnValueOnce(next.promise);const {wrapper,router}=await render(ReportDetail,'/trainer/reports/8');expect(wrapper.text()).toContain('学员3');await router.push('/trainer/reports/9');await flushPromises();expect(wrapper.text()).not.toContain('学员3');next.resolve(report('9',{status:'published',published_at:'2026-08-27T09:00:00Z',generated_by_id:'6',generated_by:{id:'6',name:'历史教练'}}));await flushPromises();expect(wrapper.text()).toContain('历史教练');expect(wrapper.text()).not.toContain('编辑草稿')
  })

  it('locks refresh and publish before confirmation, rechecks facts, and sends only one empty-body action',async()=>{
    const hold=deferred<void>();confirmDialog.mockReturnValue(hold.promise);const get=vi.spyOn(stageReportsApi,'get').mockResolvedValue(report());const refresh=vi.spyOn(stageReportsApi,'refresh').mockResolvedValue(report()),publish=vi.spyOn(stageReportsApi,'publish').mockResolvedValue(report('8',{status:'published',published_at:'2026-08-27T09:00:00Z'}));const {wrapper}=await render(ReportDetail,'/trainer/reports/8');const vm=wrapper.vm as unknown as {publish:()=>Promise<void>;refresh:()=>Promise<void>};const one=vm.publish(),two=vm.publish();await vm.refresh();expect(confirmDialog).toHaveBeenCalledTimes(1);expect(refresh).not.toHaveBeenCalled();hold.resolve();await Promise.all([one,two]);expect(get).toHaveBeenCalledTimes(2);expect(publish).toHaveBeenCalledTimes(1)
  })

  it('releases the shared action lock after cancelling publish and never prints a draft',async()=>{
    confirmDialog.mockRejectedValueOnce(new Error('cancelled')).mockResolvedValueOnce(undefined);vi.spyOn(stageReportsApi,'get').mockResolvedValue(report());const publish=vi.spyOn(stageReportsApi,'publish').mockResolvedValue(report('8',{status:'published',published_at:'2026-08-27T09:00:00Z'})),print=vi.spyOn(window,'print').mockImplementation(()=>{});const {wrapper}=await render(ReportDetail,'/trainer/reports/8');const vm=wrapper.vm as unknown as {publish:()=>Promise<void>;printReport:()=>void};await vm.publish();expect(publish).not.toHaveBeenCalled();vm.printReport();expect(print).not.toHaveBeenCalled();await vm.publish();expect(publish).toHaveBeenCalledTimes(1)
  })

  it('rejects an anomalous publish identity without replacing the draft or claiming success',async()=>{
    vi.spyOn(stageReportsApi,'get').mockResolvedValue(report());vi.spyOn(stageReportsApi,'publish').mockResolvedValue(report('8',{status:'published',published_at:'2026-08-27T09:00:00Z',generated_by_id:'6',generated_by:{id:'6',name:'异常人员'}}));const {wrapper}=await render(ReportDetail,'/trainer/reports/8');await (wrapper.vm as unknown as {publish:()=>Promise<void>}).publish();expect(wrapper.text()).toContain('发布结果无法确认');expect(wrapper.text()).toContain('发布报告');expect(wrapper.text()).not.toContain('异常人员');expect(showToast).not.toHaveBeenCalled()
  })

  it('keeps unknown backend messages, codes and html out of the visible error',async()=>{
    const failure=Object.assign(new Error('technical-secret'),{isAxiosError:true,response:{status:500,data:{error:{code:'internal_secret',message:'<img src=x onerror=secret>',details:{trace:'HTTP API OpenAPI'}}}}});vi.spyOn(studentFeedbacksApi,'list').mockRejectedValue(failure);const {wrapper}=await render(FeedbackInbox,'/trainer/feedback');expect(wrapper.text()).toContain('服务暂时不可用');for(const secret of ['technical-secret','internal_secret','onerror','HTTP API OpenAPI'])expect(wrapper.text()).not.toContain(secret)
  })

  it('rejects anomalous action responses and converges a conflict to published',async()=>{
    const get=vi.spyOn(stageReportsApi,'get').mockResolvedValueOnce(report()).mockResolvedValueOnce(report()).mockResolvedValueOnce(report('8',{status:'published',published_at:'2026-08-27T09:00:00Z'}));vi.spyOn(stageReportsApi,'refresh').mockResolvedValue(report('99',{company_id:'2',snapshot:snapshot({total_sessions:99})}));const conflict=Object.assign(new Error('conflict'),{isAxiosError:true,response:{status:409,data:{error:{code:'stage_report_version_conflict',message:'secret'}}}});vi.spyOn(stageReportsApi,'publish').mockRejectedValue(conflict)
    const {wrapper}=await render(ReportDetail,'/trainer/reports/8');await (wrapper.vm as unknown as {refresh:()=>Promise<void>}).refresh();expect(wrapper.text()).not.toContain('99');expect(showToast).not.toHaveBeenCalled();await (wrapper.vm as unknown as {publish:()=>Promise<void>}).publish();await flushPromises();expect(wrapper.text()).toContain('已发布');expect(wrapper.text()).not.toContain('发布报告')
  })

  it('renders the complete frozen snapshot with private photos and prints published reports only',async()=>{
    vi.spyOn(stageReportsApi,'get').mockResolvedValue(report('8',{status:'published',published_at:'2026-08-27T09:00:00Z'}));const print=vi.spyOn(window,'print').mockImplementation(()=>{});const {wrapper}=await render(ReportDetail,'/trainer/reports/8');for(const text of ['2026-08-27T08:00:00Z','期初','期末','165','55','中立','70','65','核心稳定','呼吸顺畅','强度合适','2026-08-27T09:00:00Z'])expect(wrapper.text()).toContain(text);expect(mediaApi.getAccess).toHaveBeenCalledTimes(2);await wrapper.get('[data-testid="print-report"]').trigger('click');expect(print).toHaveBeenCalledTimes(1)
  })

  it('isolates malformed frozen snapshot sections while preserving the valid report and safe sections',async()=>{
    const malformed=snapshot() as StageReportSnapshot & {rating_trend:unknown[]};malformed.rating_trend=[{date:'2026-08-12',rating:99,comment:'<img onerror=technical-secret>'}];malformed.assessment_comparison.before={...malformed.assessment_comparison.before!,photos:['https://public.invalid/secret']};malformed.trainer_comment_summary=[{class_record_id:'internal-record-secret',date:'2026-08-12',trainer_id:'internal-trainer-secret',trainer_name:'异常',comment:'<script>technical-code</script>'}]
    vi.spyOn(stageReportsApi,'get').mockResolvedValue(report('8',{status:'published',published_at:'2026-08-27T09:00:00Z',snapshot:malformed as StageReportSnapshot}));const print=vi.spyOn(window,'print').mockImplementation(()=>{});const {wrapper}=await render(ReportDetail,'/trainer/reports/8');for(const visible of ['学员3','总课次2','出勤 1','轻松 1','期末','呼吸顺畅','保持练习'])expect(wrapper.text()).toContain(visible);expect(wrapper.text()).toContain('部分评分数据无法显示');expect(wrapper.text()).toContain('部分体测数据无法显示');expect(wrapper.text()).toContain('部分训练评语无法显示');expect(wrapper.text()).toContain('快照数据不完整，暂不可打印');expect(wrapper.find('[data-testid="print-report"]').exists()).toBe(false);(wrapper.vm as unknown as {printReport:()=>void}).printReport();expect(print).not.toHaveBeenCalled();for(const hidden of ['public.invalid','internal-record-secret','internal-trainer-secret','technical-secret','technical-code','onerror','script'])expect(wrapper.text()).not.toContain(hidden)
  })
})
