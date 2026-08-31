import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant from 'vant'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { companiesApi, emptyWeeklyBusinessHours, roomsApi, storesApi, type Company, type Store } from '@/api/modules/companies'
import { courseTemplatesApi } from '@/api/modules/courses'
import { dashboardApi } from '@/api/modules/dashboard'
import { studentFeedbacksApi } from '@/api/modules/feedback'
import { assessmentsApi, membershipChangesApi, studentsApi, type StudentProfile } from '@/api/modules/members'
import { stageReportsApi } from '@/api/modules/reports'
import { trainingPlansApi } from '@/api/modules/trainingPlans'
import { usersApi } from '@/api/modules/auth'
import AdminOrganizationWorkspace from '@/components/admin/AdminOrganizationWorkspace.vue'
import AdminCourseTemplatesWorkspace from '@/components/admin/AdminCourseTemplatesWorkspace.vue'
import AdminRegistrationWorkspace from '@/components/admin/AdminRegistrationWorkspace.vue'
import AdminStudentsWorkspace from '@/components/admin/AdminStudentsWorkspace.vue'
import AdminTargetWorkspace from '@/components/admin/AdminTargetWorkspace.vue'
import AdminWorkspacePage from '@/components/admin/AdminWorkspacePage.vue'
import { registrationApplicationsApi, type RegistrationApplication } from '@/components/admin/registrationApplicationsApi'
import { adminPages as routeDefinitions } from '@/router/pageRegistry'
import { adminPageCatalog, adminPageIds, adminPagePresentation } from '@/views/admin/adminPageCatalog'
import * as pageComponents from '@/views/admin/pages'
import ADM32 from '@/views/admin/pages/ADM32.vue'
import ADM40 from '@/views/admin/pages/ADM40.vue'
import { useAuthStore } from '@/stores/auth'

vi.mock('@/api/modules/companies', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/modules/companies')>()
  return { ...actual, companiesApi:{...actual.companiesApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()},storesApi:{...actual.storesApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()},roomsApi:{...actual.roomsApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()} }
})
vi.mock('@/api/modules/courses', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/courses')>();return{...actual,courseTemplatesApi:{...actual.courseTemplatesApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn(),delete:vi.fn()}} })
vi.mock('@/api/modules/members', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/members')>();return{...actual,studentsApi:{...actual.studentsApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn()},assessmentsApi:{...actual.assessmentsApi,getList:vi.fn(),getDetail:vi.fn(),create:vi.fn(),update:vi.fn()},membershipChangesApi:{...actual.membershipChangesApi,getList:vi.fn()}} })
vi.mock('@/api/modules/auth', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/auth')>();return{...actual,usersApi:{...actual.usersApi,getList:vi.fn(),create:vi.fn()}} })
vi.mock('@/api/modules/trainingPlans', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/trainingPlans')>();return{...actual,trainingPlansApi:{...actual.trainingPlansApi,list:vi.fn(),get:vi.fn()}} })
vi.mock('@/api/modules/dashboard', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/dashboard')>();return{...actual,dashboardApi:{get:vi.fn()}} })
vi.mock('@/api/modules/feedback', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/feedback')>();return{...actual,studentFeedbacksApi:{list:vi.fn(),get:vi.fn(),create:vi.fn(),update:vi.fn()}} })
vi.mock('@/api/modules/reports', async (importOriginal) => { const actual=await importOriginal<typeof import('@/api/modules/reports')>();return{...actual,stageReportsApi:{list:vi.fn(),get:vi.fn(),preview:vi.fn(),create:vi.fn(),update:vi.fn(),refresh:vi.fn(),publish:vi.fn()}} })
vi.mock('@/components/admin/registrationApplicationsApi', async (importOriginal) => { const actual=await importOriginal<typeof import('@/components/admin/registrationApplicationsApi')>();return{...actual,registrationApplicationsApi:{getList:vi.fn(),getDetail:vi.fn(),approve:vi.fn(),reject:vi.fn()}} })

const company:Company={id:'1',name:'晴空瑜伽',registration_slug:'qing-kong',contact_name:'负责人',contact_mobile:'13800000000',contract_starts_on:'2026-01-01',contract_ends_on:'2026-12-31',status:'disabled',first_activated_at:null,created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const store:Store={id:'2',company_id:'1',name:'中心店',address:'中心路 1 号',contact_mobile:'13800000001',business_hours:'',weekly_business_hours:emptyWeeklyBusinessHours(),status:'active',rooms:[],created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const student:StudentProfile={id:'3',company_id:'1',account:{id:'4',mobile:'13800000002',name:'林同学',avatar:'',status:'active'},home_store:{id:'2',name:'中心店'},primary_trainer:null,gender:'unspecified',birth_date:null,emergency_contact:'',health_notes:'',injury_history:'',contraindications:'',training_goal:'改善柔韧',preferred_style:'',status:'active',membership:{kind:'count',starts_on:'2026-01-01',expires_on:'2026-12-31',balance:10,validity_status:'active'},latest_assessment:null,latest_class_date:null,created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const registration:RegistrationApplication={id:'8',company:{id:'1',name:'晴空瑜伽'},home_store:{id:'2',name:'中心店'},name:'申请学员',mobile:'13800000003',status:'pending',reviewed_by:null,reviewed_at:null,rejection_reason:'',created_student_id:null,created_at:'2026-08-26T08:00:00Z',updated_at:'2026-08-26T08:00:00Z'}
const feedback={id:'9',company_id:'1',class_record_id:'10',class_record:{id:'10',class_date:'2026-08-20',theme:'髋部稳定',trainer_id:'7',trainer_name:'林教练'},student_id:'3',student:{id:'3',name:'林同学',mobile:'13800000002'},feeling:'moderate' as const,improvement_note:'更稳定',comment:'继续练习',photos:[],created_at:'2026-08-20T10:00:00Z',updated_at:'2026-08-20T10:00:00Z'}
const report={id:'8',company_id:'1',student_id:'3',student:{id:'3',name:'林同学',mobile:'13800000002'},generated_by_id:'7',generated_by:{id:'7',name:'林教练'},version:1,start_date:'2026-08-01',end_date:'2026-08-27',snapshot:{schema_version:1,generated_at:'2026-08-27T08:00:00Z',period:{start_date:'2026-08-01',end_date:'2026-08-27'},total_sessions:2,attendance:{present:2,late:0,absent:0,leave:0,total:2,attendance_rate:100},rating_trend:[],assessment_comparison:{before:null,after:null},feedback_distribution:{easy:0,moderate:1,hard:0,total:1},trainer_comment_summary:[],student_feedback_summary:[]},trainer_comment:'保持练习',next_stage_advice:'稳定呼吸',status:'published' as const,published_at:'2026-08-27T08:00:00Z',created_at:'2026-08-27T08:00:00Z',updated_at:'2026-08-27T08:00:00Z'}

let pinia:ReturnType<typeof createPinia>
async function context(path:string,role:'super_admin'|'company_admin'|'store_manager'='super_admin'){
  pinia=createPinia();setActivePinia(pinia);useAuthStore(pinia).user={id:'99',mobile:'13900000000',name:'管理员',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'2':null,status:'active'}
  const blank={template:'<div />'}
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/admin/organizations/edit',component:blank},
    {path:'/admin/organizations/:companyId',component:blank},
    {path:'/admin/stores/:id/edit',component:blank},
    {path:'/admin/students/:id/assessments/new',component:blank},
    {path:'/admin/students/:id/membership',component:blank},
    {path:'/admin/registration-applications/:id',component:blank},
    {path:'/admin/feedback/:id',component:blank},
    {path:'/admin/reports/:id',component:blank},
    {path:'/:pathMatch(.*)*',component:blank},
  ]});await router.push(path);await router.isReady();return{plugins:[pinia,router,Vant]}
}

describe('ADM01–ADM40 stable page inventory',()=>{
  beforeEach(()=>{
    vi.clearAllMocks();vi.mocked(companiesApi.getList).mockResolvedValue([company]);vi.mocked(storesApi.getList).mockResolvedValue([store]);vi.mocked(roomsApi.getList).mockResolvedValue([]);vi.mocked(usersApi.getList).mockResolvedValue([]);vi.mocked(courseTemplatesApi.getList).mockResolvedValue([]);vi.mocked(studentsApi.getList).mockResolvedValue([]);vi.mocked(studentsApi.getDetail).mockResolvedValue(student);vi.mocked(assessmentsApi.getList).mockResolvedValue([]);vi.mocked(membershipChangesApi.getList).mockResolvedValue([]);vi.mocked(registrationApplicationsApi.getList).mockResolvedValue([]);vi.mocked(registrationApplicationsApi.getDetail).mockResolvedValue(registration);vi.mocked(trainingPlansApi.list).mockResolvedValue([]);vi.mocked(studentFeedbacksApi.list).mockResolvedValue([]);vi.mocked(studentFeedbacksApi.get).mockResolvedValue(feedback);vi.mocked(stageReportsApi.list).mockResolvedValue([]);vi.mocked(stageReportsApi.get).mockResolvedValue(report);vi.mocked(dashboardApi.get).mockResolvedValue({kind:'management',role:'super_admin',scope:{type:'platform',company_id:null,store_id:null},period:{start_date:'2026-08-01',end_date:'2026-08-28'},summary:{student_total:2,active_student_count:2,new_student_count:1,course_count:3,booking_count:4,attendance:{present:2,late:0,absent:0,leave:0,total:2,attendance_rate:100}},new_students_by_month:[],stores:[],trainer_ranking:[],membership_consumption:{count_units:1,stored_value_cents:0}})
  })

  it('exports exactly 40 independent page components aligned to the single route registry',()=>{
    expect(adminPageIds).toHaveLength(40)
    expect(Object.keys(pageComponents)).toEqual(adminPageIds)
    expect(routeDefinitions.map(item=>item.id)).toEqual(adminPageIds)
    for(const id of adminPageIds){expect(adminPageCatalog[id].title).toBeTruthy();expect(adminPageCatalog[id].roles.length).toBeGreaterThan(0);expect(adminPageCatalog[id].sections.length).toBeGreaterThan(0);expect(adminPagePresentation[id].actions.length).toBeGreaterThan(0);expect(adminPagePresentation[id].rules.length).toBeGreaterThan(0)}
  })

  it('renders live read-only planning and keeps unopened report actions truthful',async()=>{
    const planGlobal=await context('/admin/training-plans')
    const plans=mount(ADM32,{global:planGlobal});await flushPromises()
    expect(trainingPlansApi.list).toHaveBeenCalledWith({})
    expect(plans.text()).toContain('当前范围暂无训练规划')
    expect(plans.text()).not.toContain('暂未开放')
    const reportGlobal=await context('/admin/reports/8')
    const reports=mount(ADM40,{global:reportGlobal});await flushPromises()
    expect(reports.get('[data-page-id="ADM40"]').text()).toContain('打印或保存 PDF')
    expect(reports.text()).not.toContain('演示数据')
  })

  it('renders every target or legacy admin page as a distinct responsibility-specific structure',async()=>{
    const cases = {
      ADM12:['.identity-shell','租户与门店范围'],
      ADM16:['.people-list','不从账号列表推断教练聚合信息'],
      ADM17:['.trainer-profile','跨门店授课'],
      ADM31:['.attendance-layout','任一失败整批回滚'],
    } as const
    for(const [id,[selector,copy]] of Object.entries(cases)){
      const route=routeDefinitions.find(item=>item.id===id)!
      const global=await context(route.path.replace(/:[^/]+\??/g,'sample'))
      const wrapper=mount(pageComponents[id as keyof typeof pageComponents],{global});await flushPromises()
      expect(wrapper.get(`[data-target-layout="${id}"]`).find(selector).exists(),id).toBe(true)
      expect(wrapper.text(),id).toContain(copy)
      expect(wrapper.find('.workspace-sections').exists(),id).toBe(false)
    }
  })

  it('renders ADM37-ADM40 from the read-only feedback and report contracts',async()=>{
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([feedback]);vi.mocked(stageReportsApi.list).mockResolvedValue([report])
    for(const [id,path,copy] of [
      ['ADM37','/admin/feedback','林同学'],['ADM38','/admin/feedback/9','改善感受'],
      ['ADM39','/admin/reports','版本 1'],['ADM40','/admin/reports/8','打印或保存 PDF'],
    ] as const){
      const global=await context(path);const wrapper=mount(pageComponents[id],{global});await flushPromises()
      expect(wrapper.text(),id).toContain(copy);expect(wrapper.text(),id).not.toContain('暂未开放')
    }
    expect(studentFeedbacksApi.list).toHaveBeenCalledWith({});expect(studentFeedbacksApi.get).toHaveBeenCalledWith('9')
    expect(stageReportsApi.list).toHaveBeenCalledWith({});expect(stageReportsApi.get).toHaveBeenCalledWith('8')
  })

  it('keeps implementation metadata out of production admin DOM and localizes maturity',async()=>{
    const cases={ADM01:['已开放','经营总览'],ADM02:['已开放','组织管理'],ADM13:['部分开放','账号管理'],ADM32:['已开放','教学监督']} as const
    const forbidden=['LIVE-V2','PARTIAL-LIVE-V2','TARGET-V2','LEGACY-V1','页面状态合同','页面信息结构','后端冻结规则','页面动作','使用真实接口结果与后端状态']
    for(const [id,[label,eyebrow]] of Object.entries(cases)){
      const global=await context(routeDefinitions.find(item=>item.id===id)!.path.replace(/:[^/]+\??/g,'sample'))
      const wrapper=mount(pageComponents[id as keyof typeof pageComponents],{global});await flushPromises()
      expect(wrapper.get('.maturity-badge').text(),id).toBe(label)
      expect(wrapper.get('.workspace-eyebrow').text(),id).toBe(eyebrow)
      if(id==='ADM01'){
        expect(wrapper.text()).toContain('课程量3')
        expect(wrapper.text()).not.toContain('完成课程')
      }
      expect(wrapper.get('[data-page-id]').attributes('data-page-id'),id).toBe(id)
      expect(wrapper.text(),id).not.toContain(`${id} ·`)
      for(const text of forbidden)expect(wrapper.text(),`${id}:${text}`).not.toContain(text)
      expect(wrapper.find('.state-contract').exists(),id).toBe(false)
      expect(wrapper.find('.rules-panel').exists(),id).toBe(false)
      expect(wrapper.find('.workspace-sections').exists(),id).toBe(false)
    }
  })

  it('keeps technical contract language out of every admin header and pending workspace',async()=>{
    const forbidden=['OpenAPI','API','HTTP','V2','端点','后端','服务端','weekly_business_hours','business_hours','home_store_id','primary_trainer_id','membership_status','registration_slug','renew','replace','balance_correction','PARTIAL','409','URL']
    const global=await context('/admin/home')
    for(const id of adminPageIds){
      const wrapper=mount(AdminWorkspacePage,{props:{pageId:id},global})
      for(const text of forbidden)expect(wrapper.text(),`${id}:${text}`).not.toContain(text)
    }
    for(const id of ['ADM01','ADM12','ADM16','ADM17','ADM31','ADM32','ADM37','ADM38','ADM39','ADM40'] as const){
      const wrapper=mount(AdminTargetWorkspace,{props:{pageId:id},global})
      for(const text of forbidden)expect(wrapper.text(),`${id}:${text}`).not.toContain(text)
    }
  })

  it('connects ADM14 filters and renders ADM15 review permissions from the live registration contract',async()=>{
    vi.mocked(registrationApplicationsApi.getList).mockResolvedValue([registration])
    const listGlobal=await context('/admin/registration-applications','company_admin')
    const list=mount(AdminRegistrationWorkspace,{props:{mode:'list'},global:listGlobal});await flushPromises()
    expect(registrationApplicationsApi.getList).toHaveBeenLastCalledWith({})
    const inputs=list.findAll('input'),selects=list.findAll('select');await inputs[0].setValue('申请');await selects[0].setValue('pending');await selects[1].setValue('2');await list.get('form').trigger('submit');await flushPromises()
    expect(registrationApplicationsApi.getList).toHaveBeenLastCalledWith({q:'申请',status:'pending',home_store_id:2})
    expect(list.text()).toContain('晴空瑜伽');expect(list.text()).toContain('待审核')

    const readOnlyGlobal=await context('/admin/registration-applications/8','super_admin')
    const readOnly=mount(AdminRegistrationWorkspace,{props:{mode:'review'},global:readOnlyGlobal});await flushPromises()
    expect(readOnly.text()).toContain('超级管理员只查看平台申请')
    expect(readOnly.text()).not.toContain('批准并创建初始权益')

    const reviewerGlobal=await context('/admin/registration-applications/8','company_admin')
    const reviewer=mount(AdminRegistrationWorkspace,{props:{mode:'review'},global:reviewerGlobal});await flushPromises()
    expect(reviewer.text()).toContain('批准并创建初始权益');expect(reviewer.text()).toContain('拒绝原因')
    expect(reviewer.get('.reject-form button').attributes('disabled')).toBeDefined()
    for(const [label,id] of [['卡类型','registration-membership-kind'],['权益开始日','registration-membership-starts-on'],['权益到期日','registration-membership-expires-on'],['初始余额','registration-membership-balance'],['主要训练师（可选）','registration-primary-trainer-id'],['拒绝原因','registration-rejection-reason']]){
      const associated=reviewer.get(`label[for="${id}"]`)
      expect(associated.text()).toBe(label)
      expect(reviewer.find(`#${id}`).exists()).toBe(true)
    }
  })

  it('covers registration loading, empty and declared authorization or state errors',async()=>{
    vi.mocked(registrationApplicationsApi.getList).mockReturnValueOnce(new Promise(()=>{}))
    const loadingGlobal=await context('/admin/registration-applications','company_admin')
    const loading=mount(AdminRegistrationWorkspace,{props:{mode:'list'},global:loadingGlobal})
    expect(loading.find('.loading-state').exists()).toBe(true)

    vi.mocked(registrationApplicationsApi.getList).mockResolvedValueOnce([])
    const emptyGlobal=await context('/admin/registration-applications','company_admin')
    const empty=mount(AdminRegistrationWorkspace,{props:{mode:'list'},global:emptyGlobal});await flushPromises()
    expect(empty.text()).toContain('暂无注册申请')

    for(const status of [401,403,404,409]){
      vi.mocked(registrationApplicationsApi.getList).mockRejectedValueOnce({isAxiosError:true,response:{status,data:{error:{message:`合同错误 ${status}`}}}})
      const errorGlobal=await context('/admin/registration-applications','company_admin')
      const wrapper=mount(AdminRegistrationWorkspace,{props:{mode:'list'},global:errorGlobal});await flushPromises()
      expect(wrapper.get(`[data-status="${status}"]`).text()).not.toContain(`合同错误 ${status}`)
    }
  })

  it('refreshes ADM15 after a 409 and renders the authoritative terminal state read-only',async()=>{
    const approved={...registration,status:'approved' as const,reviewed_by:{id:'9',name:'公司管理员'},reviewed_at:'2026-08-26T09:00:00Z',created_student_id:'18'}
    vi.mocked(registrationApplicationsApi.getDetail).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{message:'申请已由其他审核人处理'}}}}).mockResolvedValueOnce(approved)
    const global=await context('/admin/registration-applications/8','company_admin')
    const wrapper=mount(AdminRegistrationWorkspace,{props:{mode:'review'},global});await flushPromises()
    expect(wrapper.get('[data-status="409"]').text()).toContain('当前申请状态或关联资料已变化')
    expect(wrapper.text()).not.toContain('申请已由其他审核人处理')
    await wrapper.get('[data-status="409"] button').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('已通过');expect(wrapper.text()).toContain('审核已经结束')
    expect(wrapper.text()).not.toContain('批准并创建初始权益')
  })

  it('creates a company without status, active or registration_slug',async()=>{
    vi.mocked(companiesApi.create).mockResolvedValue(company)
    const global=await context('/admin/organizations/edit')
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'company-editor'},global});await flushPromises()
    const inputs=wrapper.findAll('input');await inputs[0].setValue('晴空瑜伽');await inputs[1].setValue('负责人');await inputs[2].setValue('13800000000');await inputs[3].setValue('2026-01-01');await inputs[4].setValue('2026-12-31');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(companiesApi.create).toHaveBeenCalledOnce()
    const payload=vi.mocked(companiesApi.create).mock.calls[0][0] as Record<string,unknown>
    expect(payload).not.toHaveProperty('status');expect(payload).not.toHaveProperty('active');expect(payload).not.toHaveProperty('registration_slug')
  })

  it('previews and copies the official ADM03 registration link with explicit failure feedback',async()=>{
    vi.mocked(companiesApi.getDetail).mockResolvedValue(company)
    const writeText=vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText}})
    const global=await context('/admin/organizations/1')
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'company-detail'},global});await flushPromises()
    const link=wrapper.get('.registration-link a')
    expect(link.attributes('href')).toBe('/register/qing-kong?preview=1')
    expect(link.text()).toContain('/register/qing-kong')
    await wrapper.get('.registration-link button').trigger('click');await flushPromises()
    expect(writeText).toHaveBeenCalledWith(expect.stringMatching(/\/register\/qing-kong$/))
    expect(wrapper.get('.copy-notice').text()).toContain('已复制')

    writeText.mockRejectedValueOnce(new Error('denied'))
    await wrapper.get('.registration-link button').trigger('click');await flushPromises()
    expect(wrapper.get('.copy-notice').text()).toContain('复制失败')
    expect(wrapper.get('.copy-notice').text()).toContain('从浏览器地址栏复制')
  })

  it('creates and updates stores using weekly_business_hours only',async()=>{
    vi.mocked(storesApi.create).mockResolvedValue(store)
    const global=await context('/admin/stores/edit')
    const wrapper=mount(AdminOrganizationWorkspace,{props:{mode:'store-editor'},global});await flushPromises()
    const select=wrapper.find('select');await select.setValue('1');const inputs=wrapper.findAll('input');await inputs[0].setValue('中心店');await inputs[1].setValue('中心路 1 号');await wrapper.get('form').trigger('submit');await flushPromises()
    const createPayload=vi.mocked(storesApi.create).mock.calls[0][0] as unknown as Record<string,unknown>
    expect(createPayload).toHaveProperty('weekly_business_hours');expect(createPayload).not.toHaveProperty('business_hours')

    vi.mocked(storesApi.getDetail).mockResolvedValue(store);vi.mocked(storesApi.update).mockResolvedValue(store)
    const editGlobal=await context('/admin/stores/2/edit')
    const editor=mount(AdminOrganizationWorkspace,{props:{mode:'store-editor'},global:editGlobal});await flushPromises();await editor.get('form').trigger('submit');await flushPromises()
    const updatePayload=vi.mocked(storesApi.update).mock.calls[0][1] as unknown as Record<string,unknown>
    expect(updatePayload).toHaveProperty('weekly_business_hours');expect(updatePayload).not.toHaveProperty('business_hours')
  })

  it('enforces positive course costs and provides private media upload without a URL field',async()=>{
    const global=await context('/admin/course-templates/edit')
    const wrapper=mount(AdminCourseTemplatesWorkspace,{props:{mode:'editor'},global});await flushPromises()
    const numberInputs=wrapper.findAll('input[type="number"]')
    const costInputs=numberInputs.filter(input=>input.element.parentElement?.textContent?.includes('扣'))
    expect(costInputs).toHaveLength(2);expect(costInputs.every(input=>input.attributes('min')==='1')).toBe(true)
    expect(wrapper.find('input[type="url"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('不支持手工填写网络地址')
    expect(wrapper.text()).not.toContain('URL')
  })

  it('keeps assessments non-deletable and membership updates reasoned and audited',async()=>{
    const assessmentGlobal=await context('/admin/students/3/assessments/new','company_admin')
    const assessment=mount(AdminStudentsWorkspace,{props:{mode:'assessment-editor'},global:assessmentGlobal});await flushPromises()
    expect(assessment.text()).toContain('体测记录不可删除')
    expect(assessment.text()).toContain('最多 9 张')
    expect(assessment.text()).not.toContain('删除体测')

    const membershipGlobal=await context('/admin/students/3/membership','company_admin')
    const membership=mount(AdminStudentsWorkspace,{props:{mode:'membership'},global:membershipGlobal});await flushPromises()
    expect(membership.text()).toContain('续期');expect(membership.text()).toContain('换卡');expect(membership.text()).toContain('余额更正');expect(membership.text()).toContain('变更原因');expect(membership.text()).toContain('只读权益审计')
    expect(membership.get('.membership-editor button').attributes('disabled')).toBeDefined()
  })
})
