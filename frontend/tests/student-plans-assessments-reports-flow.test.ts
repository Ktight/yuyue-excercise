import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { assessmentsApi, studentsApi, type Assessment, type StudentProfile } from '@/api/modules/members'
import { mediaApi } from '@/api/modules/media'
import { stageReportsApi, type StageReport } from '@/api/modules/reports'
import { trainingPlansApi, type TrainingPlan } from '@/api/modules/trainingPlans'
import { useAuthStore } from '@/stores/auth'
import PrivateMediaImage from '@/components/common/PrivateMediaImage.vue'
import AssessmentHistory from '@/views/student/AssessmentHistory.vue'
import ReportDetail from '@/views/student/ReportDetail.vue'
import ReportList from '@/views/student/ReportList.vue'
import TrainingPlanView from '@/views/student/TrainingPlan.vue'

vi.mock('@/api/modules/members', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/members')>()
  return { ...actual, studentsApi:{...actual.studentsApi,getList:vi.fn()}, assessmentsApi:{...actual.assessmentsApi,getList:vi.fn(),create:vi.fn(),update:vi.fn()} }
})
vi.mock('@/api/modules/media', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/media')>()
  return { ...actual, mediaApi:{...actual.mediaApi,getAccess:vi.fn()} }
})
vi.mock('@/api/modules/trainingPlans', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/trainingPlans')>()
  return { ...actual, trainingPlansApi:{...actual.trainingPlansApi,list:vi.fn(),get:vi.fn(),create:vi.fn(),update:vi.fn(),pause:vi.fn(),resume:vi.fn(),complete:vi.fn(),remove:vi.fn()} }
})
vi.mock('@/api/modules/reports', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/reports')>()
  return { ...actual, stageReportsApi:{...actual.stageReportsApi,list:vi.fn(),get:vi.fn(),preview:vi.fn(),create:vi.fn(),update:vi.fn(),refresh:vi.fn(),publish:vi.fn()} }
})

const profile:StudentProfile={id:'31',company_id:'2',account:{id:'9',mobile:'+8613800000000',name:'周同学',avatar:'',status:'active'},home_store:{id:'4',name:'滨江店'},primary_trainer:{id:'7',name:'林教练'},gender:'female',birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'改善肩颈',preferred_style:'哈他',status:'active',membership:{kind:'count',starts_on:'2026-01-01',expires_on:'2027-01-01',balance:12,validity_status:'active'},latest_assessment:null,latest_class_date:null,created_at:'2026-01-01T00:00:00Z',updated_at:'2026-08-01T00:00:00Z'}
const plan=(id='41'):TrainingPlan=>({id,company_id:'2',student_id:'31',student_name:'周同学',trainer_id:'7',trainer_name:'林教练',title:`规划${id}`,start_date:'2026-08-01',end_date:'2026-10-31',target_frequency_per_week:2,goal_description:'稳定练习',focus_tags:['核心','呼吸'],next_session_number:3,status:id==='41'?'active':'completed',progress:{target_sessions:28,completed_sessions:2,progress_percentage:7.1,average_rating:4.5,rating_trend:[{week_start:'2026-08-03',completed_sessions:2,average_rating:4.5}]},created_at:'2026-08-01T00:00:00Z',updated_at:'2026-08-20T00:00:00Z'})
const assessment=(id='51',date='2026-08-20'):Assessment=>({id,company_id:'2',student_id:'31',recorder:{id:'7',name:'林教练'},assess_date:date,height:168,weight:id==='51'?55:57,posture_spine:'中立',posture_pelvis:'稳定',posture_shoulder:'放松',flexibility_score:id==='51'?8:6,core_strength_score:id==='51'?7:5,photos:[`media:assessment-${id}`],notes:'状态稳定',created_at:`${date}T02:00:00Z`,updated_at:`${date}T02:00:00Z`})
const report=(id='61',version=2):StageReport=>({id,company_id:'2',student_id:'31',student:{id:'31',name:'周同学',mobile:'+8613800000000'},generated_by_id:'7',generated_by:{id:'7',name:'林教练'},version,start_date:'2026-08-01',end_date:'2026-08-27',snapshot:{schema_version:1,generated_at:'2026-08-27T12:00:00+08:00',period:{start_date:'2026-08-01',end_date:'2026-08-27'},total_sessions:3,attendance:{present:1,late:1,absent:1,leave:0,total:3,attendance_rate:66.7},rating_trend:[{date:'2026-08-10',rating:4}],assessment_comparison:{before:{id:'51',assess_date:'2026-08-01',height:168,weight:57,posture_spine:'中立',posture_pelvis:'稳定',posture_shoulder:'紧张',flexibility_score:6,core_strength_score:5,photos:['media:before'],notes:'期初'},after:{id:'52',assess_date:'2026-08-27',height:168,weight:55,posture_spine:'中立',posture_pelvis:'稳定',posture_shoulder:'放松',flexibility_score:8,core_strength_score:7,photos:['media:after'],notes:'期末'}},feedback_distribution:{easy:1,moderate:1,hard:0,total:2},trainer_comment_summary:[{class_record_id:'91',date:'2026-08-10',trainer_id:'7',trainer_name:'林教练',comment:'控制更稳定'}],student_feedback_summary:[{feedback_id:'81',class_record_id:'91',date:'2026-08-10',feeling:'moderate',improvement_note:'肩颈放松',comment:'节奏合适'}]},trainer_comment:'核心更稳定',next_stage_advice:'继续练习',status:'published',published_at:`2026-08-${version===2?'28':'27'}T12:30:00+08:00`,created_at:'2026-08-27T12:00:00+08:00',updated_at:'2026-08-28T12:30:00+08:00'})

function activate(role:'student'|'trainer'|'company_admin'|'store_manager'|'super_admin'='student'){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='token';auth.user={id:'9',mobile:'+8613800000000',name:'周同学',avatar:'',role,company_id:role==='super_admin'?null:'2',primary_store_id:'4',status:'active'};return pinia
}
async function detailRouter(id='61') { const router=createRouter({history:createMemoryHistory(),routes:[{path:'/student/reports/:id',component:ReportDetail},{path:'/student/reports',component:{template:'<div />'}}]});await router.push(`/student/reports/${id}`);await router.isReady();return router }

describe('F-STUDENT-05 growth facts',()=>{
  beforeEach(()=>{
    vi.clearAllMocks();activate();vi.mocked(studentsApi.getList).mockResolvedValue([profile]);vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment('51'),assessment('50','2026-07-10')]);vi.mocked(trainingPlansApi.list).mockResolvedValue([plan()]);vi.mocked(trainingPlansApi.get).mockResolvedValue({...plan(),linked_records:{total:0,limit:100,offset:0,results:[]}});vi.mocked(stageReportsApi.list).mockResolvedValue([report()]);vi.mocked(stageReportsApi.get).mockResolvedValue(report());vi.mocked(mediaApi.getAccess).mockImplementation(async reference=>({reference,purpose:'body_assessment',state:'available',object_id:1,content_type:'image/jpeg',file_size:20,access_url:`/private/${reference}`,thumbnail_access_url:`/private/thumb/${reference}`,expires_at:new Date(Date.now()+4*60_000).toISOString()}))
  })

  it.each(['super_admin','company_admin','store_manager','trainer'] as const)('blocks %s from all four reads and printing',async role=>{
    const pinia=activate(role),router=await detailRouter();const print=vi.spyOn(window,'print').mockImplementation(()=>{})
    const wrappers=[mount(TrainingPlanView,{global:{plugins:[pinia],stubs:{RouterLink:true}}}),mount(AssessmentHistory,{global:{plugins:[pinia],stubs:{RouterLink:true}}}),mount(ReportList,{global:{plugins:[pinia],stubs:{RouterLink:true}}}),mount(ReportDetail,{global:{plugins:[pinia,router]}})];await flushPromises()
    ;(wrappers[3].vm as unknown as {printReport:()=>void}).printReport()
    expect(trainingPlansApi.list).not.toHaveBeenCalled();expect(studentsApi.getList).not.toHaveBeenCalled();expect(stageReportsApi.list).not.toHaveBeenCalled();expect(stageReportsApi.get).not.toHaveBeenCalled();expect(print).not.toHaveBeenCalled()
  })

  it('keeps all four student pages read-only and rejects an invalid detail route before I/O',async()=>{
    const pinia=activate(),router=await detailRouter('0');mount(TrainingPlanView,{global:{plugins:[pinia],stubs:{RouterLink:true}}});mount(AssessmentHistory,{global:{plugins:[pinia],stubs:{RouterLink:true}}});mount(ReportList,{global:{plugins:[pinia],stubs:{RouterLink:true}}});const detail=mount(ReportDetail,{global:{plugins:[pinia,router]}});await flushPromises()
    expect(detail.text()).toContain('缺少有效报告编号');expect(stageReportsApi.get).not.toHaveBeenCalled();expect(trainingPlansApi.create).not.toHaveBeenCalled();expect(trainingPlansApi.update).not.toHaveBeenCalled();expect(trainingPlansApi.pause).not.toHaveBeenCalled();expect(trainingPlansApi.resume).not.toHaveBeenCalled();expect(trainingPlansApi.complete).not.toHaveBeenCalled();expect(trainingPlansApi.remove).not.toHaveBeenCalled();expect(assessmentsApi.create).not.toHaveBeenCalled();expect(assessmentsApi.update).not.toHaveBeenCalled();expect(stageReportsApi.preview).not.toHaveBeenCalled();expect(stageReportsApi.create).not.toHaveBeenCalled();expect(stageReportsApi.update).not.toHaveBeenCalled();expect(stageReportsApi.refresh).not.toHaveBeenCalled();expect(stageReportsApi.publish).not.toHaveBeenCalled()
  })

  it('S08 validates progress and consumes every linked-record page',async()=>{
    vi.mocked(trainingPlansApi.get).mockResolvedValueOnce({...plan(),linked_records:{total:3,limit:2,offset:0,results:[{id:'101',class_date:'2026-08-10',theme:'A',session_number:1,completion_rating:4,status:'completed'},{id:'102',class_date:'2026-08-11',theme:'B',session_number:2,completion_rating:null,status:'completed'}]}}).mockResolvedValueOnce({...plan(),linked_records:{total:3,limit:2,offset:2,results:[{id:'103',class_date:'2026-08-12',theme:'C',session_number:3,completion_rating:5,status:'completed'}]}})
    const wrapper=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:{props:['to'],template:'<a :data-to="to"><slot /></a>'}}}});await flushPromises()
    expect(trainingPlansApi.list).toHaveBeenCalledWith();expect(trainingPlansApi.get).toHaveBeenNthCalledWith(1,'41',{linked_records_limit:100,linked_records_offset:0});expect(trainingPlansApi.get).toHaveBeenNthCalledWith(2,'41',{linked_records_limit:2,linked_records_offset:2});expect(wrapper.text()).toContain('2026-08-03');expect(wrapper.text()).toContain('第 3 次')
    expect(trainingPlansApi.create).not.toHaveBeenCalled();expect(trainingPlansApi.update).not.toHaveBeenCalled();expect(trainingPlansApi.remove).not.toHaveBeenCalled()
  })

  it('S08 ignores a late selection and converges when the selected plan disappears',async()=>{
    const resolveA:{value?:(value:TrainingPlan)=>void}={};const pendingA=new Promise<TrainingPlan>(resolve=>resolveA.value=resolve)
    vi.mocked(trainingPlansApi.list).mockResolvedValue([plan('41'),plan('42')]);vi.mocked(trainingPlansApi.get).mockImplementation(id=>id==='41'?pendingA:Promise.resolve({...plan('42'),linked_records:{total:0,limit:100,offset:0,results:[]}}))
    const wrapper=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:true}}});await flushPromises();await (wrapper.vm as unknown as {choose:(id:string)=>Promise<void>}).choose('42');await flushPromises();resolveA.value?.({...plan('41'),title:'迟到规划',linked_records:{total:0,limit:100,offset:0,results:[]}});await flushPromises();expect(wrapper.text()).toContain('规划42');expect(wrapper.text()).not.toContain('迟到规划')
  })

  it('S08 keeps list partial separate from detail state and never calls all-invalid a true empty list',async()=>{
    vi.mocked(trainingPlansApi.list).mockResolvedValue([plan(),{...plan('42'),id:'bad',title:'technical-secret'}])
    const partial=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:true}}});await flushPromises();expect(partial.text()).toContain('部分规划无法确认');expect(partial.text()).not.toContain('technical-secret')
    vi.clearAllMocks();vi.mocked(trainingPlansApi.list).mockResolvedValue([{...plan(),id:'bad',title:'technical-secret'}]);const invalid=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:true}}});await flushPromises();expect(invalid.text()).toContain('规划数据无法确认');expect(invalid.text()).not.toContain('暂无训练规划');expect(invalid.text()).not.toContain('technical-secret')
  })

  it('S08 rejects contradictory derived progress and non-ascending weekly facts',async()=>{
    const contradictory={...plan(),progress:{...plan().progress,target_sessions:24,completed_sessions:2,progress_percentage:99,rating_trend:[{week_start:'2026-08-10',completed_sessions:1,average_rating:4},{week_start:'2026-08-03',completed_sessions:1,average_rating:4}]}}
    vi.mocked(trainingPlansApi.list).mockResolvedValue([contradictory]);const wrapper=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:true}}});await flushPromises();expect(wrapper.text()).toContain('规划数据无法确认');expect(wrapper.text()).not.toContain('规划41')
  })

  it('S08 rejects overfull and changed-limit linked-record envelopes',async()=>{
    const overfull={...plan(),linked_records:{total:1,limit:1,offset:0,results:[{id:'101',class_date:'2026-08-10',theme:'越界一',session_number:1,completion_rating:4,status:'completed'},{id:'102',class_date:'2026-08-11',theme:'越界二',session_number:2,completion_rating:4,status:'completed'}]}}
    vi.mocked(trainingPlansApi.get).mockResolvedValue(overfull);const first=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:true}}});await flushPromises();expect(first.text()).toContain('分页无法确认');expect(first.text()).not.toContain('越界一');expect(first.text()).not.toContain('越界二')
    vi.clearAllMocks();vi.mocked(trainingPlansApi.list).mockResolvedValue([plan()]);vi.mocked(trainingPlansApi.get).mockResolvedValueOnce({...plan(),linked_records:{total:2,limit:1,offset:0,results:[{id:'101',class_date:'2026-08-10',theme:'第一页',session_number:1,completion_rating:4,status:'completed'}]}}).mockResolvedValueOnce({...plan(),linked_records:{total:2,limit:2,offset:1,results:[{id:'102',class_date:'2026-08-11',theme:'变更页长',session_number:2,completion_rating:4,status:'completed'}]}})
    const changed=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:true}}});await flushPromises();expect(changed.text()).toContain('分页无法确认');expect(changed.text()).not.toContain('变更页长')
  })

  it('S08 preserves verified plans across an all-invalid refresh, recovers, and clears only on authoritative empty',async()=>{
    vi.mocked(trainingPlansApi.list).mockResolvedValueOnce([plan()]).mockResolvedValueOnce([plan(),{...plan('42'),student_id:'99',title:'technical-secret'}]).mockResolvedValueOnce([plan()]).mockResolvedValueOnce([])
    const wrapper=mount(TrainingPlanView,{global:{plugins:[activate()],stubs:{RouterLink:true}}});await flushPromises();expect(wrapper.text()).toContain('规划41')
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('规划41');expect(wrapper.text()).toContain('规划数据无法确认');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.findAll('button').some(button=>button.text()==='重试')).toBe(true)
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('规划41');expect(wrapper.text()).not.toContain('规划数据无法确认')
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('暂无训练规划');expect(wrapper.text()).not.toContain('规划41')
  })

  it('S09 proves the account/profile relation, renders all fields and compares only real numbers',async()=>{
    const wrapper=mount(AssessmentHistory,{global:{plugins:[activate()]}});await flushPromises()
    expect(studentsApi.getList).toHaveBeenCalledWith();expect(assessmentsApi.getList).toHaveBeenCalledWith('31');expect(wrapper.text()).toContain('身高');expect(wrapper.text()).toContain('脊柱');expect(wrapper.text()).toContain('体重差异 -2');expect(mediaApi.getAccess).toHaveBeenCalledWith('media:assessment-51')
    expect(assessmentsApi.create).not.toHaveBeenCalled();expect(assessmentsApi.update).not.toHaveBeenCalled()
  })

  it('S09 isolates malformed assessments and rejects a mismatched profile without a second read',async()=>{
    vi.mocked(studentsApi.getList).mockResolvedValue([{...profile,account:{...profile.account,id:'777'}}]);const mismatch=mount(AssessmentHistory,{global:{plugins:[activate()]}});await flushPromises();expect(assessmentsApi.getList).not.toHaveBeenCalled();expect(mismatch.text()).toContain('无法确认本人档案')
    vi.clearAllMocks();vi.mocked(studentsApi.getList).mockResolvedValue([profile]);vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment(),{...assessment('bad'),notes:'technical-secret'}]);const partial=mount(AssessmentHistory,{global:{plugins:[activate()]}});await flushPromises();expect(partial.text()).toContain('部分评估记录无法确认');expect(partial.text()).not.toContain('technical-secret')
  })

  it('S09 treats a non-empty all-invalid response as unconfirmed rather than empty',async()=>{
    vi.mocked(assessmentsApi.getList).mockResolvedValue([{...assessment(),id:'bad',notes:'technical-secret'}]);const wrapper=mount(AssessmentHistory,{global:{plugins:[activate()]}});await flushPromises();expect(wrapper.text()).toContain('评估数据无法确认');expect(wrapper.text()).not.toContain('暂时没有身体评估记录');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('S09 preserves verified assessments across an all-invalid refresh, recovers, and clears only on authoritative empty',async()=>{
    vi.mocked(assessmentsApi.getList).mockResolvedValueOnce([assessment()]).mockResolvedValueOnce([{...assessment(),id:'bad',notes:'technical-secret'}]).mockResolvedValueOnce([assessment()]).mockResolvedValueOnce([])
    const wrapper=mount(AssessmentHistory,{global:{plugins:[activate()]}});await flushPromises();expect(wrapper.text()).toContain('状态稳定')
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('状态稳定');expect(wrapper.text()).toContain('评估数据无法确认');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.findAll('button').some(button=>button.text()==='重试')).toBe(true)
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('状态稳定');expect(wrapper.text()).not.toContain('评估数据无法确认')
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('暂时没有身体评估记录');expect(wrapper.text()).not.toContain('状态稳定')
  })

  it('strict private assessment media rejects wrong identity and ignores a late prior reference',async()=>{
    let resolveOld:(value:Awaited<ReturnType<typeof mediaApi.getAccess>>)=>void=()=>{}
    const old=new Promise<Awaited<ReturnType<typeof mediaApi.getAccess>>>(resolve=>resolveOld=resolve)
    vi.mocked(mediaApi.getAccess).mockReturnValueOnce(old).mockImplementation(async reference=>({reference,purpose:'body_assessment',state:'available',object_id:1,content_type:'image/jpeg',file_size:20,access_url:`/full/${reference}`,thumbnail_access_url:`/thumb/${reference}`,expires_at:new Date(Date.now()+240_000).toISOString()}))
    const wrapper=mount(PrivateMediaImage,{props:{reference:'media:old',expectedPurpose:'body_assessment'}});await wrapper.setProps({reference:'media:new'});await flushPromises()
    resolveOld({reference:'media:old',purpose:'body_assessment',state:'available',object_id:1,content_type:'image/jpeg',file_size:20,access_url:'/full/old',thumbnail_access_url:'/thumb/old',expires_at:new Date(Date.now()+240_000).toISOString()});await flushPromises()
    expect(wrapper.get('img').attributes('src')).toBe('/thumb/media:new')
    vi.mocked(mediaApi.getAccess).mockResolvedValueOnce({reference:'media:wrong',purpose:'body_assessment',state:'available',object_id:1,content_type:'image/jpeg',file_size:20,access_url:'/full/wrong',thumbnail_access_url:'/thumb/wrong',expires_at:new Date(Date.now()+240_000).toISOString()});await wrapper.setProps({reference:'media:third'});await flushPromises();expect(wrapper.find('img').exists()).toBe(false);expect(wrapper.text()).toContain('图片不可用')
  })

  it.each([
    {content_type:'image/gif',file_size:20,label:'MIME'},
    {content_type:'image/jpeg',file_size:0,label:'empty'},
    {content_type:'image/png',file_size:10*1024*1024+1,label:'oversize'},
  ])('strict private media rejects $label facts while legacy mode stays compatible',async bad=>{
    const access={reference:'media:strict',purpose:'body_assessment',state:'available',object_id:1,content_type:bad.content_type,file_size:bad.file_size,access_url:'/full',thumbnail_access_url:'/thumb',expires_at:new Date(Date.now()+240_000).toISOString()} as Awaited<ReturnType<typeof mediaApi.getAccess>>
    vi.mocked(mediaApi.getAccess).mockResolvedValue(access);const strict=mount(PrivateMediaImage,{props:{reference:'media:strict',expectedPurpose:'body_assessment'}});await flushPromises();expect(strict.find('img').exists()).toBe(false)
    const legacy=mount(PrivateMediaImage,{props:{reference:'media:strict'}});await flushPromises();expect(legacy.get('img').attributes('src')).toBe('/thumb')
  })

  it('S10 accepts published versions, isolates invalid rows and sorts stably',async()=>{
    vi.mocked(stageReportsApi.list).mockResolvedValue([report('61',1),{...report('bad',3),trainer_comment:'technical-secret'},report('62',2)])
    const wrapper=mount(ReportList,{global:{plugins:[activate()],stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises();expect(stageReportsApi.list).toHaveBeenCalledWith({status:'published'});expect(wrapper.text()).toContain('版本 2');expect(wrapper.text()).toContain('版本 1');expect(wrapper.text().indexOf('版本 2')).toBeLessThan(wrapper.text().indexOf('版本 1'));expect(wrapper.text()).toContain('部分报告无法确认');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('S10 rejects an impossible local month without issuing another request',async()=>{
    const wrapper=mount(ReportList,{global:{plugins:[activate()],stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises();const vm=wrapper.vm as unknown as {month:string;validateMonth:()=>void};vm.month='2026-13';vm.validateMonth();await wrapper.vm.$nextTick();expect(stageReportsApi.list).toHaveBeenCalledTimes(1);expect(wrapper.text()).toContain('请选择有效的发布月份')
  })

  it('S10 preserves reports and filter options across an all-invalid refresh, recovers, and clears only on authoritative empty',async()=>{
    vi.mocked(stageReportsApi.list).mockResolvedValueOnce([report()]).mockResolvedValueOnce([report(),{...report('62'),student_id:'99',student:{id:'99',name:'异常学员',mobile:'technical-secret'}}]).mockResolvedValueOnce([report()]).mockResolvedValueOnce([])
    const wrapper=mount(ReportList,{global:{plugins:[activate()],stubs:{RouterLink:{template:'<a><slot /></a>'}}}});await flushPromises();await wrapper.get('select').setValue('7');expect(wrapper.text()).toContain('版本 2')
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('版本 2');expect(wrapper.get('select').element.value).toBe('7');expect(wrapper.text()).toContain('报告数据无法确认');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.findAll('button').some(button=>button.text()==='重试')).toBe(true)
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('版本 2');expect(wrapper.text()).not.toContain('报告数据无法确认')
    await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('暂无已发布报告');expect(wrapper.text()).not.toContain('版本 2')
  })

  it('S11 watches a positive route id, renders every frozen partition and gates printing',async()=>{
    const router=await detailRouter(),print=vi.spyOn(window,'print').mockImplementation(()=>{}),wrapper=mount(ReportDetail,{global:{plugins:[activate(),router]}});await flushPromises();expect(wrapper.text()).toContain('快照版本');expect(wrapper.text()).toContain('缺席');expect(wrapper.text()).toContain('反馈分布');expect(wrapper.text()).toContain('训练师课时总结');expect(wrapper.text()).toContain('学员反馈摘要');expect(wrapper.text()).toContain('肩部');expect(mediaApi.getAccess).toHaveBeenCalledWith('media:before');await wrapper.get('[data-testid="report-print"]').trigger('click');expect(print).toHaveBeenCalledOnce()
    vi.mocked(stageReportsApi.get).mockResolvedValueOnce(report('62',3));await router.push('/student/reports/62');await flushPromises();expect(stageReportsApi.get).toHaveBeenLastCalledWith('62');expect(wrapper.text()).toContain('版本 3')
  })

  it('S11 preserves safe partitions but blocks print when one snapshot partition is malformed',async()=>{
    vi.mocked(stageReportsApi.get).mockResolvedValue({...report(),snapshot:{...report().snapshot,feedback_distribution:{easy:1,moderate:-1,hard:0,total:0}},trainer_comment:'safe summary'});const print=vi.spyOn(window,'print').mockImplementation(()=>{}),router=await detailRouter(),wrapper=mount(ReportDetail,{global:{plugins:[activate(),router]}});await flushPromises();expect(wrapper.text()).toContain('safe summary');expect(wrapper.text()).toContain('反馈分布无法确认');expect(wrapper.find('[data-testid="report-print"]').exists()).toBe(false);(wrapper.vm as unknown as {printReport:()=>void}).printReport();expect(print).not.toHaveBeenCalled()
  })

  it('S11 rejects inconsistent attendance and descending ratings as independent warnings',async()=>{
    const malformed={...report(),snapshot:{...report().snapshot,attendance:{present:1,late:1,absent:1,leave:0,total:3,attendance_rate:99},rating_trend:[{date:'2026-08-20',rating:4},{date:'2026-08-10',rating:5}]}}
    vi.mocked(stageReportsApi.get).mockResolvedValue(malformed);const router=await detailRouter(),wrapper=mount(ReportDetail,{global:{plugins:[activate(),router]}});await flushPromises();expect(wrapper.text()).toContain('出勤构成无法确认');expect(wrapper.text()).toContain('评分趋势无法确认');expect(wrapper.find('[data-testid="report-print"]').exists()).toBe(false)
  })

  it('S11 blocks printing throughout same-route refresh failures and restores only after a legal reread',async()=>{
    const router=await detailRouter(),print=vi.spyOn(window,'print').mockImplementation(()=>{}),wrapper=mount(ReportDetail,{global:{plugins:[activate(),router]}});await flushPromises();expect(wrapper.find('[data-testid="report-print"]').exists()).toBe(true)
    let rejectRefresh:(reason:unknown)=>void=()=>{};vi.mocked(stageReportsApi.get).mockReturnValueOnce(new Promise((_resolve,reject)=>rejectRefresh=reject));const refresh=(wrapper.vm as unknown as {load:()=>Promise<void>;printReport:()=>void}).load();await wrapper.vm.$nextTick();expect(wrapper.find('[data-testid="report-print"]').exists()).toBe(false);(wrapper.vm as unknown as {printReport:()=>void}).printReport();expect(print).not.toHaveBeenCalled();rejectRefresh(new Error('network'));await refresh;await flushPromises();expect(wrapper.text()).toContain('无法连接服务');expect(wrapper.find('[data-testid="report-print"]').exists()).toBe(false)
    vi.mocked(stageReportsApi.get).mockResolvedValueOnce(report());await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.find('[data-testid="report-print"]').exists()).toBe(true)
  })

  it('S11 accepts only snapshot schema version 1 and disables a preserved snapshot on parse failure',async()=>{
    const router=await detailRouter(),wrapper=mount(ReportDetail,{global:{plugins:[activate(),router]}});await flushPromises();vi.mocked(stageReportsApi.get).mockResolvedValueOnce({...report(),snapshot:{...report().snapshot,schema_version:2}});await (wrapper.vm as unknown as {load:()=>Promise<void>}).load();await flushPromises();expect(wrapper.text()).toContain('报告数据无法确认');expect(wrapper.find('[data-testid="report-print"]').exists()).toBe(false)
  })

  it('S11 never lets a late route-A response overwrite route B',async()=>{
    let resolveA:(value:StageReport)=>void=()=>{};const pendingA=new Promise<StageReport>(resolve=>resolveA=resolve)
    vi.mocked(stageReportsApi.get).mockImplementation(id=>id==='61'?pendingA:Promise.resolve({...report('62',3),trainer_comment:'B报告'}))
    const router=await detailRouter(),wrapper=mount(ReportDetail,{global:{plugins:[activate(),router]}});await flushPromises();await router.push('/student/reports/62');await flushPromises();resolveA({...report('61',2),trainer_comment:'A迟到报告'});await flushPromises();expect(wrapper.text()).toContain('B报告');expect(wrapper.text()).not.toContain('A迟到报告')
  })
})
