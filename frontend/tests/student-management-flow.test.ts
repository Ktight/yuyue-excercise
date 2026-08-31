import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import Vant from 'vant'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usersApi, type AuthenticatedUser, type UserRole } from '@/api/modules/auth'
import { companiesApi, emptyWeeklyBusinessHours, storesApi, type Company, type Store } from '@/api/modules/companies'
import { assessmentsApi, membershipChangesApi, studentsApi, type StudentProfile } from '@/api/modules/members'
import { mediaApi } from '@/api/modules/media'
import AdminStudentsWorkspace from '@/components/admin/AdminStudentsWorkspace.vue'
import MembershipChangeTimeline from '@/components/domain/MembershipChangeTimeline.vue'
import { createAppRouter } from '@/router'
import { useAuthStore } from '@/stores/auth'
import TrainerStudents from '@/views/trainer/Students.vue'
import TrainerAssessmentForm from '@/views/trainer/AssessmentForm.vue'
import TrainerStudentDetail from '@/views/trainer/StudentDetail.vue'
import StudentAssessmentHistory from '@/views/student/AssessmentHistory.vue'

vi.mock('vant',async(importOriginal)=>{const actual=await importOriginal<typeof import('vant')>();return{...actual,showConfirmDialog:vi.fn().mockResolvedValue(undefined),showToast:vi.fn()}})

vi.mock('@/api/modules/auth', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/auth')>()
  return { ...actual, usersApi:{ ...actual.usersApi, getList:vi.fn() } }
})
vi.mock('@/api/modules/companies', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/companies')>()
  return { ...actual, companiesApi:{ ...actual.companiesApi, getList:vi.fn() }, storesApi:{ ...actual.storesApi, getList:vi.fn() } }
})
vi.mock('@/api/modules/members', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/members')>()
  return { ...actual, studentsApi:{ ...actual.studentsApi, getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn() }, assessmentsApi:{...actual.assessmentsApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn()},membershipChangesApi:{...actual.membershipChangesApi,getList:vi.fn()} }
})
vi.mock('@/api/modules/media',()=>({mediaApi:{uploadImage:vi.fn(),getAccess:vi.fn(),discard:vi.fn()}}))

const company:Company={id:'1',name:'晴空瑜伽',registration_slug:'qing',contact_name:'负责人',contact_mobile:'13800000000',contract_starts_on:'2026-01-01',contract_ends_on:'2027-01-01',status:'active',first_activated_at:'2026-01-01T00:00:00Z',created_at:'',updated_at:''}
const otherCompany:Company={...company,id:'2',name:'远山瑜伽'}
const store=(id:string,companyId='1',name=`门店${id}`,status:'active'|'disabled'='active'):Store=>({id,company_id:companyId,name,address:'',contact_mobile:'',business_hours:'',weekly_business_hours:emptyWeeklyBusinessHours(),status,rooms:[],created_at:'',updated_at:''})
const trainer=(id:string,companyId='1',status:'active'|'disabled'='active'):AuthenticatedUser=>({id,mobile:`1380000000${id}`,name:`训练师${id}`,avatar:'',role:'trainer',company_id:companyId,primary_store_id:null,status})
const student:StudentProfile={id:'3',company_id:'1',account:{id:'4',mobile:'13800000004',name:'林同学',avatar:'',status:'active'},home_store:{id:'11',name:'中心店'},primary_trainer:{id:'21',name:'训练师21'},gender:'unspecified',birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'',preferred_style:'',status:'active',membership:{kind:'count',starts_on:'2026-08-01',expires_on:'2027-08-01',balance:10,validity_status:'active'},latest_assessment:null,latest_class_date:null,created_at:'',updated_at:''}
const assessment={id:'7',company_id:'1',student_id:'3',recorder:{id:'99',name:'操作者'},assess_date:'2026-08-20',height:168,weight:55,posture_spine:'',posture_pelvis:'',posture_shoulder:'',flexibility_score:7,core_strength_score:8,photos:['media:bound'],notes:'',created_at:'',updated_at:''}
const markBound=vi.fn()
const shanghaiToday=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date())

async function mountAdmin(role:UserRole='super_admin'){
  const pinia=createPinia();setActivePinia(pinia)
  const auth=useAuthStore();auth.user={id:'99',mobile:'13800000099',name:'操作者',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'11':null,status:'active'}
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/admin/students',component:{template:'<div/>'}},{path:'/admin/students/:id',component:{template:'<div/>'}}]});await router.push('/admin/students');await router.isReady()
  const wrapper=mount(AdminStudentsWorkspace,{props:{mode:'list'},global:{plugins:[pinia,router,Vant],stubs:{RouterLink:{props:['to'],template:'<a><slot/></a>'},'van-dialog':{props:['show'],template:'<div v-if="show"><slot/></div>'}}}})
  await flushPromises();return{wrapper,auth,router}
}
async function mountAdminMode(mode:'detail'|'assessments'|'assessment-editor'|'membership',path:string,role:UserRole='company_admin'){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore()
  auth.user={id:'99',mobile:'13800000099',name:'操作者',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'11':null,status:'active'}
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/admin/students',component:{template:'<div/>'}},{path:'/admin/students/:id',component:{template:'<div/>'}},{path:'/admin/students/:id/assessments',component:{template:'<div/>'}},{path:'/admin/students/:id/assessments/new',component:{template:'<div/>'}},{path:'/admin/students/:id/assessments/:assessmentId',component:{template:'<div/>'}},{path:'/admin/students/:id/membership',component:{template:'<div/>'}}]});await router.push(path);await router.isReady()
  const wrapper=mount(AdminStudentsWorkspace,{
    props:{mode},
    global:{plugins:[pinia,router,Vant],stubs:{
      RouterLink:{props:['to'],template:'<a><slot/></a>'},
      PrivateImageUploader:{props:['modelValue'],emits:['update:modelValue','busy'],setup(_props:unknown,context:any){context.expose({markBound})},template:'<div data-testid="uploader"><button data-testid="uploader-add" type="button" @click="$emit(\'update:modelValue\',[\'media:new\'])">加入图片</button><button data-testid="uploader-remove" type="button" @click="$emit(\'update:modelValue\',[])">移除图片</button></div>'},
    }},
  })
  await flushPromises();return{wrapper,router,auth}
}
async function mountTrainer(primaryStoreId:string|null){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore()
  auth.user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role:'trainer',company_id:'1',primary_store_id:primaryStoreId,status:'active'}
  const wrapper=mount(TrainerStudents,{global:{plugins:[pinia,Vant],stubs:{RouterLink:{props:['to'],template:'<a><slot/></a>'},'van-dialog':{props:['show'],template:'<div v-if="show"><slot/></div>'}}}})
  await flushPromises();return wrapper
}
async function mountTrainerAssessment(){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore()
  auth.user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role:'trainer',company_id:'1',primary_store_id:null,status:'active'}
  const router=createRouter({history:createMemoryHistory(),routes:[{path:'/trainer/students/:id',component:{template:'<div/>'}},{path:'/trainer/students/:id/assessments/new',component:TrainerAssessmentForm}]})
  await router.push('/trainer/students/3/assessments/new');await router.isReady()
  const wrapper=mount(TrainerAssessmentForm,{global:{plugins:[pinia,router,Vant],stubs:{
    RouterLink:{props:['to'],template:'<a><slot/></a>'},
    PrivateImageUploader:{props:['modelValue'],emits:['update:modelValue','busy'],setup(_props:unknown,context:any){context.expose({markBound})},template:'<div><span>{{ modelValue }}</span><button data-testid="trainer-uploader-add" type="button" @click="$emit(\'update:modelValue\',[\'media:trainer-new\'])">加入图片</button></div>'},
  }}})
  await flushPromises();return{wrapper,router}
}
async function mountRealTrainerAssessment(path='/trainer/students/3/assessments/new'){
  const pinia=createPinia();setActivePinia(pinia);useAuthStore().user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role:'trainer',company_id:'1',primary_store_id:null,status:'active'}
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/trainer/students/:id',component:{template:'<div data-testid="trainer-detail"/>'}},
    {path:'/trainer/students/:id/assessments/new',component:TrainerAssessmentForm},
    {path:'/trainer/students/:id/assessments/:assessmentId',component:TrainerAssessmentForm},
    {path:'/exit',component:{template:'<div data-testid="exit"/>'}},
  ]});await router.push(path);await router.isReady()
  const wrapper=mount({template:'<router-view />'},{global:{plugins:[pinia,router,Vant]}});await flushPromises()
  return{wrapper,router}
}
async function uploadAssessmentImage(wrapper:ReturnType<typeof mount>){
  const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'assessment.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises()
}

describe('F-ADMIN-04 student list and direct creation',()=>{
  beforeEach(()=>{
    vi.clearAllMocks()
    vi.mocked(companiesApi.getList).mockResolvedValue([company,otherCompany])
    vi.mocked(storesApi.getList).mockResolvedValue([store('11','1','中心店'),store('12','1','停用店','disabled'),store('22','2','远山店')])
    vi.mocked(usersApi.getList).mockResolvedValue([trainer('21'),trainer('22','1','disabled'),trainer('31','2')])
    vi.mocked(studentsApi.getList).mockResolvedValue([student])
    vi.mocked(assessmentsApi.getList).mockResolvedValue([]);vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
    vi.mocked(studentsApi.create).mockResolvedValue(student)
    vi.mocked(mediaApi.discard).mockResolvedValue(undefined)
    Object.defineProperty(URL,'createObjectURL',{value:vi.fn(()=> 'blob:assessment'),configurable:true})
    Object.defineProperty(URL,'revokeObjectURL',{value:vi.fn(),configurable:true})
    markBound.mockReset()
  })

  it('uses scoped name selectors, exact filters, and clears all filters',async()=>{
    const {wrapper}=await mountAdmin('company_admin')
    expect(wrapper.text()).toContain('中心店');expect(wrapper.text()).toContain('训练师21')
    expect(wrapper.text()).not.toContain('主要训练师编号')
    await wrapper.get('[data-testid="student-filter-q"]').setValue('林')
    await wrapper.get('[data-testid="student-filter-store"]').setValue('11')
    await wrapper.get('[data-testid="student-filter-trainer"]').setValue('21')
    await wrapper.get('[data-testid="student-filter-membership"]').setValue('active')
    await wrapper.get('.student-toolbar').trigger('submit');await flushPromises()
    expect(studentsApi.getList).toHaveBeenLastCalledWith({q:'林',home_store_id:'11',primary_trainer_id:'21',membership_status:'active'})
    await wrapper.get('[data-testid="student-filter-clear"]').trigger('click');await flushPromises()
    expect(studentsApi.getList).toHaveBeenLastCalledWith({})
  })

  it('keeps the latest list result and preserves rows when reference data fails',async()=>{
    let resolveOld!:(value:StudentProfile[])=>void
    vi.mocked(studentsApi.getList).mockResolvedValueOnce([student]).mockReturnValueOnce(new Promise(resolve=>{resolveOld=resolve})).mockResolvedValueOnce([{...student,id:'8',account:{...student.account,name:'最新学员'}}])
    vi.mocked(storesApi.getList).mockRejectedValueOnce(new Error('secret'))
    const {wrapper}=await mountAdmin('company_admin')
    await wrapper.get('[data-testid="student-filter-q"]').setValue('新')
    await wrapper.get('.student-toolbar').trigger('submit');await flushPromises()
    await wrapper.get('.student-toolbar').trigger('submit');await flushPromises()
    resolveOld([student]);await flushPromises()
    expect(wrapper.text()).toContain('最新学员');expect(wrapper.text()).not.toContain('林同学')
    expect(wrapper.text()).toContain('门店和训练师选项读取失败')
  })

  it.each([400,403,404,409,500])('keeps technical list error details out of the DOM for HTTP %s',async(status)=>{
    vi.mocked(studentsApi.getList).mockRejectedValueOnce({isAxiosError:true,response:{status,data:{error:{code:'technical_code',message:'technical-secret'},detail:'technical-secret'}}})
    const {wrapper}=await mountAdmin('company_admin')
    expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('technical_code')
  })

  it('creates for a selected tenant with exact body and clears the password only after atomic success',async()=>{
    const {wrapper}=await mountAdmin('super_admin')
    await wrapper.get('[data-testid="student-create-open"]').trigger('click');await flushPromises()
    await wrapper.get('[data-testid="create-company"]').setValue('1');await flushPromises()
    expect(wrapper.get('[data-testid="create-store"]').findAll('option').map(o=>o.text())).toContain('中心店')
    expect(wrapper.get('[data-testid="create-store"]').findAll('option').map(o=>o.text())).not.toContain('停用店')
    await wrapper.get('[data-testid="create-name"]').setValue('新学员')
    await wrapper.get('[data-testid="create-mobile"]').setValue('13900000000')
    await wrapper.get('[data-testid="create-password"]').setValue('strong-pass')
    await wrapper.get('[data-testid="create-store"]').setValue('11')
    await wrapper.get('[data-testid="create-trainer"]').setValue('21')
    await wrapper.get('[data-testid="create-expires"]').setValue('2027-08-01')
    await wrapper.get('[data-testid="create-balance"]').setValue('12')
    await wrapper.get('[data-testid="create-form"]').trigger('submit');await flushPromises()
    expect(studentsApi.create).toHaveBeenCalledWith({mobile:'13900000000',password:'strong-pass',name:'新学员',company_id:1,home_store_id:11,primary_trainer_id:21,membership_kind:'count',membership_starts_on:expect.any(String),membership_expires_on:'2027-08-01',membership_balance:12})
    await wrapper.get('[data-testid="student-create-open"]').trigger('click');await flushPromises()
    expect((wrapper.get('[data-testid="create-password"]').element as HTMLInputElement).value).toBe('')
  })

  it('lets a trainer without a primary store choose only an active company store and never override assignment',async()=>{
    const wrapper=await mountTrainer(null)
    await wrapper.get('[data-testid="trainer-create-open"]').trigger('click');await flushPromises()
    const choices=wrapper.get('[data-testid="trainer-create-store"]').findAll('option').map(option=>option.text())
    expect(choices).toContain('中心店');expect(choices).not.toContain('停用店');expect(choices).not.toContain('远山店')
    await wrapper.get('[data-testid="trainer-create-name"]').setValue('训练学员')
    await wrapper.get('[data-testid="trainer-create-mobile"]').setValue('13900000001')
    await wrapper.get('[data-testid="trainer-create-password"]').setValue('strong-pass')
    await wrapper.get('[data-testid="trainer-create-store"]').setValue('11')
    await wrapper.get('[data-testid="trainer-create-expires"]').setValue('2027-08-01')
    await wrapper.get('[data-testid="trainer-create-form"]').trigger('submit');await flushPromises()
    expect(studentsApi.create).toHaveBeenCalledWith({mobile:'13900000001',password:'strong-pass',name:'训练学员',home_store_id:11,gender:'unspecified',training_goal:'',health_notes:'',membership_kind:'count',membership_starts_on:expect.any(String),membership_expires_on:'2027-08-01',membership_balance:0})
    await wrapper.get('[data-testid="trainer-create-open"]').trigger('click');await flushPromises()
    expect((wrapper.get('[data-testid="trainer-create-password"]').element as HTMLInputElement).value).toBe('')
  })

  it('locks store-manager creation to the JWT primary store and omits company scope from the body',async()=>{
    const {wrapper}=await mountAdmin('store_manager')
    await wrapper.get('[data-testid="student-create-open"]').trigger('click');await flushPromises()
    expect(wrapper.get('[data-testid="create-store"]').findAll('option').map(option=>option.text())).toEqual(['请选择','中心店'])
    await wrapper.get('[data-testid="create-name"]').setValue('门店学员');await wrapper.get('[data-testid="create-mobile"]').setValue('13900000008');await wrapper.get('[data-testid="create-password"]').setValue('strong-pass');await wrapper.get('[data-testid="create-store"]').setValue('11');await wrapper.get('[data-testid="create-expires"]').setValue('2027-08-01')
    await wrapper.get('[data-testid="create-form"]').trigger('submit');await flushPromises()
    expect(studentsApi.create).toHaveBeenCalledWith(expect.not.objectContaining({company_id:expect.anything()}))
    expect(studentsApi.create).toHaveBeenCalledWith(expect.objectContaining({home_store_id:11}))
  })

  it('hard-validates trainer creation and reports atomic failure without losing input',async()=>{
    vi.mocked(studentsApi.create).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code:'account_mobile_conflict',message:'technical'}}}})
    const wrapper=await mountTrainer('11');await wrapper.get('[data-testid="trainer-create-open"]').trigger('click');await flushPromises()
    await wrapper.get('[data-testid="trainer-create-name"]').setValue('训练学员');await wrapper.get('[data-testid="trainer-create-mobile"]').setValue('13900000001');await wrapper.get('[data-testid="trainer-create-password"]').setValue('strong-pass');await wrapper.get('[data-testid="trainer-create-expires"]').setValue('2027-08-01')
    await wrapper.get('[data-testid="trainer-create-form"]').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('均未创建');expect(wrapper.text()).not.toContain('technical')
    expect((wrapper.get('[data-testid="trainer-create-password"]').element as HTMLInputElement).value).toBe('strong-pass')
  })

  it('keeps ADM19 account/profile usable when assessments fail and exposes an isolated retry',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockRejectedValue(new Error('secret'));vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
    const {wrapper}=await mountAdminMode('detail','/admin/students/3')
    expect(wrapper.text()).toContain('林同学');expect(wrapper.text()).toContain('体测记录读取失败')
    expect(wrapper.find('[data-testid="student-profile-edit"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="assessment-retry"]').exists()).toBe(true)
  })

  it('keeps technical core-detail error content out of the DOM',async()=>{
    vi.mocked(studentsApi.getDetail).mockRejectedValueOnce({isAxiosError:true,response:{status:403,data:{error:{code:'scope_technical',message:'technical-secret'},detail:'technical-secret'}}})
    const {wrapper}=await mountAdminMode('detail','/admin/students/3')
    expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('scope_technical')
  })

  it('assigns or removes only a visible active trainer and reconciles an active-plan conflict',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([]);vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
    vi.mocked(studentsApi.update).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{code:'student_has_active_training_plan',message:'technical'}}}}).mockResolvedValueOnce({...student,primary_trainer:null})
    const {wrapper}=await mountAdminMode('detail','/admin/students/3')
    await wrapper.get('[data-testid="trainer-assignment-open"]').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('进行中的训练规划')
    await wrapper.get('[data-testid="trainer-assignment-select"]').setValue('')
    await wrapper.findAll('form').find(form=>form.find('[data-testid="trainer-assignment-submit"]').exists())!.trigger('submit');await flushPromises()
    expect(studentsApi.update).toHaveBeenCalledWith('3',{primary_trainer_id:null})
    expect(wrapper.text()).toContain('必须先完成或暂停进行中的训练规划')
    expect(wrapper.text()).not.toContain('technical')
  })

  it('changes profile status without optimism and explains that restoration does not restore cancelled work',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([]);vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
    vi.mocked(studentsApi.update).mockResolvedValue({...student,status:'disabled'})
    const {wrapper}=await mountAdminMode('detail','/admin/students/3')
    await wrapper.get('[data-testid="student-status-action"]').trigger('click');await flushPromises()
    expect(studentsApi.update).toHaveBeenCalledWith('3',{status:'disabled'})
    expect(wrapper.text()).toContain('停用')
    expect(wrapper.text()).toContain('恢复不会恢复已取消')
  })

  it('keeps store-manager profile writes to the field whitelist without migration or state fields',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(studentsApi.update).mockResolvedValue({...student,training_goal:'改善体态'})
    const {wrapper}=await mountAdminMode('detail','/admin/students/3','store_manager')
    await wrapper.get('[data-testid="student-profile-edit"]').trigger('click');await flushPromises()
    const forms=wrapper.findAll('form');const profile=forms.find(item=>item.text().includes('训练目标'))!
    const goal=profile.findAll('input').find(item=>item.element.getAttribute('type')!=='date')
    expect(profile.text()).not.toContain('主门店')
    await goal?.setValue('改善体态');await profile.trigger('submit');await flushPromises()
    expect(studentsApi.update).toHaveBeenCalledWith('3',expect.not.objectContaining({home_store_id:expect.anything(),status:expect.anything(),primary_trainer_id:expect.anything()}))
  })

  it.each([
    ['renew',{membership_change_type:'renew',membership_change_reason:'续期',membership_starts_on:'2026-09-01',membership_expires_on:'2027-09-01'}],
    ['replace',{membership_change_type:'replace',membership_change_reason:'换卡',membership_kind:'stored_value',membership_starts_on:'2026-09-01',membership_expires_on:'2027-09-01',membership_balance:5000}],
    ['balance_correction',{membership_change_type:'balance_correction',membership_change_reason:'盘点',membership_balance:7}],
  ] as const)('submits an exact %s membership patch',async(type,expected)=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(membershipChangesApi.getList).mockResolvedValue([]);vi.mocked(studentsApi.update).mockResolvedValue(student)
    const {wrapper}=await mountAdminMode('membership','/admin/students/3/membership')
    await wrapper.get('[data-testid="membership-type"]').setValue(type)
    if(type!=='balance_correction'){await wrapper.get('[data-testid="membership-starts"]').setValue('2026-09-01');await wrapper.get('[data-testid="membership-expires"]').setValue('2027-09-01')}
    if(type==='replace')await wrapper.get('[data-testid="membership-kind"]').setValue('stored_value')
    if(type!=='renew')await wrapper.get('[data-testid="membership-balance"]').setValue(type==='replace'?'5000':'7')
    await wrapper.get('[data-testid="membership-reason"]').setValue(type==='renew'?'续期':type==='replace'?'换卡':'盘点')
    await wrapper.get('.membership-editor').trigger('submit');await flushPromises()
    expect(studentsApi.update).toHaveBeenCalledWith('3',expected)
  })

  it('keeps a successful membership patch while isolating an audit refresh failure',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(membershipChangesApi.getList).mockResolvedValueOnce([]).mockRejectedValueOnce(new Error('secret')).mockResolvedValueOnce([]);vi.mocked(studentsApi.update).mockResolvedValue({...student,membership:{...student.membership,expires_on:'2027-09-01'}})
    const {wrapper}=await mountAdminMode('membership','/admin/students/3/membership')
    await wrapper.get('[data-testid="membership-starts"]').setValue('2026-09-01');await wrapper.get('[data-testid="membership-expires"]').setValue('2027-09-01');await wrapper.get('[data-testid="membership-reason"]').setValue('续期')
    await wrapper.get('.membership-editor').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('权益已保存但记录刷新失败')
    expect(wrapper.text()).not.toContain('secret')
    await wrapper.get('[data-testid="membership-audit-retry"]').trigger('click');await flushPromises()
    expect(membershipChangesApi.getList).toHaveBeenCalledTimes(3)
  })

  it('lets all managers reach an assessment detail while keeping create company-admin only',()=>{
    const router=createAppRouter(createPinia())
    const detail=router.getRoutes().find(route=>route.name==='admin-assessment-detail')
    expect(detail?.meta.roles).toEqual(['super_admin','company_admin','store_manager'])
    const create=router.getRoutes().find(route=>route.path==='/admin/students/:id/assessments/new')
    expect(create?.meta.roles).toEqual(['company_admin'])
  })

  it.each(['super_admin','store_manager'] as const)('renders the real admin assessment detail read-only for %s',async(role)=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment]);vi.mocked(assessmentsApi.getDetail).mockResolvedValue(assessment)
    const {wrapper}=await mountAdminMode('assessment-editor','/admin/students/3/assessments/7',role)
    expect(wrapper.text()).toContain('当前角色只读');expect(wrapper.find('[data-testid="uploader"]').exists()).toBe(false)
    expect(wrapper.find('[data-testid="assessment-form"] button[type="submit"]').exists()).toBe(false);expect(wrapper.text()).not.toContain('删除评估')
  })

  it('keeps technical assessment-detail errors out of the DOM',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([])
    vi.mocked(assessmentsApi.getDetail).mockRejectedValue({isAxiosError:true,response:{status:500,data:{error:{code:'internal_technical',message:'technical-secret'},detail:'technical-secret'}}})
    const {wrapper}=await mountAdminMode('assessment-editor','/admin/students/3/assessments/7')
    expect(wrapper.text()).not.toContain('technical-secret');expect(wrapper.text()).not.toContain('internal_technical')
  })

  it('hard-validates an assessment and marks returned references bound before navigation',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([]);vi.mocked(assessmentsApi.create).mockResolvedValue({...assessment,photos:['media:new']})
    const {wrapper,router}=await mountAdminMode('assessment-editor','/admin/students/3/assessments/new')
    await wrapper.get('[data-testid="uploader-add"]').trigger('click')
    await wrapper.get('[data-testid="assessment-height"]').setValue('168')
    await wrapper.get('[data-testid="assessment-flexibility"]').setValue('7')
    await wrapper.get('[data-testid="assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.create).toHaveBeenCalledWith('3',{assess_date:shanghaiToday(),height:168,weight:null,posture_spine:'',posture_pelvis:'',posture_shoulder:'',flexibility_score:7,core_strength_score:null,photos:['media:new'],notes:''})
    expect(markBound).toHaveBeenCalledWith(['media:new'])
    expect(router.currentRoute.value.path).toBe('/admin/students/3/assessments')
  })

  it('keeps an unbound assessment reference and input when business binding fails',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([]);vi.mocked(assessmentsApi.create).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'assessment_date_conflict',message:'technical'}}}})
    const {wrapper,router}=await mountAdminMode('assessment-editor','/admin/students/3/assessments/new')
    await wrapper.get('[data-testid="uploader-add"]').trigger('click');await wrapper.get('[data-testid="assessment-form"]').trigger('submit');await flushPromises()
    expect(markBound).not.toHaveBeenCalled();expect(router.currentRoute.value.path).toContain('/assessments/new')
    expect(wrapper.text()).toContain('同一天已有身体评估');expect(wrapper.text()).not.toContain('technical')
  })

  it('removes an already-bound assessment photo only through the assessment patch',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment]);vi.mocked(assessmentsApi.getDetail).mockResolvedValue(assessment);vi.mocked(assessmentsApi.update).mockResolvedValue({...assessment,photos:[]})
    const {wrapper}=await mountAdminMode('assessment-editor','/admin/students/3/assessments/7')
    await wrapper.get('[data-testid="uploader-remove"]').trigger('click');await wrapper.get('[data-testid="assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.update).toHaveBeenCalledWith('3','7',{assess_date:'2026-08-20',height:168,weight:55,posture_spine:'',posture_pelvis:'',posture_shoulder:'',flexibility_score:7,core_strength_score:8,photos:[],notes:''})
    expect(markBound).toHaveBeenCalledWith([])
    expect('delete' in assessmentsApi).toBe(false)
  })

  it('hard-blocks a future assessment date before any write',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([])
    const {wrapper}=await mountAdminMode('assessment-editor','/admin/students/3/assessments/new')
    await wrapper.get('input[type="date"]').setValue('2099-01-01');await wrapper.get('[data-testid="assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.create).not.toHaveBeenCalled();expect(wrapper.text()).toContain('评估日期不能晚于今天')
  })

  it('marks trainer assessment references bound only after the business write succeeds',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'21',name:'训练师21'}})
    vi.mocked(assessmentsApi.create).mockResolvedValue({...assessment,recorder:{id:'21',name:'训练师21'},photos:['media:trainer-new']})
    const {wrapper}=await mountTrainerAssessment()
    await wrapper.get('[data-testid="trainer-uploader-add"]').trigger('click')
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.create).toHaveBeenCalledWith('3',expect.objectContaining({photos:['media:trainer-new']}))
    expect(markBound).toHaveBeenCalledWith(['media:trainer-new'])
  })

  it('retains an unbound trainer assessment reference and blocks duplicate submits on binding failure',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'21',name:'训练师21'}})
    let rejectWrite!:(reason:unknown)=>void
    vi.mocked(assessmentsApi.create).mockReturnValue(new Promise((_resolve,reject)=>{rejectWrite=reject}))
    const {wrapper}=await mountTrainerAssessment()
    await wrapper.get('[data-testid="trainer-uploader-add"]').trigger('click')
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit')
    await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit')
    expect(assessmentsApi.create).toHaveBeenCalledTimes(1)
    rejectWrite({response:{status:409,data:{error:{code:'assessment_date_conflict_internal'}}}});await flushPromises()
    expect(markBound).not.toHaveBeenCalled()
    expect(wrapper.html()).toContain('media:trainer-new')
  })

  it('keeps a failed unbound assessment image while the user remains on the page',async()=>{
    const reference='media:11111111111111111111111111111111'
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'21',name:'训练师21'}})
    vi.mocked(mediaApi.uploadImage).mockResolvedValue({reference,purpose:'body_assessment',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'})
    vi.mocked(assessmentsApi.create).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'assessment_date_conflict'}}}})
    const {wrapper}=await mountRealTrainerAssessment();await uploadAssessmentImage(wrapper);await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(mediaApi.discard).not.toHaveBeenCalled();expect(wrapper.find('input[type="file"]').exists()).toBe(true);expect(wrapper.find('.media-item').exists()).toBe(true)
  })

  it('discards a failed unbound assessment image after confirmed route leave',async()=>{
    const reference='media:22222222222222222222222222222222'
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'21',name:'训练师21'}})
    vi.mocked(mediaApi.uploadImage).mockResolvedValue({reference,purpose:'body_assessment',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'})
    vi.mocked(assessmentsApi.create).mockRejectedValue({isAxiosError:true,response:{status:409,data:{error:{code:'assessment_date_conflict'}}}})
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(true)
    const {wrapper,router}=await mountRealTrainerAssessment();await uploadAssessmentImage(wrapper);await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises();await router.push('/exit');await flushPromises()
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining('离开将放弃未绑定图片'));expect(router.currentRoute.value.path).toBe('/exit');expect(mediaApi.discard).toHaveBeenCalledWith(reference)
    confirm.mockRestore()
  })

  it('does not discard a newly bound assessment image when save navigation unmounts the page',async()=>{
    const reference='media:33333333333333333333333333333333'
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'21',name:'训练师21'}})
    vi.mocked(mediaApi.uploadImage).mockResolvedValue({reference,purpose:'body_assessment',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'})
    vi.mocked(assessmentsApi.create).mockResolvedValue({...assessment,recorder:{id:'21',name:'训练师21'},photos:[reference]})
    const {wrapper,router}=await mountRealTrainerAssessment();await uploadAssessmentImage(wrapper);await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(router.currentRoute.value.path).toBe('/trainer/students/3');expect(mediaApi.discard).not.toHaveBeenCalled()
  })

  it('removes an existing bound image only through the assessment patch and never generic discard',async()=>{
    const reference='media:44444444444444444444444444444444',bound={...assessment,recorder:{id:'21',name:'训练师21'},photos:[reference]}
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'21',name:'训练师21'}});vi.mocked(assessmentsApi.getDetail).mockResolvedValue(bound);vi.mocked(assessmentsApi.update).mockResolvedValue({...bound,photos:[]})
    vi.mocked(mediaApi.getAccess).mockResolvedValue({reference,purpose:'body_assessment',state:'available',object_id:7,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'})
    const {wrapper}=await mountRealTrainerAssessment('/trainer/students/3/assessments/7');await wrapper.get('.media-item button.danger').trigger('click');await wrapper.get('[data-testid="trainer-assessment-form"]').trigger('submit');await flushPromises()
    expect(assessmentsApi.update).toHaveBeenCalledWith('3','7',expect.objectContaining({photos:[]}));expect(mediaApi.discard).not.toHaveBeenCalled()
  })

  it('lets the current trainer edit only their own assessment record',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'21',name:'训练师21'}})
    vi.mocked(assessmentsApi.getDetail).mockResolvedValue({...assessment,recorder:{id:'21',name:'训练师21'}})
    const pinia=createPinia();setActivePinia(pinia);useAuthStore().user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role:'trainer',company_id:'1',primary_store_id:null,status:'active'}
    const router=createRouter({history:createMemoryHistory(),routes:[{path:'/trainer/students/:id',component:{template:'<div/>'}},{path:'/trainer/students/:id/assessments/:assessmentId',component:TrainerAssessmentForm}]});await router.push('/trainer/students/3/assessments/7');await router.isReady()
    const wrapper=mount(TrainerAssessmentForm,{global:{plugins:[pinia,router,Vant],stubs:{RouterLink:{template:'<a><slot/></a>'},PrivateImageUploader:{template:'<div data-testid="trainer-uploader"/>',methods:{markBound(){}}}}}});await flushPromises()
    expect(wrapper.find('[data-testid="trainer-uploader"]').exists()).toBe(true);expect(wrapper.text()).toContain('保存评估')
    vi.mocked(assessmentsApi.getDetail).mockResolvedValue({...assessment,recorder:{id:'22',name:'其他训练师'}})
    const readonly=mount(TrainerAssessmentForm,{global:{plugins:[pinia,router,Vant],stubs:{RouterLink:{template:'<a><slot/></a>'},PrivateImageUploader:{template:'<div data-testid="trainer-uploader"/>'}}}});await flushPromises()
    expect(readonly.text()).toContain('只可查看');expect(readonly.text()).not.toContain('保存评估')
  })

  it('hides assessment creation for a historical trainer and keeps the student assessment page read-only',async()=>{
    vi.mocked(studentsApi.getDetail).mockResolvedValue({...student,primary_trainer:{id:'22',name:'其他训练师'}});vi.mocked(assessmentsApi.getList).mockResolvedValue([assessment]);vi.mocked(membershipChangesApi.getList).mockResolvedValue([])
    const trainerPinia=createPinia();setActivePinia(trainerPinia);useAuthStore().user={id:'21',mobile:'13800000021',name:'训练师21',avatar:'',role:'trainer',company_id:'1',primary_store_id:null,status:'active'}
    const trainerRouter=createRouter({history:createMemoryHistory(),routes:[{path:'/trainer/students/:id',component:TrainerStudentDetail},{path:'/trainer/students',component:{template:'<div/>'}}]});await trainerRouter.push('/trainer/students/3');await trainerRouter.isReady()
    const trainerWrapper=mount(TrainerStudentDetail,{global:{plugins:[trainerPinia,trainerRouter,Vant],stubs:{RouterLink:{props:['to'],template:'<a><slot/></a>'},PrivateMediaImage:true,'van-tabs':{template:'<div><slot/></div>'},'van-tab':{template:'<div><slot/></div>'}}}});await flushPromises()
    expect(trainerWrapper.text()).toContain('当前状态仅可查看');expect(trainerWrapper.findAll('a').some(link=>link.text()==='新建身体评估')).toBe(false)

    const studentPinia=createPinia();setActivePinia(studentPinia);useAuthStore().user={id:'4',mobile:'13800000004',name:'林同学',avatar:'',role:'student',company_id:'1',primary_store_id:'11',status:'active'}
    vi.mocked(studentsApi.getList).mockResolvedValue([student])
    const studentWrapper=mount(StudentAssessmentHistory,{global:{plugins:[studentPinia,Vant],stubs:{RouterLink:true,PrivateMediaImage:true}}});await flushPromises()
    expect(studentWrapper.text()).toContain('身体评估');expect(studentWrapper.text()).not.toContain('保存评估');expect(studentWrapper.text()).not.toContain('删除评估')
  })

  it('uses safe fallbacks for unknown membership change and snapshot kinds',()=>{
    const item={id:'x',kind:'future_internal',before_snapshot:null,after_snapshot:{kind:'secret_kind',starts_on:'2026-01-01',expires_on:'2027-01-01',balance:1},reason:'调整',actor:{id:'1',name:'管理员'},operated_at:'2026-08-26'} as any
    const wrapper=mount(MembershipChangeTimeline,{props:{items:[item]}})
    expect(wrapper.text()).toContain('未知类型');expect(wrapper.text()).not.toContain('future_internal');expect(wrapper.text()).not.toContain('secret_kind')
  })
})
