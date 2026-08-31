import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import Vant, { showConfirmDialog } from 'vant'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { storesApi, type Store } from '@/api/modules/companies'
import { assessmentsApi, membershipChangesApi, studentsApi, type Assessment, type StudentProfile } from '@/api/modules/members'
import { useAuthStore } from '@/stores/auth'
import TrainerStudents from '@/views/trainer/Students.vue'
import TrainerStudentDetail from '@/views/trainer/StudentDetail.vue'
import TrainerAssessmentHistory from '@/views/trainer/AssessmentHistory.vue'
import TrainerAssessmentForm from '@/views/trainer/AssessmentForm.vue'

vi.mock('vant', async (importOriginal) => {
  const actual = await importOriginal<typeof import('vant')>()
  return { ...actual, showConfirmDialog: vi.fn().mockResolvedValue(undefined), showToast: vi.fn() }
})
vi.mock('@/api/modules/companies', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/companies')>()
  return { ...actual, storesApi: { ...actual.storesApi, getList: vi.fn() } }
})
vi.mock('@/api/modules/members', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/members')>()
  return {
    ...actual,
    studentsApi: { ...actual.studentsApi, getList: vi.fn(), getDetail: vi.fn(), create: vi.fn(), update: vi.fn() },
    assessmentsApi: { ...actual.assessmentsApi, getList: vi.fn(), getDetail: vi.fn(), create: vi.fn(), update: vi.fn() },
    membershipChangesApi: { ...actual.membershipChangesApi, getList: vi.fn() },
  }
})

const store: Store = { id: '11', company_id: '1', name: '中心店', address: '', contact_mobile: '', business_hours: '', weekly_business_hours: { mon: [], tue: [], wed: [], thu: [], fri: [], sat: [], sun: [] }, status: 'active', rooms: [], created_at: '', updated_at: '' }
const profile = (id: string, trainerId: string, name: string): StudentProfile => ({
  id, company_id: '1', account: { id: `a${id}`, mobile: `1380000000${id}`, name, avatar: '', status: 'active' },
  home_store: { id: '11', name: '中心店' }, primary_trainer: { id: trainerId, name: `训练师${trainerId}` },
  gender: 'unspecified', birth_date: null, emergency_contact: '', health_notes: '', injury_history: '', contraindications: '', training_goal: '', preferred_style: '', status: 'active',
  membership: { kind: 'count', starts_on: '2026-08-01', expires_on: '2027-08-01', balance: 10, validity_status: 'active' }, latest_assessment: null, latest_class_date: null, created_at: '', updated_at: '',
})
const assessment: Assessment = { id: '7', company_id: '1', student_id: '3', recorder: { id: '21', name: '训练师21' }, assess_date: '2026-08-20', height: 168, weight: 55, posture_spine: '脊柱稳定', posture_pelvis: '骨盆中立', posture_shoulder: '肩颈放松', flexibility_score: 7, core_strength_score: 8, photos: [], notes: '保持练习', created_at: '', updated_at: '' }

async function mountStudents(role: 'trainer' | 'company_admin' = 'trainer') {
  const pinia = createPinia(); setActivePinia(pinia)
  useAuthStore().user = { id: '21', mobile: '13800000021', name: '训练师21', avatar: '', role, company_id: '1', primary_store_id: '11', status: 'active' }
  const wrapper = mount(TrainerStudents, { global: { plugins: [pinia, Vant], stubs: {
    RouterLink: { props: ['to'], template: '<a><slot/></a>' },
    'van-dialog': { props: ['show'], emits: ['update:show'], template: '<div v-if="show"><slot/></div>' },
  } } })
  await flushPromises()
  return wrapper
}

async function mountDetail(path = '/trainer/students/3') {
  const pinia = createPinia(); setActivePinia(pinia)
  useAuthStore().user = { id: '21', mobile: '13800000021', name: '训练师21', avatar: '', role: 'trainer', company_id: '1', primary_store_id: '11', status: 'active' }
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/trainer/students/:id', component: TrainerStudentDetail }] })
  await router.push(path); await router.isReady()
  const wrapper = mount({ template: '<router-view />' }, { global: { plugins: [pinia, router, Vant], stubs: { PrivateMediaImage: true, MembershipChangeTimeline: { props: ['items'], template: '<div data-testid="membership-timeline">{{items.length}}</div>' } } } })
  await flushPromises()
  return { wrapper, router }
}
async function mountHistory(path='/trainer/students/3/assessments'){
  const pinia=createPinia();setActivePinia(pinia);useAuthStore().user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role:'trainer',company_id:'1',primary_store_id:'11',status:'active'}
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/trainer/students/:id/assessments',component:TrainerAssessmentHistory}]});await router.push(path);await router.isReady()
  const wrapper=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant],stubs:{PrivateMediaImage:true}}});await flushPromises();return{wrapper,router}
}
async function mountAssessment(path='/trainer/students/3/assessments/new',role:'trainer'|'company_admin'='trainer'){
  const pinia=createPinia();setActivePinia(pinia);useAuthStore().user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role,company_id:'1',primary_store_id:'11',status:'active'}
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/trainer/students/:id',component:{template:'<div/>'}},{path:'/trainer/students/:id/assessments/new',component:TrainerAssessmentForm},{path:'/trainer/students/:id/assessments/:assessmentId',component:TrainerAssessmentForm}]});await router.push(path);await router.isReady()
  const wrapper=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant],stubs:{PrivateImageUploader:{props:['modelValue'],emits:['update:modelValue','busy'],setup(_p,ctx){ctx.expose({markBound:vi.fn(),managedReferences:()=>[]})},template:'<div><button data-testid="emit-foreign-photo" type="button" @click="$emit(\'update:modelValue\',[\'media:foreign\'])">foreign</button></div>'}}}});await flushPromises();return{wrapper,router}
}

describe('F-TRAINER-02 T05 responsible students', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(storesApi.getList).mockResolvedValue([store])
    vi.mocked(studentsApi.getList).mockResolvedValue([profile('3', '21', '本人学员'), profile('4', '22', '越界学员')])
  })

  it('makes zero student and store requests when directly mounted by a non-trainer', async () => {
    const wrapper = await mountStudents('company_admin')
    expect(studentsApi.getList).not.toHaveBeenCalled()
    expect(storesApi.getList).not.toHaveBeenCalled()
    expect(wrapper.find('[data-testid="trainer-create-open"]').exists()).toBe(false)
  })

  it('uses JWT-only list scope and drops a cross-trainer response before rendering', async () => {
    const wrapper = await mountStudents()
    expect(studentsApi.getList).toHaveBeenCalledWith({})
    expect(wrapper.text()).toContain('本人学员')
    expect(wrapper.text()).not.toContain('越界学员')
  })

  it('isolates store-reference failure and creates with the exact trainer body including an optional birth date',async()=>{
    vi.mocked(storesApi.getList).mockRejectedValueOnce(new Error('technical-secret'))
    let wrapper=await mountStudents();expect(wrapper.text()).toContain('本人学员');expect(wrapper.text()).toContain('门店选项读取失败');expect(wrapper.text()).not.toContain('technical-secret');wrapper.unmount()
    vi.mocked(storesApi.getList).mockResolvedValueOnce([store]);vi.mocked(studentsApi.create).mockResolvedValue(profile('9','21','新学员'))
    wrapper=await mountStudents();await wrapper.get('[data-testid="trainer-create-open"]').trigger('click');await wrapper.get('[data-testid="trainer-create-name"]').setValue('新学员');await wrapper.get('[data-testid="trainer-create-mobile"]').setValue('13900000009');await wrapper.get('[data-testid="trainer-create-password"]').setValue('strong-pass');await wrapper.get('[data-testid="trainer-create-birth-date"]').setValue('2000-02-29');await wrapper.get('[data-testid="trainer-create-expires"]').setValue('2027-08-01');await wrapper.get('[data-testid="trainer-create-form"]').trigger('submit');await flushPromises()
    expect(studentsApi.create).toHaveBeenCalledWith({mobile:'13900000009',password:'strong-pass',name:'新学员',home_store_id:11,gender:'unspecified',birth_date:'2000-02-29',training_goal:'',health_notes:'',membership_kind:'count',membership_starts_on:expect.any(String),membership_expires_on:'2027-08-01',membership_balance:0})
  })

  it('confirms dirty dialog cancellation and resets abandoned input',async()=>{
    const wrapper=await mountStudents();await wrapper.get('[data-testid="trainer-create-open"]').trigger('click');await wrapper.get('[data-testid="trainer-create-name"]').setValue('未保存');await wrapper.get('.student-dialog-form .secondary').trigger('click');await flushPromises();expect(showConfirmDialog).toHaveBeenCalledTimes(1);await wrapper.get('[data-testid="trainer-create-open"]').trigger('click');expect((wrapper.get('[data-testid="trainer-create-name"]').element as HTMLInputElement).value).toBe('')
  })
})

describe('F-TRAINER-02 T06 student detail partitions and write preflight', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(studentsApi.getDetail).mockResolvedValue(profile('3', '21', '本人学员'))
    vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment])
    vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
  })

  it('keeps successful core and membership facts when the assessment partition fails', async () => {
    vi.mocked(assessmentsApi.getList).mockRejectedValueOnce(new Error('technical-secret'))
    const { wrapper } = await mountDetail()
    expect(wrapper.text()).toContain('本人学员')
    expect(wrapper.find('[data-testid="membership-timeline"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('身体评估读取失败')
    expect(wrapper.text()).not.toContain('technical-secret')
    expect(wrapper.find('[data-testid="assessment-retry"]').exists()).toBe(true)
  })

  it('rechecks current responsibility before profile PATCH and makes zero write after reassignment', async () => {
    vi.mocked(studentsApi.getDetail)
      .mockResolvedValueOnce(profile('3', '21', '本人学员'))
      .mockResolvedValueOnce(profile('3', '22', '已转交学员'))
    const { wrapper } = await mountDetail()
    await wrapper.get('[data-testid="trainer-profile-edit"]').trigger('click')
    await wrapper.get('[data-testid="trainer-profile-goal"]').setValue('新目标')
    await wrapper.get('[data-testid="trainer-profile-form"]').trigger('submit')
    await flushPromises()
    expect(studentsApi.update).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('已转为只读')
    expect(wrapper.text()).toContain('已转交学员')
  })

  it('clears student A facts while student B is pending and accepts only the latest route response',async()=>{
    const {wrapper,router}=await mountDetail();let resolveB!:(value:StudentProfile)=>void;vi.mocked(studentsApi.getDetail).mockImplementation(id=>id==='4'?new Promise(resolve=>{resolveB=resolve}):Promise.resolve(profile('3','21','本人学员')))
    await router.push('/trainer/students/4');await flushPromises();expect(wrapper.text()).not.toContain('本人学员');resolveB(profile('4','21','第二学员'));await flushPromises();expect(wrapper.text()).toContain('第二学员')
  })

  it('maps only profile field names and keeps technical details out of a failed PATCH',async()=>{
    vi.mocked(studentsApi.update).mockRejectedValueOnce({isAxiosError:true,response:{status:400,data:{error:{code:'technical-code',message:'technical-secret',details:{fields:{training_goal:[{code:'bad',message:'technical-secret'}],company_id:['technical-secret']}}}}}})
    const {wrapper}=await mountDetail();await wrapper.get('[data-testid="trainer-profile-edit"]').trigger('click');await wrapper.get('[data-testid="trainer-profile-goal"]').setValue('新目标');await wrapper.get('[data-testid="trainer-profile-form"]').trigger('submit');await flushPromises();expect(wrapper.text()).toContain('请检查训练目标');expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('company_id')
  })
})

describe('F-TRAINER-02 T07 assessment history',()=>{
  beforeEach(()=>{vi.clearAllMocks();vi.mocked(studentsApi.getDetail).mockResolvedValue(profile('3','21','本人学员'));vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment])})
  it('renders all posture facts with safe labels and keeps core when timeline fails',async()=>{
    const {wrapper}=await mountHistory()
    expect(wrapper.text()).toContain('脊柱稳定');expect(wrapper.text()).toContain('骨盆中立');expect(wrapper.text()).toContain('肩颈放松')
    vi.mocked(assessmentsApi.getList).mockRejectedValueOnce(new Error('technical-secret'))
    await wrapper.get('[data-testid="assessment-history-refresh"]').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('本人学员');expect(wrapper.text()).toContain('身体评估时间线读取失败');expect(wrapper.text()).not.toContain('technical-secret')
  })

  it('does not show student A timeline under student B while B facts are pending',async()=>{
    const {wrapper,router}=await mountHistory();let resolveB!:(value:StudentProfile)=>void;vi.mocked(studentsApi.getDetail).mockImplementation(id=>id==='4'?new Promise(resolve=>{resolveB=resolve}):Promise.resolve(profile('3','21','本人学员')));vi.mocked(assessmentsApi.getList).mockImplementation(id=>Promise.resolve(id==='4'?[]:[assessment]))
    await router.push('/trainer/students/4/assessments');await flushPromises();expect(wrapper.text()).not.toContain('本人学员');expect(wrapper.text()).not.toContain('脊柱稳定');resolveB(profile('4','21','第二学员'));await flushPromises();expect(wrapper.text()).toContain('第二学员')
  })
})

describe('F-TRAINER-02 T08 assessment write authorization',()=>{
  beforeEach(()=>{vi.clearAllMocks();vi.mocked(studentsApi.getDetail).mockResolvedValue(profile('3','21','本人学员'));vi.mocked(assessmentsApi.getDetail).mockResolvedValue(assessment);vi.mocked(assessmentsApi.create).mockResolvedValue(assessment);vi.mocked(assessmentsApi.update).mockResolvedValue(assessment)})
  it('restores new-assessment writing after the required student fact retry succeeds',async()=>{
    vi.mocked(studentsApi.getDetail).mockRejectedValueOnce(new Error('temporary failure'))
    const {wrapper}=await mountAssessment()
    expect(wrapper.find('button[type="submit"]').exists()).toBe(false)
    await wrapper.get('[data-testid="student-facts-retry"]').trigger('click');await flushPromises()
    expect(wrapper.get('button[type="submit"]').text()).toBe('保存评估')
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.create).toHaveBeenCalledTimes(1)
  })
  it('restores edit writing only after the failed assessment fact retry succeeds',async()=>{
    vi.mocked(assessmentsApi.getDetail).mockRejectedValueOnce(new Error('temporary failure'))
    const {wrapper}=await mountAssessment('/trainer/students/3/assessments/7')
    expect(wrapper.find('button[type="submit"]').exists()).toBe(false)
    await wrapper.get('[data-testid="assessment-facts-retry"]').trigger('click');await flushPromises()
    expect(wrapper.get('button[type="submit"]').text()).toBe('保存评估')
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.update).toHaveBeenCalledTimes(1)
  })
  it('keeps edit writing locked when the assessment fact still fails after student succeeds',async()=>{
    vi.mocked(assessmentsApi.getDetail).mockRejectedValue(new Error('persistent failure'))
    const {wrapper}=await mountAssessment('/trainer/students/3/assessments/7')
    await wrapper.get('[data-testid="assessment-facts-retry"]').trigger('click');await flushPromises()
    expect(wrapper.find('button[type="submit"]').exists()).toBe(false)
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.update).not.toHaveBeenCalled()
  })
  it.each([
    ['reassigned student',profile('3','22','已转交学员')],
    ['disabled student',{...profile('3','21','停用学员'),status:'disabled' as const}],
    ['disabled account',{...profile('3','21','账号停用学员'),account:{...profile('3','21','账号停用学员').account,status:'disabled' as const}}],
  ])('keeps writing locked with zero POST when retry returns a %s',async(_label,retryStudent)=>{
    vi.mocked(studentsApi.getDetail).mockRejectedValueOnce(new Error('temporary failure')).mockResolvedValue(retryStudent)
    const {wrapper}=await mountAssessment()
    await wrapper.get('[data-testid="student-facts-retry"]').trigger('click');await flushPromises()
    expect(wrapper.find('button[type="submit"]').exists()).toBe(false)
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.create).not.toHaveBeenCalled()
  })
  it('keeps edit writing locked with zero PATCH when retry returns another recorder',async()=>{
    vi.mocked(assessmentsApi.getDetail).mockRejectedValueOnce(new Error('temporary failure')).mockResolvedValue({...assessment,recorder:{id:'22',name:'其他训练师'}})
    const {wrapper}=await mountAssessment('/trainer/students/3/assessments/7')
    await wrapper.get('[data-testid="assessment-facts-retry"]').trigger('click');await flushPromises()
    expect(wrapper.find('button[type="submit"]').exists()).toBe(false)
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.update).not.toHaveBeenCalled()
  })
  it('makes zero write when responsibility changes during the open form',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValueOnce(profile('3','21','本人学员')).mockResolvedValueOnce(profile('3','22','已转交学员'))
    const {wrapper}=await mountAssessment()
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.create).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('已转为只读')
  })
  it('rejects a media reference that was not supplied by the current uploader session',async()=>{
    const {wrapper}=await mountAssessment()
    await wrapper.get('[data-testid="emit-foreign-photo"]').trigger('click')
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.create).not.toHaveBeenCalled()
  })
  it('rechecks recorder ownership before an edit and makes zero PATCH after recorder changes',async()=>{
    vi.mocked(assessmentsApi.getDetail).mockResolvedValueOnce(assessment).mockResolvedValueOnce({...assessment,recorder:{id:'22',name:'其他训练师'}})
    const {wrapper}=await mountAssessment('/trainer/students/3/assessments/7');await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises();expect(assessmentsApi.update).not.toHaveBeenCalled();expect(wrapper.text()).toContain('已转为只读')
  })
  it('blocks a direct non-trainer submit and safely maps a whitelisted 400 field',async()=>{
    let mounted=await mountAssessment('/trainer/students/3/assessments/new','company_admin');await mounted.wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');expect(assessmentsApi.create).not.toHaveBeenCalled();mounted.wrapper.unmount()
    vi.mocked(assessmentsApi.create).mockRejectedValueOnce({isAxiosError:true,response:{status:400,data:{error:{code:'technical-code',message:'technical-secret',details:{fields:{posture_spine:[{code:'bad',message:'technical-secret'}],company_id:['technical-secret']}}}}}})
    mounted=await mountAssessment();await mounted.wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises();expect(mounted.wrapper.text()).toContain('请检查脊柱评估');expect(mounted.wrapper.text()).not.toContain('technical-secret');expect(mounted.wrapper.text()).not.toContain('company_id')
  })
  it('clears old assessment facts on a route change and ignores the stale route response',async()=>{
    const {wrapper,router}=await mountAssessment('/trainer/students/3/assessments/7');let resolveStudent!:(value:StudentProfile)=>void;vi.mocked(studentsApi.getDetail).mockImplementation(id=>id==='4'?new Promise(resolve=>{resolveStudent=resolve}):Promise.resolve(profile('3','21','本人学员')));vi.mocked(assessmentsApi.getDetail).mockImplementation((id)=>Promise.resolve(id==='4'?{...assessment,id:'8',student_id:'4',notes:'第二评估'}:assessment))
    await router.push('/trainer/students/4/assessments/8');await flushPromises();expect(wrapper.text()).not.toContain('本人学员');resolveStudent(profile('4','21','第二学员'));await flushPromises();expect(wrapper.text()).toContain('第二学员');expect((wrapper.get('textarea').element as HTMLTextAreaElement).value).toBe('第二评估')
  })
})
