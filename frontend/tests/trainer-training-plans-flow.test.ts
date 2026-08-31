import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import Vant from 'vant'
import { showConfirmDialog } from 'vant'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { assessmentsApi, membershipChangesApi, studentsApi, type StudentProfile } from '@/api/modules/members'
import { classRecordsApi } from '@/api/modules/training'
import { trainingPlansApi, type TrainingPlan } from '@/api/modules/trainingPlans'
import { useAuthStore } from '@/stores/auth'
import StudentDetail from '@/views/trainer/StudentDetail.vue'
import TrainingPlanDetail from '@/views/trainer/TrainingPlanDetail.vue'
import TrainingPlanForm from '@/views/trainer/TrainingPlanForm.vue'

vi.mock('vant', async (importOriginal) => {
  const actual = await importOriginal<typeof import('vant')>()
  return { ...actual, showConfirmDialog: vi.fn().mockResolvedValue(undefined), showToast: vi.fn() }
})
vi.mock('@/api/modules/members', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/members')>()
  return {
    ...actual,
    studentsApi:{...actual.studentsApi,getDetail:vi.fn()},
    assessmentsApi:{...actual.assessmentsApi,getList:vi.fn()},
    membershipChangesApi:{...actual.membershipChangesApi,getList:vi.fn()},
  }
})
vi.mock('@/api/modules/trainingPlans', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/trainingPlans')>()
  return { ...actual, trainingPlansApi:{...actual.trainingPlansApi,list:vi.fn(),get:vi.fn(),create:vi.fn(),update:vi.fn(),pause:vi.fn(),resume:vi.fn(),complete:vi.fn(),remove:vi.fn()} }
})
vi.mock('@/api/modules/training', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/training')>()
  return { ...actual, classRecordsApi:{...actual.classRecordsApi,list:vi.fn()} }
})

const student=(trainerId='21',status:'active'|'disabled'='active',accountStatus:'active'|'disabled'='active'):StudentProfile=>({
  id:'3',company_id:'1',account:{id:'31',mobile:'13800000003',name:'林同学',avatar:'',status:accountStatus},home_store:{id:'11',name:'中心店'},primary_trainer:{id:trainerId,name:'训练师'},gender:'unspecified',birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'增强核心',preferred_style:'流瑜伽',status,membership:{kind:'count',starts_on:'2026-08-01',expires_on:'2027-08-01',balance:8,validity_status:'active'},latest_assessment:null,latest_class_date:null,created_at:'',updated_at:'',
})
const plan=(id='51',status:'active'|'paused'|'completed'='active',trainerId='21',studentId='3'):TrainingPlan=>({
  id,company_id:'1',student_id:studentId,student_name:'林同学',trainer_id:trainerId,trainer_name:trainerId==='21'?'训练师21':'原训练师',title:`规划${id}`,start_date:'2026-08-01',end_date:'2026-09-30',target_frequency_per_week:2,goal_description:'增强核心与稳定',focus_tags:['核心','柔韧'],next_session_number:9,status,progress:{target_sessions:18,completed_sessions:5,progress_percentage:27.8,average_rating:4.25,rating_trend:[{week_start:'2026-08-24',completed_sessions:2,average_rating:4.5}]},linked_records:{total:2,limit:1,offset:0,results:[{id:'901',class_date:'2026-08-25',theme:'核心稳定',session_number:2,completion_rating:4,status:'completed'}]},created_at:'',updated_at:'',
})
const httpError=(status:number,code:string,message='technical-secret')=>Object.assign(new Error(message),{isAxiosError:true,response:{status,data:{error:{code,message,details:{secret:'technical-secret'}}}}})
const deferred=<T>()=>{let resolve!:(value:T)=>void,reject!:(reason?:unknown)=>void;const promise=new Promise<T>((yes,no)=>{resolve=yes;reject=no});return{promise,resolve,reject}}

function setupAuth(role:'trainer'|'company_admin'='trainer'){
  const pinia=createPinia();setActivePinia(pinia)
  useAuthStore(pinia).user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role,company_id:'1',primary_store_id:'11',status:'active'}
  return pinia
}

async function mountAt(path:string,role:'trainer'|'company_admin'='trainer'){
  const pinia=setupAuth(role)
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/trainer/students/:id',component:StudentDetail},
    {path:'/trainer/students/:id/training-plans',component:TrainingPlanDetail},
    {path:'/trainer/students/:id/training-plans/:planId?/edit',component:TrainingPlanForm},
  ]})
  await router.push(path);await router.isReady()
  const wrapper=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant],stubs:{PrivateMediaImage:true,MembershipChangeTimeline:true}}})
  await flushPromises()
  return {wrapper,router,pinia}
}

describe('F-TRAINER-03 training plan flow',()=>{
  beforeEach(()=>{
    vi.clearAllMocks()
    vi.mocked(studentsApi.getDetail).mockReset()
    vi.mocked(assessmentsApi.getList).mockReset()
    vi.mocked(membershipChangesApi.getList).mockReset()
    for(const method of [trainingPlansApi.list,trainingPlansApi.get,trainingPlansApi.create,trainingPlansApi.update,trainingPlansApi.pause,trainingPlansApi.resume,trainingPlansApi.complete,trainingPlansApi.remove])vi.mocked(method).mockReset()
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student())
    vi.mocked(assessmentsApi.getList).mockResolvedValue([])
    vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
    vi.mocked(classRecordsApi.list).mockResolvedValue([])
    vi.mocked(trainingPlansApi.list).mockResolvedValue([])
  })

  it('shows the T06 training-plan entry only for the active current trainer',async()=>{
    let mounted=await mountAt('/trainer/students/3')
    expect(mounted.wrapper.get('[data-testid="trainer-plan-entry"]').attributes('href')).toBe('/trainer/students/3/training-plans')
    mounted.wrapper.unmount()

    vi.mocked(studentsApi.getDetail).mockResolvedValueOnce(student('22'))
    mounted=await mountAt('/trainer/students/3')
    expect(mounted.wrapper.find('[data-testid="trainer-plan-entry"]').exists()).toBe(false)
  })

  it('makes zero training-plan and student requests when T09 is directly mounted by a non-trainer',async()=>{
    const {wrapper}=await mountAt('/trainer/students/3/training-plans','company_admin')
    expect(trainingPlansApi.list).not.toHaveBeenCalled()
    expect(trainingPlansApi.get).not.toHaveBeenCalled()
    expect(studentsApi.getDetail).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('仅训练师可查看训练规划')
  })

  it('filters cross-student responses and renders server progress, trend, next number and session gaps',async()=>{
    const current=plan(),foreign=plan('99','active','21','404')
    vi.mocked(trainingPlansApi.list).mockResolvedValue([current,foreign])
    vi.mocked(trainingPlansApi.get).mockResolvedValue(current)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    expect(trainingPlansApi.list).toHaveBeenCalledWith({student_id:3})
    expect(wrapper.text()).toContain('27.8%')
    expect(wrapper.text()).toContain('下一课次序号9')
    expect(wrapper.text()).toContain('2026-08-24完成 2 次 · 平均评分 4.5')
    expect(wrapper.text()).toContain('第 2 次 · 核心稳定')
    expect(wrapper.text()).not.toContain('规划99')
  })

  it('keeps an old-trainer plan read-only while the current trainer plan has status-correct actions',async()=>{
    const active=plan('51','active','21'),historical=plan('52','paused','22')
    vi.mocked(trainingPlansApi.list).mockResolvedValue([active,historical])
    vi.mocked(trainingPlansApi.get).mockImplementation(async id=>id==='52'?historical:active)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    expect(wrapper.find('[data-testid="plan-pause"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="plan-resume"]').exists()).toBe(false)
    await wrapper.get('[data-testid="plan-select-52"]').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('历史规划只读')
    expect(wrapper.find('[data-testid="plan-edit"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="plan-resume"]').exists()).toBe(false)
  })

  it('offers creation whenever the current trainer has no active plan, even with completed or paused history',async()=>{
    const completed=plan('52','completed','21'),pausedHistory=plan('53','paused','22'),active=plan('54','active','21')
    vi.mocked(trainingPlansApi.list).mockResolvedValueOnce([completed]);vi.mocked(trainingPlansApi.get).mockResolvedValue(completed)
    let mounted=await mountAt('/trainer/students/3/training-plans')
    expect(mounted.wrapper.get('[data-testid="plan-create"]').attributes('href')).toBe('/trainer/students/3/training-plans/edit')
    mounted.wrapper.unmount()
    vi.mocked(trainingPlansApi.list).mockResolvedValueOnce([pausedHistory]);vi.mocked(trainingPlansApi.get).mockResolvedValue(pausedHistory)
    mounted=await mountAt('/trainer/students/3/training-plans')
    expect(mounted.wrapper.find('[data-testid="plan-create"]').exists()).toBe(true)
    mounted.wrapper.unmount()
    vi.mocked(trainingPlansApi.list).mockResolvedValueOnce([active]);vi.mocked(trainingPlansApi.get).mockResolvedValue(active)
    mounted=await mountAt('/trainer/students/3/training-plans')
    expect(mounted.wrapper.find('[data-testid="plan-create"]').exists()).toBe(false)
  })

  it('pages linked records from server offsets and never invents a missing sequence number',async()=>{
    const first=plan();const second={...first,linked_records:{total:2,limit:1,offset:1,results:[{id:'902',class_date:'2026-08-26',theme:'柔韧提升',session_number:7,completion_rating:null,status:'completed'}]}}
    vi.mocked(trainingPlansApi.list).mockResolvedValue([first])
    vi.mocked(trainingPlansApi.get).mockResolvedValueOnce(first).mockResolvedValueOnce(second)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    await wrapper.get('[data-testid="linked-next"]').trigger('click');await flushPromises()
    expect(trainingPlansApi.get).toHaveBeenLastCalledWith('51',{linked_records_limit:20,linked_records_offset:1})
    expect(wrapper.text()).toContain('第 7 次 · 柔韧提升')
    expect(wrapper.text()).not.toContain('第 3 次')
  })

  it('preflights a status transition and calls the empty-body action once',async()=>{
    const active=plan('51','active'),paused=plan('51','paused')
    vi.mocked(trainingPlansApi.list).mockResolvedValue([active])
    vi.mocked(trainingPlansApi.get).mockResolvedValue(active)
    vi.mocked(trainingPlansApi.pause).mockResolvedValue(paused)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    await wrapper.get('[data-testid="plan-pause"]').trigger('click');await flushPromises()
    expect(trainingPlansApi.pause).toHaveBeenCalledTimes(1)
    expect(trainingPlansApi.pause).toHaveBeenCalledWith('51')
    expect(studentsApi.getDetail).toHaveBeenCalled()
  })

  it('shares one lock across status actions while confirmation is open',async()=>{
    const active=plan('51','active'),confirmation=deferred<undefined>()
    vi.mocked(trainingPlansApi.list).mockResolvedValue([active]);vi.mocked(trainingPlansApi.get).mockResolvedValue(active)
    vi.mocked(showConfirmDialog).mockReturnValueOnce(confirmation.promise)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    await wrapper.get('[data-testid="plan-pause"]').trigger('click')
    await wrapper.get('[data-testid="plan-complete"]').trigger('click')
    expect(showConfirmDialog).toHaveBeenCalledTimes(1)
    expect(trainingPlansApi.pause).not.toHaveBeenCalled();expect(trainingPlansApi.complete).not.toHaveBeenCalled()
    confirmation.reject(new Error('cancel'));await flushPromises()
  })

  it('treats status confirmation cancellation as a clean exit and releases the shared lock',async()=>{
    const active=plan('51','active')
    vi.mocked(trainingPlansApi.list).mockResolvedValue([active]);vi.mocked(trainingPlansApi.get).mockResolvedValue(active)
    vi.mocked(showConfirmDialog).mockRejectedValueOnce(new Error('cancel'))
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    const studentReads=vi.mocked(studentsApi.getDetail).mock.calls.length,detailReads=vi.mocked(trainingPlansApi.get).mock.calls.length
    await wrapper.get('[data-testid="plan-pause"]').trigger('click');await flushPromises()
    expect(studentsApi.getDetail).toHaveBeenCalledTimes(studentReads)
    expect(trainingPlansApi.get).toHaveBeenCalledTimes(detailReads)
    expect(trainingPlansApi.pause).not.toHaveBeenCalled()
    expect(wrapper.find('[role="status"]').exists()).toBe(false)
    expect(wrapper.get('[data-testid="plan-pause"]').attributes('disabled')).toBeUndefined()
  })

  it('reconciles an active-plan resume conflict without leaking server details',async()=>{
    const paused=plan('51','paused'),other=plan('77','active')
    vi.mocked(trainingPlansApi.list).mockResolvedValueOnce([paused]).mockResolvedValue([paused,other])
    vi.mocked(trainingPlansApi.get).mockResolvedValue(paused)
    vi.mocked(trainingPlansApi.resume).mockRejectedValue(httpError(409,'active_training_plan_exists'))
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    await wrapper.get('[data-testid="plan-resume"]').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('已有另一份进行中的训练规划')
    expect(wrapper.text()).toContain('规划77 · 进行中')
    expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('keeps plan switching latest-wins and never places an old detail under the new selection',async()=>{
    const first=plan('51','active'),second=plan('52','paused'),third=plan('53','completed')
    vi.mocked(trainingPlansApi.list).mockResolvedValue([first,second,third])
    vi.mocked(trainingPlansApi.get).mockResolvedValueOnce(first)
    const slow=deferred<TrainingPlan>(),fast=deferred<TrainingPlan>()
    vi.mocked(trainingPlansApi.get).mockReturnValueOnce(slow.promise).mockReturnValueOnce(fast.promise)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans')
    await wrapper.get('[data-testid="plan-select-52"]').trigger('click')
    await wrapper.get('[data-testid="plan-select-53"]').trigger('click')
    fast.resolve({...third,title:'最新详情'});await flushPromises()
    slow.resolve({...second,title:'过期详情'});await flushPromises()
    expect(wrapper.text()).toContain('最新详情')
    expect(wrapper.text()).not.toContain('过期详情')
  })

  it('creates with a normalized exact body after authoritative preflight',async()=>{
    vi.mocked(trainingPlansApi.create).mockResolvedValue(plan())
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('  核心提升  ')
    await wrapper.get('[data-testid="plan-start"]').setValue('2026-08-28')
    await wrapper.get('[data-testid="plan-end"]').setValue('2026-09-28')
    await wrapper.get('[data-testid="plan-frequency"]').setValue('3')
    await wrapper.get('[data-testid="plan-tags"]').setValue(' 核心，柔韧,核心 ,, ')
    await wrapper.get('[data-testid="plan-goal"]').setValue('  提升稳定性  ')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(trainingPlansApi.create).toHaveBeenCalledWith({student_id:3,title:'核心提升',start_date:'2026-08-28',end_date:'2026-09-28',target_frequency_per_week:3,goal_description:'提升稳定性',focus_tags:['核心','柔韧']})
    expect(trainingPlansApi.create).toHaveBeenCalledTimes(1)
    expect(vi.mocked(studentsApi.getDetail).mock.calls.filter(([id])=>id==='3').length).toBeGreaterThanOrEqual(2)
    expect(vi.mocked(trainingPlansApi.list).mock.calls.filter(([params])=>params?.student_id===3).length).toBeGreaterThanOrEqual(2)
  })

  it('locks a new form to the authoritative active plan and sends no create',async()=>{
    vi.mocked(trainingPlansApi.list).mockResolvedValue([plan('77')])
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/edit')
    expect(wrapper.text()).toContain('已有进行中的训练规划')
    expect(wrapper.find('[data-testid="plan-submit"]').exists()).toBe(false)
    expect(trainingPlansApi.create).not.toHaveBeenCalled()
  })

  it('rejects impossible dates and non-positive frequency at the function boundary',async()=>{
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('测试规划')
    await wrapper.get('[data-testid="plan-start"]').setValue('2026-02-28')
    await wrapper.get('[data-testid="plan-end"]').setValue('2026-02-27')
    await wrapper.get('[data-testid="plan-frequency"]').setValue('0')
    await wrapper.get('[data-testid="plan-goal"]').setValue('测试目标')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(trainingPlansApi.create).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('结束日期不能早于开始日期')
    expect(wrapper.text()).toContain('正整数')
  })

  it('converges a concurrent create conflict to the authoritative active plan',async()=>{
    const active=plan('88','active')
    vi.mocked(trainingPlansApi.list).mockResolvedValueOnce([]).mockResolvedValue([active])
    vi.mocked(trainingPlansApi.create).mockRejectedValue(httpError(409,'active_training_plan_exists'))
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('并发规划')
    await wrapper.get('[data-testid="plan-start"]').setValue('2026-08-28')
    await wrapper.get('[data-testid="plan-end"]').setValue('2026-09-28')
    await wrapper.get('[data-testid="plan-goal"]').setValue('并发目标')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('已有进行中的训练规划')
    expect(wrapper.text()).toContain('规划88')
    expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('patches only changed allowed fields after edit preflight',async()=>{
    const existing=plan('51','paused')
    vi.mocked(trainingPlansApi.get).mockResolvedValue(existing)
    vi.mocked(trainingPlansApi.update).mockResolvedValue({...existing,title:'新标题'})
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/51/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('新标题')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(trainingPlansApi.update).toHaveBeenCalledWith('51',{title:'新标题'})
  })

  it('keeps the draft and shows safe copy when a write conflict returns technical details',async()=>{
    const existing=plan('51','paused')
    vi.mocked(trainingPlansApi.get).mockResolvedValue(existing)
    vi.mocked(trainingPlansApi.update).mockRejectedValue(httpError(409,'training_plan_period_excludes_records'))
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/51/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('保留草稿')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect((wrapper.get('[data-testid="plan-title"]').element as HTMLInputElement).value).toBe('保留草稿')
    expect(wrapper.text()).toContain('规划周期与已关联课时冲突')
    expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('maps only whitelisted backend fields without rendering their values',async()=>{
    const existing=plan('51','paused')
    vi.mocked(trainingPlansApi.get).mockResolvedValue(existing)
    vi.mocked(trainingPlansApi.update).mockRejectedValue(httpError(400,'validation_error'))
    const error=httpError(400,'validation_error') as any
    error.response.data.error.details.fields={title:[{code:'technical-secret'}],internal_scope:['technical-secret']}
    vi.mocked(trainingPlansApi.update).mockRejectedValue(error)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/51/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('改变标题')
    await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('请填写有效的规划标题')
    expect(wrapper.text()).not.toContain('technical-secret')
    expect(wrapper.text()).not.toContain('internal_scope')
  })

  it('guards dirty edits from route leave until the user confirms',async()=>{
    const existing={...plan('51','paused'),linked_records:{total:0,limit:1,offset:0,results:[]}}
    vi.mocked(trainingPlansApi.get).mockResolvedValue(existing)
    const {wrapper,router}=await mountAt('/trainer/students/3/training-plans/51/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('未保存标题')
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(false)
    await router.push('/trainer/students/3/training-plans')
    expect(router.currentRoute.value.path).toBe('/trainer/students/3/training-plans/51/edit')
    expect(confirm).toHaveBeenCalled()
    confirm.mockRestore()
  })

  it('never offers deletion when authoritative linked records exist or the plan is completed',async()=>{
    vi.mocked(trainingPlansApi.get).mockResolvedValue(plan('51','active'))
    let mounted=await mountAt('/trainer/students/3/training-plans/51/edit')
    expect(mounted.wrapper.find('[data-testid="plan-delete"]').exists()).toBe(false)
    mounted.wrapper.unmount()
    vi.mocked(trainingPlansApi.get).mockResolvedValue(plan('51','completed'))
    mounted=await mountAt('/trainer/students/3/training-plans/51/edit')
    expect(mounted.wrapper.find('[data-testid="plan-delete"]').exists()).toBe(false)
    expect(mounted.wrapper.find('[data-testid="plan-submit"]').exists()).toBe(false)
  })

  it('rechecks linked records after delete confirmation and sends zero delete when facts changed',async()=>{
    const empty={...plan('51','paused'),linked_records:{total:0,limit:1,offset:0,results:[]}}
    const changed=plan('51','paused')
    vi.mocked(trainingPlansApi.get).mockResolvedValueOnce(empty).mockResolvedValueOnce(changed)
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/51/edit')
    await wrapper.get('[data-testid="plan-delete"]').trigger('click');await flushPromises()
    expect(trainingPlansApi.remove).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('关联课时已变化')
  })

  it('does not optimistically delete after a 409 and reconciles linked-record facts',async()=>{
    const empty={...plan('51','paused'),linked_records:{total:0,limit:1,offset:0,results:[]}},changed=plan('51','paused')
    vi.mocked(trainingPlansApi.get).mockResolvedValueOnce(empty).mockResolvedValueOnce(empty).mockResolvedValueOnce(changed)
    vi.mocked(trainingPlansApi.remove).mockRejectedValue(httpError(409,'training_plan_has_records'))
    const {wrapper,router}=await mountAt('/trainer/students/3/training-plans/51/edit')
    await wrapper.get('[data-testid="plan-delete"]').trigger('click');await flushPromises()
    expect(router.currentRoute.value.path).toContain('/51/edit')
    expect(wrapper.text()).toContain('已有课时档案')
    expect(wrapper.text()).not.toContain('technical-secret')
    expect(wrapper.find('[data-testid="plan-delete"]').exists()).toBe(false)
  })

  it('locks a preserved edit draft when PATCH 404 cannot reread the vanished plan',async()=>{
    const existing={...plan('51','paused'),linked_records:{total:0,limit:1,offset:0,results:[]}}
    vi.mocked(trainingPlansApi.get).mockResolvedValueOnce(existing).mockResolvedValueOnce(existing).mockRejectedValueOnce(httpError(404,'not_found'))
    vi.mocked(trainingPlansApi.update).mockRejectedValue(httpError(404,'not_found'))
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/51/edit')
    await wrapper.get('[data-testid="plan-title"]').setValue('必须保留的草稿')
    const form=wrapper.get('form')
    await form.trigger('submit');await flushPromises()
    expect(wrapper.get('[data-testid="plan-title"]').attributes('disabled')).toBeDefined()
    expect((wrapper.get('[data-testid="plan-title"]').element as HTMLInputElement).value).toBe('必须保留的草稿')
    await form.trigger('submit');await flushPromises()
    expect(trainingPlansApi.update).toHaveBeenCalledTimes(1)
  })

  it('locks deletion when DELETE 404 cannot reread the vanished plan',async()=>{
    const empty={...plan('51','paused'),linked_records:{total:0,limit:1,offset:0,results:[]}}
    vi.mocked(trainingPlansApi.get).mockResolvedValueOnce(empty).mockResolvedValueOnce(empty).mockRejectedValueOnce(httpError(404,'not_found'))
    vi.mocked(trainingPlansApi.remove).mockRejectedValue(httpError(404,'not_found'))
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/51/edit')
    const remove=wrapper.get('[data-testid="plan-delete"]')
    await remove.trigger('click');await flushPromises()
    expect(wrapper.find('[data-testid="plan-delete"]').exists()).toBe(false)
    await remove.trigger('click');await flushPromises()
    expect(trainingPlansApi.remove).toHaveBeenCalledTimes(1)
  })

  it('blocks non-trainers from T10 without any student or plan request',async()=>{
    const {wrapper}=await mountAt('/trainer/students/3/training-plans/edit','company_admin')
    expect(studentsApi.getDetail).not.toHaveBeenCalled()
    expect(trainingPlansApi.list).not.toHaveBeenCalled()
    expect(trainingPlansApi.get).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('仅训练师可维护训练规划')
  })
})
