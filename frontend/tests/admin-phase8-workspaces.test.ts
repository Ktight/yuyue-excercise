import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import Vant from 'vant'
import { showConfirmDialog } from 'vant'
import { createMemoryHistory, createRouter } from 'vue-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { companiesApi, type Company } from '@/api/modules/companies'
import { usersApi } from '@/api/modules/auth'
import { courseTemplatesApi, schedulesApi, type CourseTemplate } from '@/api/modules/courses'
import { studentFeedbacksApi } from '@/api/modules/feedback'
import { studentsApi } from '@/api/modules/members'
import { classMediaApi, classRecordsApi, classTemplatesApi, type ClassMedia, type ClassRecord, type ClassTemplate } from '@/api/modules/training'
import AdminClassRecordsWorkspace from '@/components/admin/AdminClassRecordsWorkspace.vue'
import AdminClassTemplatesWorkspace from '@/components/admin/AdminClassTemplatesWorkspace.vue'
import { useAuthStore } from '@/stores/auth'

vi.mock('vant',async importOriginal=>{const actual=await importOriginal<typeof import('vant')>();return{...actual,showConfirmDialog:vi.fn().mockResolvedValue(undefined),showToast:vi.fn()}})

vi.mock('@/api/modules/training',async(importOriginal)=>{
  const actual=await importOriginal<typeof import('@/api/modules/training')>()
  return{...actual,classRecordsApi:{...actual.classRecordsApi,list:vi.fn(),get:vi.fn()},classMediaApi:{...actual.classMediaApi,list:vi.fn()},classTemplatesApi:{...actual.classTemplatesApi,list:vi.fn(),get:vi.fn(),create:vi.fn(),update:vi.fn(),remove:vi.fn()}}
})
vi.mock('@/api/modules/companies',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/companies')>();return{...actual,companiesApi:{...actual.companiesApi,getList:vi.fn()}}})
vi.mock('@/api/modules/courses',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/courses')>();return{...actual,courseTemplatesApi:{...actual.courseTemplatesApi,getList:vi.fn()}}})
vi.mock('@/api/modules/auth',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/auth')>();return{...actual,usersApi:{...actual.usersApi,getList:vi.fn()}}})
vi.mock('@/api/modules/members',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/members')>();return{...actual,studentsApi:{...actual.studentsApi,getList:vi.fn()}}})
vi.mock('@/api/modules/feedback',async(importOriginal)=>{const actual=await importOriginal<typeof import('@/api/modules/feedback')>();return{...actual,studentFeedbacksApi:{...actual.studentFeedbacksApi,list:vi.fn()}}})

const poseSequence={warmup:[{name:'猫牛式',duration:5,notes:'缓慢',variations:'',assists:''}],main:[],cooldown:[]}
const record:ClassRecord={id:'11',company_id:'1',attendance_id:'21',attendance_status:'present',schedule_id:'31',student_id:'3',student_name:'林同学',trainer_id:'4',trainer_name:'周教练',store_id:'2',store_name:'中心店',plan_id:null,plan:null,source_template_id:null,class_date:'2026-08-26',theme:'肩颈舒缓',session_number:2,pose_sequence:poseSequence,trainer_notes:'呼吸稳定',homework:'每日拉伸',completion_rating:4,improvement_tags:['肩颈'],next_focus:'核心稳定',status:'completed',media:[],created_at:'2026-08-26T08:00:00Z',updated_at:'2026-08-26T09:00:00Z'}
const media:ClassMedia={id:'51',media_type:'image',original_filename:'pose.jpg',file_size:1200,caption:'动作记录',annotations:null,sort_order:0,storage_state:'available',access_url:'https://temporary.invalid/original',thumbnail_access_url:'https://temporary.invalid/thumb',expires_at:'2026-08-26T09:05:00Z'}
const sharedTemplate:ClassTemplate={id:'61',company_id:'1',creator_id:'9',creator_name:'公司管理员',name:'肩颈舒缓模板',scope:'company_shared',course_template_id:'71',course_template_name:'基础瑜伽',pose_sequence:poseSequence,notes_template:'关注呼吸',status:'disabled',created_at:'2026-08-26T08:00:00Z',updated_at:'2026-08-26T09:00:00Z'}
const company:Company={id:'1',name:'晴空瑜伽',registration_slug:'qing-kong',contact_name:'负责人',contact_mobile:'13800000000',contract_starts_on:'2026-01-01',contract_ends_on:'2026-12-31',status:'active',first_activated_at:'2026-01-01T00:00:00Z',created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}
const course:CourseTemplate={id:'71',company_id:'1',name:'基础瑜伽',category:'group',difficulty:'beginner',default_duration_minutes:60,default_capacity:12,count_cost:1,stored_value_cost:100,status:'active',cover:'',description:'',created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z'}

async function globalAt(path:string,role:'super_admin'|'company_admin'|'store_manager'){
  const pinia=createPinia();setActivePinia(pinia)
  useAuthStore(pinia).user={id:'99',mobile:'13900000000',name:'管理员',avatar:'',role,company_id:role==='super_admin'?null:'1',primary_store_id:role==='store_manager'?'2':null,status:'active'}
  const blank={template:'<div />'}
  const router=createRouter({history:createMemoryHistory(),routes:[
    {path:'/admin/class-records',component:blank},{path:'/admin/class-records/:id',component:blank},
    {path:'/admin/class-templates',component:blank},{path:'/admin/class-templates/new',component:blank},{path:'/admin/class-templates/:id/edit',component:blank},
    {path:'/:pathMatch(.*)*',component:blank},
  ]})
  await router.push(path);await router.isReady();return{plugins:[pinia,router,Vant]}
}

describe('ADM33–ADM36 Phase 8 admin workspaces',()=>{
  beforeEach(()=>{
    vi.clearAllMocks()
    vi.mocked(classRecordsApi.list).mockResolvedValue([record]);vi.mocked(classRecordsApi.get).mockResolvedValue(record);vi.mocked(classMediaApi.list).mockResolvedValue([media])
    vi.mocked(classTemplatesApi.list).mockResolvedValue([sharedTemplate]);vi.mocked(classTemplatesApi.get).mockResolvedValue(sharedTemplate);vi.mocked(classTemplatesApi.create).mockResolvedValue(sharedTemplate);vi.mocked(classTemplatesApi.update).mockResolvedValue(sharedTemplate);vi.mocked(classTemplatesApi.remove).mockResolvedValue(undefined)
    vi.mocked(companiesApi.getList).mockResolvedValue([company]);vi.mocked(courseTemplatesApi.getList).mockResolvedValue([course])
    vi.mocked(studentsApi.getList).mockResolvedValue([{id:'3',account:{name:'林同学',mobile:'13800000003'}}] as never)
    vi.mocked(usersApi.getList).mockResolvedValue([{id:'4',name:'周教练',mobile:'13800000004',status:'active'}] as never)
    vi.spyOn(schedulesApi,'getList').mockResolvedValue([{id:'31',course_name:'基础瑜伽',store_name:'中心店',starts_at:'2026-08-26T08:00:00+08:00'}] as never)
    vi.mocked(studentFeedbacksApi.list).mockResolvedValue([])
    vi.mocked(showConfirmDialog).mockResolvedValue(undefined)
  })

  it('uses only declared ADM33 filters and keeps record rows read-only',async()=>{
    const global=await globalAt('/admin/class-records','super_admin')
    const wrapper=mount(AdminClassRecordsWorkspace,{props:{mode:'list'},global});await flushPromises()
    expect(classRecordsApi.list).toHaveBeenLastCalledWith({ordering:'-class_date'})
    await wrapper.get('[data-filter="student"]').setValue('3');await wrapper.get('[data-filter="schedule"]').setValue('31');await wrapper.get('[data-filter="trainer"]').setValue('4');
    const selects=wrapper.findAll('select');await selects[3].setValue('completed');const inputs=wrapper.findAll('input');await inputs[0].setValue('2026-08-01');await inputs[1].setValue('2026-08-31');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(classRecordsApi.list).toHaveBeenLastCalledWith({student_id:3,schedule_id:31,trainer_id:4,status:'completed',date_from:'2026-08-01',date_to:'2026-08-31',ordering:'-class_date'})
    expect(wrapper.text()).toContain('管理人员仅可监督查看')
    expect(wrapper.text()).not.toContain('编辑档案');expect(wrapper.text()).not.toContain('删除档案');expect(wrapper.text()).not.toContain('上传媒体')
  })

  it('renders ADM34 record facts and expiring media links without write actions',async()=>{
    const global=await globalAt('/admin/class-records/11','company_admin')
    const wrapper=mount(AdminClassRecordsWorkspace,{props:{mode:'detail'},global});await flushPromises()
    expect(classRecordsApi.get).toHaveBeenCalledWith('11');expect(classMediaApi.list).toHaveBeenCalledWith('11')
    expect(wrapper.text()).toContain('肩颈舒缓');expect(wrapper.text()).toContain('呼吸稳定');expect(wrapper.text()).toContain('动作记录')
    expect(wrapper.get('img').attributes('src')).toBe(media.thumbnail_access_url)
    expect(wrapper.text()).toContain('不提供编辑、删除、上传或移除媒体操作')
    for(const action of ['编辑档案','删除档案','上传媒体','移除媒体'])expect(wrapper.findAll('button').some(button=>button.text()===action)).toBe(false)
  })

  it('keeps ADM35 company-shared and completely read-only for store managers',async()=>{
    const global=await globalAt('/admin/class-templates','store_manager')
    const wrapper=mount(AdminClassTemplatesWorkspace,{props:{mode:'list'},global});await flushPromises()
    expect(classTemplatesApi.list).toHaveBeenCalledWith({scope:'company_shared'})
    expect(wrapper.text()).toContain('门店经理可以查看公司共享模板')
    expect(wrapper.find('.primary-link').exists()).toBe(false);expect(wrapper.text()).not.toContain('编辑模板');expect(wrapper.text()).not.toContain('删除模板')
    await (wrapper.vm as unknown as {setStatus:(item:ClassTemplate,status:'active'|'disabled')=>Promise<void>;remove:(item:ClassTemplate)=>Promise<void>}).setStatus(sharedTemplate,'active')
    await (wrapper.vm as unknown as {remove:(item:ClassTemplate)=>Promise<void>}).remove(sharedTemplate)
    expect(classTemplatesApi.update).not.toHaveBeenCalled();expect(classTemplatesApi.remove).not.toHaveBeenCalled()
  })

  it('hides anomalous personal templates from ADM35 and reports a safe scope error',async()=>{
    vi.mocked(classTemplatesApi.list).mockResolvedValueOnce([{...sharedTemplate,scope:'personal'}])
    const global=await globalAt('/admin/class-templates','company_admin')
    const wrapper=mount(AdminClassTemplatesWorkspace,{props:{mode:'list'},global});await flushPromises()
    expect(wrapper.text()).not.toContain('肩颈舒缓模板')
    expect(wrapper.text()).toContain('不属于公司共享范围')
  })

  it('shows ADM35 maintenance routes only to company-level managers',async()=>{
    const global=await globalAt('/admin/class-templates','company_admin')
    const wrapper=mount(AdminClassTemplatesWorkspace,{props:{mode:'list'},global});await flushPromises()
    expect(wrapper.get('.primary-link').attributes('href')).toBe('/admin/class-templates/new')
    expect(wrapper.get('.template-body footer a').attributes('href')).toBe('/admin/class-templates/61/edit')
    expect(wrapper.text()).toContain('删除模板')
  })

  it('creates ADM36 as a company-shared template without client-selected company for company admins',async()=>{
    const global=await globalAt('/admin/class-templates/new','company_admin')
    const wrapper=mount(AdminClassTemplatesWorkspace,{props:{mode:'editor'},global});await flushPromises()
    await wrapper.get('#shared-template-name').setValue('肩颈舒缓模板');await wrapper.get('form select').setValue('71');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(classTemplatesApi.create).toHaveBeenCalledOnce()
    const payload=vi.mocked(classTemplatesApi.create).mock.calls[0][0]
    expect(payload.scope).toBe('company_shared');expect(payload).not.toHaveProperty('company_id');expect(payload.pose_sequence).toEqual({warmup:[],main:[],cooldown:[]})
  })

  it('requires an explicit company for super-admin creation and blocks the editor for store managers',async()=>{
    const superGlobal=await globalAt('/admin/class-templates/new','super_admin')
    const editor=mount(AdminClassTemplatesWorkspace,{props:{mode:'editor'},global:superGlobal});await flushPromises()
    const select=editor.findAll('select')[0];await select.setValue('1');await editor.findAll('select')[1].setValue('71');await editor.get('#shared-template-name').setValue('平台共享模板');await editor.get('form').trigger('submit');await flushPromises()
    expect(classTemplatesApi.create).toHaveBeenLastCalledWith(expect.objectContaining({company_id:1,scope:'company_shared'}))

    vi.clearAllMocks()
    const storeGlobal=await globalAt('/admin/class-templates/61/edit','store_manager')
    const blocked=mount(AdminClassTemplatesWorkspace,{props:{mode:'editor'},global:storeGlobal});await flushPromises()
    expect(blocked.text()).toContain('此页面不可编辑');expect(blocked.find('form').exists()).toBe(false);expect(classTemplatesApi.get).not.toHaveBeenCalled()
  })

  it('rejects a super-admin company value that is not in the loaded reference set',async()=>{
    const global=await globalAt('/admin/class-templates/new','super_admin')
    const editor=mount(AdminClassTemplatesWorkspace,{props:{mode:'editor'},global});await flushPromises()
    await editor.findAll('select')[0].setValue('999');await editor.get('#shared-template-name').setValue('越界模板')
    await (editor.vm as unknown as {save:()=>Promise<void>}).save();await flushPromises()
    expect(classTemplatesApi.create).not.toHaveBeenCalled();expect(editor.text()).toContain('请选择当前可管理的有效公司')
  })

  it('locks every shared-template write while delete confirmation is open',async()=>{
    let confirmDelete!:()=>void;vi.mocked(showConfirmDialog).mockReturnValueOnce(new Promise<undefined>(resolve=>{confirmDelete=()=>resolve(undefined)}))
    const global=await globalAt('/admin/class-templates','company_admin'),wrapper=mount(AdminClassTemplatesWorkspace,{props:{mode:'list'},global});await flushPromises()
    const vm=wrapper.vm as unknown as {remove:(item:ClassTemplate)=>Promise<void>;setStatus:(item:ClassTemplate,status:'active'|'disabled')=>Promise<void>}
    const removing=vm.remove(sharedTemplate);await flushPromises();await vm.setStatus(sharedTemplate,'active')
    expect(classTemplatesApi.update).not.toHaveBeenCalled();expect(classTemplatesApi.remove).not.toHaveBeenCalled()
    confirmDelete();await removing;expect(classTemplatesApi.remove).toHaveBeenCalledOnce()
  })

  it('renders stable permission and conflict errors without leaking backend details',async()=>{
    vi.mocked(classRecordsApi.list).mockRejectedValueOnce({isAxiosError:true,response:{status:403,data:{error:{message:'当前门店无权查看这些档案'}}}})
    const recordGlobal=await globalAt('/admin/class-records','store_manager')
    const records=mount(AdminClassRecordsWorkspace,{props:{mode:'list'},global:recordGlobal});await flushPromises()
    expect(records.text()).toContain('当前账号无权查看课时档案列表')
    expect(records.text()).not.toContain('当前门店无权查看这些档案')

    vi.mocked(classTemplatesApi.create).mockRejectedValueOnce({isAxiosError:true,response:{status:409,data:{error:{message:'模板名称已存在'}}}})
    const templateGlobal=await globalAt('/admin/class-templates/new','company_admin')
    const editor=mount(AdminClassTemplatesWorkspace,{props:{mode:'editor'},global:templateGlobal});await flushPromises();await editor.get('#shared-template-name').setValue('重复模板');await editor.get('form').trigger('submit');await flushPromises()
    expect(editor.text()).toContain('共享模板状态已变化')
    expect(editor.text()).not.toContain('模板名称已存在')
  })
})
