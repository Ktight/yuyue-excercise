import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usersApi } from '@/api/modules/auth'
import { schedulesApi } from '@/api/modules/courses'
import { studentFeedbacksApi } from '@/api/modules/feedback'
import { mediaApi } from '@/api/modules/media'
import { studentsApi } from '@/api/modules/members'
import { stageReportsApi } from '@/api/modules/reports'
import { classMediaApi, classRecordsApi, classTemplatesApi } from '@/api/modules/training'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import AdminClassRecordsWorkspace from '@/components/admin/AdminClassRecordsWorkspace.vue'
import AdminFeedbackReportsWorkspace from '@/components/admin/AdminFeedbackReportsWorkspace.vue'
import AdminTrainingPlansWorkspace from '@/components/admin/AdminTrainingPlansWorkspace.vue'
import { useAuthStore } from '@/stores/auth'

vi.mock('@/api/modules/auth', async original => {
  const actual = await original<typeof import('@/api/modules/auth')>()
  return { ...actual, usersApi:{...actual.usersApi,getList:vi.fn()} }
})
vi.mock('@/api/modules/courses', async original => {
  const actual = await original<typeof import('@/api/modules/courses')>()
  return { ...actual, schedulesApi:{...actual.schedulesApi,getList:vi.fn()} }
})
vi.mock('@/api/modules/members', async original => {
  const actual = await original<typeof import('@/api/modules/members')>()
  return { ...actual, studentsApi:{...actual.studentsApi,getList:vi.fn()} }
})
vi.mock('@/api/modules/trainingPlans', async original => {
  const actual = await original<typeof import('@/api/modules/trainingPlans')>()
  return { ...actual, trainingPlansApi:{...actual.trainingPlansApi,list:vi.fn(),get:vi.fn()} }
})
vi.mock('@/api/modules/training', async original => {
  const actual = await original<typeof import('@/api/modules/training')>()
  return { ...actual, classRecordsApi:{...actual.classRecordsApi,list:vi.fn(),get:vi.fn()},classMediaApi:{...actual.classMediaApi,list:vi.fn()},classTemplatesApi:{...actual.classTemplatesApi,get:vi.fn()} }
})
vi.mock('@/api/modules/feedback', async original => {
  const actual = await original<typeof import('@/api/modules/feedback')>()
  return { ...actual, studentFeedbacksApi:{...actual.studentFeedbacksApi,list:vi.fn(),get:vi.fn()} }
})
vi.mock('@/api/modules/media', async original => {
  const actual = await original<typeof import('@/api/modules/media')>()
  return { ...actual, mediaApi:{...actual.mediaApi,getAccess:vi.fn()} }
})
vi.mock('@/api/modules/reports', async original => {
  const actual = await original<typeof import('@/api/modules/reports')>()
  return { ...actual, stageReportsApi:{...actual.stageReportsApi,list:vi.fn(),get:vi.fn()} }
})

const user = {id:'7',mobile:'13800000007',name:'周教练',avatar:'',role:'trainer' as const,company_id:'1',primary_store_id:'2',status:'active' as const}
const student = {id:'3',company_id:'1',account:{id:'4',mobile:'13800000003',name:'林同学',avatar:'',status:'active' as const},home_store:{id:'2',name:'中心店'},primary_trainer:{id:'7',name:'周教练'},gender:'unspecified' as const,birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'',preferred_style:'',status:'active' as const,membership:{kind:'count' as const,starts_on:'2026-01-01',expires_on:'2026-12-31',balance:8,validity_status:'active' as const},latest_assessment:null,latest_class_date:null,created_at:'',updated_at:''}
const pose = {warmup:[],main:[],cooldown:[]}
const record = {id:'11',company_id:'1',attendance_id:'21',attendance_status:'present',schedule_id:'31',student_id:'3',student_name:'林同学',trainer_id:'7',trainer_name:'周教练',store_id:'2',store_name:'中心店',plan_id:'41',plan:{id:'41',title:'肩颈计划',progress_percentage:50},source_template_id:'51',source_template_name:'肩颈模板',class_date:'2026-08-27',theme:'肩颈舒缓',session_number:4,pose_sequence:pose,trainer_notes:'稳定呼吸',homework:'拉伸',completion_rating:4,improvement_tags:['肩颈'],next_focus:'核心',status:'completed' as const,media:[],created_at:'',updated_at:''}
const feedback = {id:'61',company_id:'1',class_record_id:'11',class_record:{id:'11',class_date:'2026-08-27',theme:'肩颈舒缓',trainer_id:'7',trainer_name:'周教练'},student_id:'3',student:{id:'3',name:'林同学',mobile:'13800000003'},feeling:'moderate' as const,improvement_note:'更舒展',comment:'很好',photos:[],created_at:'',updated_at:''}

async function globalAt(path:string, role:'super_admin'|'company_admin'|'store_manager'|'trainer'|'student'='company_admin') {
  const pinia=createPinia();setActivePinia(pinia)
  useAuthStore(pinia).user={...user,role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'2':null}
  const blank={template:'<div />'}
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/admin/training-plans',component:blank},
    {path:'/admin/class-records/:id',component:blank},
    {path:'/admin/feedback/:id',component:blank},
    {path:'/admin/reports/:id',component:blank},
    {path:'/:pathMatch(.*)*',component:blank},
  ]})
  await router.push(path);await router.isReady()
  return {plugins:[pinia,router]}
}

function deferred<T>() {
  let resolve!:(value:T)=>void
  let reject!:(reason?:unknown)=>void
  const promise=new Promise<T>((done,fail)=>{resolve=done;reject=fail})
  return{promise,resolve,reject}
}

function plan(id:string,title:string) {
  return {id,student_name:'林同学',trainer_name:'周教练',title,next_session_number:5,status:'active',start_date:'2026-08-01',end_date:'2026-09-01',target_frequency_per_week:2,goal_description:`${title}目标`,focus_tags:[],progress:{target_sessions:8,completed_sessions:4,progress_percentage:50,average_rating:4,rating_trend:[]},linked_records:{total:1,limit:20,offset:0,results:[{id:`record-${id}`,session_number:4,class_date:'2026-08-27',theme:`${title}课时`}]}} as never
}

describe('F-ADMIN-08 teaching result supervision',()=>{
  beforeEach(()=>{
    vi.clearAllMocks()
    vi.mocked(studentsApi.getList).mockResolvedValue([student])
    vi.mocked(usersApi.getList).mockResolvedValue([user])
    vi.mocked(schedulesApi.getList).mockResolvedValue([])
    vi.mocked(trainingPlansApi.list).mockResolvedValue([])
    vi.mocked(classRecordsApi.list).mockResolvedValue([])
    vi.mocked(classRecordsApi.get).mockResolvedValue(record)
    vi.mocked(classMediaApi.list).mockResolvedValue([])
    vi.mocked(classTemplatesApi.get).mockResolvedValue({id:'51',name:'肩颈模板'} as never)
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([feedback])
    vi.mocked(studentFeedbacksApi.get).mockResolvedValue(feedback)
    vi.mocked(stageReportsApi.list).mockResolvedValue([])
    vi.mocked(mediaApi.getAccess).mockResolvedValue({reference:'media:assessment-photo',purpose:'body_assessment',state:'available',object_id:'1',content_type:'image/jpeg',file_size:1024,access_url:'https://temporary.invalid/full.jpg',thumbnail_access_url:'https://temporary.invalid/thumb.jpg',expires_at:'2099-01-01T00:00:00Z'} as never)
  })

  it('uses named reference selectors and keeps the newest ADM32 list and detail facts',async()=>{
    const first=deferred<Awaited<ReturnType<typeof trainingPlansApi.list>>>()
    const second=deferred<Awaited<ReturnType<typeof trainingPlansApi.list>>>()
    vi.mocked(trainingPlansApi.list).mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise)
    const global=await globalAt('/admin/training-plans')
    const wrapper=mount(AdminTrainingPlansWorkspace,{global});await flushPromises()
    expect(wrapper.text()).not.toMatch(/学员\s*(ID|编号)|训练师\s*(ID|编号)/)
    expect(wrapper.find('[data-filter="student"]').exists()).toBe(true)
    await wrapper.get('[data-filter="student"]').setValue('3')
    await wrapper.get('form').trigger('submit')
    second.resolve([{id:'new',student_name:'林同学',trainer_name:'周教练',title:'新规划',next_session_number:5,status:'active',start_date:'2026-08-01',end_date:'2026-09-01',target_frequency_per_week:2,goal_description:'',focus_tags:[],progress:{target_sessions:8,completed_sessions:4,progress_percentage:50,average_rating:4,rating_trend:[]}}] as never)
    await flushPromises()
    first.resolve([{id:'old',student_name:'旧学员',trainer_name:'旧教练',title:'旧规划'}] as never)
    await flushPromises()
    expect(wrapper.text()).toContain('新规划');expect(wrapper.text()).not.toContain('旧规划')
  })

  it('keeps old ADM32 detail visible while refreshing, exposes a safe retry after failure, and keeps the latest detail',async()=>{
    vi.mocked(trainingPlansApi.list).mockResolvedValue([plan('1','规划一'),plan('2','规划二'),plan('3','规划三')])
    const second=deferred<Awaited<ReturnType<typeof trainingPlansApi.get>>>()
    const third=deferred<Awaited<ReturnType<typeof trainingPlansApi.get>>>()
    vi.mocked(trainingPlansApi.get)
      .mockResolvedValueOnce(plan('1','已显示规划'))
      .mockReturnValueOnce(second.promise)
      .mockReturnValueOnce(third.promise)
    const global=await globalAt('/admin/training-plans')
    const wrapper=mount(AdminTrainingPlansWorkspace,{global});await flushPromises()
    await wrapper.findAll('.plan-list button')[0].trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('已显示规划目标')

    await wrapper.findAll('.plan-list button')[1].trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('已显示规划目标')
    expect(wrapper.text()).toContain('正在刷新详情')
    second.reject({isAxiosError:true,response:{status:503,data:{error:{message:'technical-secret'}}}});await flushPromises()
    expect(wrapper.text()).toContain('已显示规划目标')
    expect(wrapper.text()).toContain('训练规划详情暂时无法读取，请稍后重试。')
    expect(wrapper.text()).toContain('重试详情')
    expect(wrapper.text()).not.toContain('technical-secret')

    await wrapper.findAll('.plan-list button')[1].trigger('click')
    const newest=deferred<Awaited<ReturnType<typeof trainingPlansApi.get>>>()
    vi.mocked(trainingPlansApi.get).mockReturnValueOnce(newest.promise)
    await wrapper.findAll('.plan-list button')[2].trigger('click')
    newest.resolve(plan('3','最新规划'));await flushPromises()
    third.resolve(plan('2','过期规划'));await flushPromises()
    expect(wrapper.text()).toContain('最新规划目标')
    expect(wrapper.text()).not.toContain('过期规划目标')
  })

  it('keeps ADM34 core facts visible when media fails and loads one feedback independently',async()=>{
    vi.mocked(classMediaApi.list).mockRejectedValueOnce({isAxiosError:true,response:{status:503,data:{error:{message:'technical-secret'}}}})
    const global=await globalAt('/admin/class-records/11')
    const wrapper=mount(AdminClassRecordsWorkspace,{props:{mode:'detail'},global});await flushPromises()
    expect(wrapper.text()).toContain('肩颈舒缓')
    expect(wrapper.text()).toContain('肩颈模板')
    expect(wrapper.text()).toContain('肩颈计划')
    expect(wrapper.text()).toContain('更舒展')
    expect(wrapper.text()).toContain('媒体暂时无法读取')
    expect(wrapper.text()).not.toContain('technical-secret')
    expect(studentFeedbacksApi.list).toHaveBeenCalledWith({class_record_id:11})
  })

  it('localizes feedback and renders the complete frozen report snapshot without write actions',async()=>{
    const report={id:'8',company_id:'1',student_id:'3',student:{id:'3',name:'林同学',mobile:'13800000003'},generated_by_id:'7',generated_by:{id:'7',name:'周教练'},version:2,start_date:'2026-08-01',end_date:'2026-08-27',snapshot:{schema_version:1,generated_at:'2026-08-27T08:00:00Z',period:{start_date:'2026-08-01',end_date:'2026-08-27'},total_sessions:4,attendance:{present:2,late:1,absent:1,leave:0,total:4,attendance_rate:75},rating_trend:[{date:'2026-08-20',rating:4}],assessment_comparison:{before:{id:'71',assess_date:'2026-08-01',height:165,weight:60,posture_spine:'轻微侧弯',posture_pelvis:'中立',posture_shoulder:'左高',flexibility_score:3,core_strength_score:2,notes:'期初备注',photos:['media:before-photo']},after:{id:'72',assess_date:'2026-08-27',height:166,weight:58,posture_spine:'中立',posture_pelvis:'稳定',posture_shoulder:'平衡',flexibility_score:5,core_strength_score:4,notes:'期末备注',photos:['media:after-photo']}},feedback_distribution:{easy:1,moderate:2,hard:1,total:4},trainer_comment_summary:[{class_record_id:'11',date:'2026-08-20',trainer_id:'7',trainer_name:'周教练',comment:'稳定'}],student_feedback_summary:[{feedback_id:'61',class_record_id:'11',date:'2026-08-20',feeling:'moderate',improvement_note:'更舒展',comment:'很好'}]},trainer_comment:'继续保持',next_stage_advice:'加强核心',status:'published' as const,published_at:'',created_at:'',updated_at:''}
    vi.mocked(stageReportsApi.get).mockResolvedValue(report)
    const feedbackGlobal=await globalAt('/admin/feedback/61')
    const feedbackWrapper=mount(AdminFeedbackReportsWorkspace,{props:{mode:'feedback-detail'},global:feedbackGlobal});await flushPromises()
    expect(feedbackWrapper.text()).toContain('适中');expect(feedbackWrapper.text()).not.toContain('moderate')
    const reportGlobal=await globalAt('/admin/reports/8')
    const reportWrapper=mount(AdminFeedbackReportsWorkspace,{props:{mode:'report-detail'},global:reportGlobal});await flushPromises()
    for(const text of ['生成时间','出勤 2','迟到 1','缺席 1','请假 0','轻松 1','适中 2','吃力 1','稳定','更舒展'])expect(reportWrapper.text()).toContain(text)
    for(const text of ['身高 165 cm','体重 60 kg','轻微侧弯','中立','左高','柔韧 3','核心力量 2','期初备注','身高 166 cm','体重 58 kg','稳定','平衡','柔韧 5','核心力量 4','期末备注'])expect(reportWrapper.text()).toContain(text)
    expect(reportWrapper.findAll('img')).toHaveLength(2)
    expect(reportWrapper.findAll('img').map(item=>item.attributes('src'))).toEqual(['https://temporary.invalid/thumb.jpg','https://temporary.invalid/thumb.jpg'])
    expect(reportWrapper.findAll('img').map(item=>item.attributes('alt'))).toEqual(['期初体测照片','期末体测照片'])
    for(const text of ['生成报告','刷新快照','发布报告','撤回'])expect(reportWrapper.text()).not.toContain(text)
  })

  it('keeps the newest ADM33 and ADM37 list facts while older requests finish later',async()=>{
    const recordOld=deferred<Awaited<ReturnType<typeof classRecordsApi.list>>>(),recordNew=deferred<Awaited<ReturnType<typeof classRecordsApi.list>>>()
    vi.mocked(classRecordsApi.list).mockReturnValueOnce(recordOld.promise).mockReturnValueOnce(recordNew.promise)
    const recordGlobal=await globalAt('/admin/class-records')
    const recordWrapper=mount(AdminClassRecordsWorkspace,{props:{mode:'list'},global:recordGlobal});await flushPromises()
    await recordWrapper.findAll('select')[3].setValue('completed');await recordWrapper.get('form').trigger('submit')
    recordNew.resolve([{...record,theme:'最新档案'}]);await flushPromises();recordOld.resolve([{...record,theme:'过期档案'}]);await flushPromises()
    expect(recordWrapper.text()).toContain('最新档案');expect(recordWrapper.text()).not.toContain('过期档案')

    const feedbackOld=deferred<Awaited<ReturnType<typeof studentFeedbacksApi.list>>>(),feedbackNew=deferred<Awaited<ReturnType<typeof studentFeedbacksApi.list>>>()
    vi.mocked(studentFeedbacksApi.list).mockReturnValueOnce(feedbackOld.promise).mockReturnValueOnce(feedbackNew.promise)
    const feedbackGlobal=await globalAt('/admin/feedback')
    const feedbackWrapper=mount(AdminFeedbackReportsWorkspace,{props:{mode:'feedback-list'},global:feedbackGlobal});await flushPromises()
    await feedbackWrapper.findAll('select')[2].setValue('moderate');await feedbackWrapper.get('form').trigger('submit')
    feedbackNew.resolve([{...feedback,class_record:{...feedback.class_record,theme:'最新反馈'}}]);await flushPromises();feedbackOld.resolve([{...feedback,class_record:{...feedback.class_record,theme:'过期反馈'}}]);await flushPromises()
    expect(feedbackWrapper.text()).toContain('最新反馈');expect(feedbackWrapper.text()).not.toContain('过期反馈')
  })

  it.each(['trainer','student'] as const)('blocks %s from directly mounting every admin supervision reader',async role=>{
    const cases=[
      [AdminTrainingPlansWorkspace,{},'/admin/training-plans'],
      [AdminClassRecordsWorkspace,{mode:'list'},'/admin/class-records'],
      [AdminFeedbackReportsWorkspace,{mode:'feedback-list'},'/admin/feedback'],
    ] as const
    for(const [component,props,path] of cases){const global=await globalAt(path,role);mount(component,{props,global});await flushPromises()}
    expect(trainingPlansApi.list).not.toHaveBeenCalled();expect(classRecordsApi.list).not.toHaveBeenCalled();expect(studentFeedbacksApi.list).not.toHaveBeenCalled()
  })
})
