import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory } from 'vue-router'

import { authApi, type AuthenticatedUser } from '@/api/modules/auth'
import { alertsApi } from '@/api/modules/alerts'
import { studentsApi, type StudentProfile } from '@/api/modules/members'
import { mediaApi } from '@/api/modules/media'
import { createAppRouter } from '@/router'
import { useAuthStore } from '@/stores/auth'
import { useAlertsStore } from '@/stores/alerts'
import ProfileView from '@/views/common/ProfileView.vue'
import SecurityView from '@/views/common/SecurityView.vue'

const account:AuthenticatedUser={id:'9',mobile:'13700000000',name:'周同学',avatar:'',role:'student',company_id:'2',primary_store_id:'11',status:'active'}
const student:StudentProfile={
  id:'31',company_id:'2',account:{id:'9',mobile:account.mobile,name:account.name,avatar:'',status:'active'},
  home_store:{id:'11',name:'中心店'},primary_trainer:null,gender:'female',birth_date:'2000-05-02',emergency_contact:'周女士 13800000000',
  health_notes:'避免空腹训练',injury_history:'旧膝伤',contraindications:'避免深蹲',training_goal:'改善柔韧',preferred_style:'流瑜伽',status:'active',
  membership:{kind:'count',starts_on:'2026-01-01',expires_on:'2026-12-31',balance:10,validity_status:'active'},latest_assessment:null,latest_class_date:null,
  created_at:'2026-01-01T00:00:00Z',updated_at:'2026-01-01T00:00:00Z',
}
const mountedWrappers:VueWrapper[]=[]
function track<T extends VueWrapper>(wrapper:T){mountedWrappers.push(wrapper);return wrapper}
const directMountConfig={warnHandler:(message:string)=>{if(!message.includes('No active route record'))console.warn(message)}}

async function mountProfile(rows:StudentProfile[]=[student]){
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia)
  auth.token='access';auth.user={...account,name:'缓存姓名'}
  const router=createAppRouter(pinia,createMemoryHistory());await router.push('/student/profile')
  vi.spyOn(authApi,'getProfile').mockResolvedValue(account)
  vi.spyOn(studentsApi,'getList').mockResolvedValue(rows)
  vi.spyOn(studentsApi,'getDetail').mockResolvedValue(rows[0]??student)
  const wrapper=track(mount(ProfileView,{global:{plugins:[pinia,router],config:directMountConfig}}));await flushPromises()
  return {wrapper,auth,router}
}

async function mountSecurity(){
  localStorage.setItem('access_token','access');localStorage.setItem('refresh_token','refresh')
  const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='access';auth.refreshToken='refresh';auth.user=account
  const router=createAppRouter(pinia,createMemoryHistory());await router.push('/student/security')
  return {wrapper:track(mount(SecurityView,{global:{plugins:[pinia,router],config:directMountConfig}})),auth,router}
}

async function mountRouted(path:'/student/profile'|'/student/security'){
  localStorage.setItem('access_token','access');const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='access';auth.user=account
  vi.spyOn(authApi,'getProfile').mockResolvedValue(account);vi.spyOn(studentsApi,'getList').mockResolvedValue([student])
  vi.spyOn(alertsApi,'list').mockResolvedValue({results:[],unread_count:0})
  const router=createAppRouter(pinia,createMemoryHistory());await router.push(path)
  const host=track(mount(defineComponent({template:'<router-view />'}),{global:{plugins:[pinia,router],stubs:{'van-tabbar':{template:'<div><slot /></div>'},'van-tabbar-item':{template:'<span><slot /></span>'},'van-field':{template:'<input />'},'van-button':{template:'<button><slot /></button>'}}}}));await flushPromises()
  return {host,router,auth}
}

describe('profile and security flow',()=>{
  afterEach(()=>{for(const wrapper of mountedWrappers.splice(0))if(wrapper.exists())wrapper.unmount();vi.restoreAllMocks();localStorage.clear();sessionStorage.clear()})

  it('always refreshes the account profile and loads exactly one owned student record',async()=>{
    const {wrapper}=await mountProfile()
    expect(authApi.getProfile).toHaveBeenCalledOnce()
    expect(studentsApi.getList).toHaveBeenCalledWith()
    expect((wrapper.get('[data-account-state="ready"] input').element as HTMLInputElement).value).toBe('周同学')
    expect(wrapper.get('[data-student-state="ready"]').text()).toContain('避免空腹训练')
    expect(wrapper.text()).toContain('旧膝伤');expect(wrapper.text()).toContain('避免深蹲')
  })

  it('keeps account and student loading states independent',async()=>{
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='access';auth.user={...account,name:'缓存姓名'};const router=createAppRouter(pinia,createMemoryHistory());await router.push('/student/profile')
    let releaseProfile!:(value:AuthenticatedUser)=>void;let releaseStudents!:(value:StudentProfile[])=>void
    vi.spyOn(authApi,'getProfile').mockReturnValue(new Promise(resolve=>{releaseProfile=resolve}));vi.spyOn(studentsApi,'getList').mockReturnValue(new Promise(resolve=>{releaseStudents=resolve}))
    const wrapper=track(mount(ProfileView,{global:{plugins:[pinia,router],config:directMountConfig}}));expect(wrapper.get('[data-account-state="loading"]')).toBeTruthy();releaseProfile(account);await flushPromises();expect(wrapper.get('[data-account-state="ready"]')).toBeTruthy();expect(wrapper.get('[data-student-state="loading"]')).toBeTruthy();releaseStudents([student]);await flushPromises();expect(wrapper.get('[data-student-state="ready"]')).toBeTruthy()
  })

  it.each([
    ['zero records',[]],
    ['multiple records',[student,{...student,id:'32'}]],
    ['one mismatched record',[{...student,account:{...student.account,id:'someone-else'}}]],
  ])('keeps the account section usable but blocks student editing for %s',async(_label,rows)=>{
    const {wrapper}=await mountProfile(rows as StudentProfile[])
    expect(wrapper.get('[data-account-state="ready"]')).toBeTruthy()
    expect(wrapper.get('[data-student-state="error"]').text()).toContain('学员档案关系异常')
    expect(wrapper.find('[data-testid="student-profile-form"]').exists()).toBe(false)
  })

  it('keeps account ready and reports a safe student-list network failure',async()=>{
    const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='access';auth.user=account;const router=createAppRouter(pinia,createMemoryHistory());await router.push('/student/profile');vi.spyOn(authApi,'getProfile').mockResolvedValue(account);vi.spyOn(studentsApi,'getList').mockRejectedValue({isAxiosError:true,request:{}})
    const wrapper=track(mount(ProfileView,{global:{plugins:[pinia,router],config:directMountConfig}}));await flushPromises();expect(wrapper.get('[data-account-state="ready"]')).toBeTruthy();expect(wrapper.get('[data-student-state="error"]').text()).toContain('无法连接服务器');expect(wrapper.text()).not.toContain('学员档案关系异常')
  })

  it('deduplicates account saving and synchronizes the response only after success',async()=>{
    const {wrapper,auth}=await mountProfile()
    let release!:(value:AuthenticatedUser)=>void
    const update=vi.spyOn(authApi,'updateProfile').mockReturnValue(new Promise(resolve=>{release=resolve}))
    await wrapper.get('[data-testid="account-name"]').setValue('新姓名')
    const form=wrapper.get('[data-testid="account-profile-form"]')
    await Promise.all([form.trigger('submit'),form.trigger('submit')])
    expect(update).toHaveBeenCalledOnce();expect(update).toHaveBeenCalledWith({name:'新姓名'});expect(auth.user?.name).toBe('周同学')
    release({...account,name:'新姓名'});await flushPromises()
    expect(auth.user?.name).toBe('新姓名');expect(wrapper.get('[data-account-state="ready"]').text()).toContain('账号资料已保存')
  })

  it('maps only account field errors and keeps technical details out of the section',async()=>{
    const {wrapper}=await mountProfile()
    vi.spyOn(authApi,'updateProfile').mockRejectedValue({isAxiosError:true,response:{status:400,data:{error:{code:'validation_error',message:'raw backend',details:{fields:{name:['姓名不可用'],role:['不得显示']}}}}}})
    await wrapper.get('[data-testid="account-name"]').setValue('重复姓名');await wrapper.get('[data-testid="account-profile-form"]').trigger('submit');await flushPromises()
    expect(wrapper.get('[data-account-state="ready"]').text()).toContain('姓名格式不正确或已不可用');expect(wrapper.text()).not.toContain('姓名不可用');expect(wrapper.text()).not.toContain('validation_error');expect(wrapper.text()).not.toContain('raw backend');expect(wrapper.text()).not.toContain('不得显示')
  })

  it.each([
    [{isAxiosError:true,response:{status:403,data:{error:{code:'forbidden',message:'raw forbidden'}}}},'当前账号无权'],
    [{isAxiosError:true,response:{status:404,data:{error:{code:'missing',message:'raw missing'}}}},'相关资料不存在'],
    [{isAxiosError:true,response:{status:409,data:{error:{code:'conflict',message:'raw conflict'}}}},'资料已发生变化'],
    [{isAxiosError:true,response:{status:503,data:{error:{code:'unavailable',message:'raw unavailable'}}}},'服务暂时不可用'],
    [{isAxiosError:true,request:{}},'无法连接服务器'],
  ])('renders a safe account error for permission, state, server, and network failures',async(error,expected)=>{
    const {wrapper}=await mountProfile();vi.spyOn(authApi,'updateProfile').mockRejectedValue(error);await wrapper.get('[data-testid="account-name"]').setValue('新姓名');await wrapper.get('[data-testid="account-profile-form"]').trigger('submit');await flushPromises()
    expect(wrapper.get('[data-account-state="ready"]').text()).toContain(expected);expect(wrapper.text()).not.toContain('raw ');expect(wrapper.text()).not.toContain('unavailable')
  })

  it('hard-validates birth date and submits exactly five student-owned fields once',async()=>{
    const {wrapper}=await mountProfile()
    const update=vi.spyOn(studentsApi,'update')
    await wrapper.get('[data-testid="student-birth-date"]').setValue('2999-01-01');await wrapper.get('[data-testid="student-profile-form"]').trigger('submit')
    expect(update).not.toHaveBeenCalled();expect(wrapper.text()).toContain('有效出生日期')
    await wrapper.get('[data-testid="student-gender"]').setValue('other');await wrapper.get('[data-testid="student-birth-date"]').setValue('2001-02-03');await wrapper.get('[data-testid="student-emergency"]').setValue('新联系人');await wrapper.get('[data-testid="student-goal"]').setValue('增强核心');await wrapper.get('[data-testid="student-style"]').setValue('阴瑜伽')
    let release!:(value:StudentProfile)=>void;update.mockReturnValue(new Promise(resolve=>{release=resolve}))
    const dirtyEvent=new Event('beforeunload',{cancelable:true});window.dispatchEvent(dirtyEvent);expect(dirtyEvent.defaultPrevented).toBe(true)
    const form=wrapper.get('[data-testid="student-profile-form"]');await Promise.all([form.trigger('submit'),form.trigger('submit')])
    expect(update).toHaveBeenCalledOnce();expect(update).toHaveBeenCalledWith('31',{gender:'other',birth_date:'2001-02-03',emergency_contact:'新联系人',training_goal:'增强核心',preferred_style:'阴瑜伽'})
    release({...student,gender:'other',birth_date:'2001-02-03',emergency_contact:'新联系人',training_goal:'增强核心',preferred_style:'阴瑜伽'});await flushPromises();expect(wrapper.get('[data-student-state="ready"]').text()).toContain('学员资料已保存');const cleanEvent=new Event('beforeunload',{cancelable:true});window.dispatchEvent(cleanEvent);expect(cleanEvent.defaultPrevented).toBe(false)
  })

  it('maps only student-owned HTTP 400 fields inside the student section',async()=>{
    const {wrapper}=await mountProfile();vi.spyOn(studentsApi,'update').mockRejectedValue({isAxiosError:true,response:{status:400,data:{error:{code:'validation_error',message:'raw fields',details:{fields:{birth_date:['日期无效'],training_goal:['目标过长'],health_notes:['不得显示']}}}}}})
    await wrapper.get('[data-testid="student-birth-date"]').setValue('2001-01-01');await wrapper.get('[data-testid="student-goal"]').setValue('新目标');await wrapper.get('[data-testid="student-profile-form"]').trigger('submit');await flushPromises();expect(wrapper.get('[data-student-state="ready"]').text()).toContain('出生日期无效');expect(wrapper.get('[data-student-state="ready"]').text()).toContain('训练目标格式不正确或过长');expect(wrapper.text()).not.toContain('不得显示');expect(wrapper.text()).not.toContain('validation_error');expect(wrapper.text()).not.toContain('raw fields')
  })

  it.each([
    [{isAxiosError:true,response:{status:409,data:{error:{code:'student_conflict',message:'raw student'}}}},'资料已发生变化'],
    [{isAxiosError:true,request:{}},'无法连接服务器'],
  ])('keeps student input and shows a safe state/network save failure',async(error,expected)=>{
    const {wrapper}=await mountProfile();vi.spyOn(studentsApi,'update').mockRejectedValue(error);await wrapper.get('[data-testid="student-goal"]').setValue('未保存目标');await wrapper.get('[data-testid="student-profile-form"]').trigger('submit');await flushPromises();expect(wrapper.get('[data-student-state="ready"]').text()).toContain(expected);expect((wrapper.get('[data-testid="student-goal"]').element as HTMLTextAreaElement).value).toBe('未保存目标');expect(wrapper.text()).not.toContain('student_conflict');expect(wrapper.text()).not.toContain('raw student')
  })

  it('keeps an unbound avatar after profile failure, then discards it only on explicit removal',async()=>{
    const reference='media:dddddddddddddddddddddddddddddddd';vi.spyOn(mediaApi,'uploadImage').mockResolvedValue({reference,purpose:'avatar',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'});const discard=vi.spyOn(mediaApi,'discard').mockResolvedValue();vi.spyOn(authApi,'updateProfile').mockRejectedValue({isAxiosError:true,request:{}})
    const {wrapper}=await mountProfile();const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'avatar.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises();await wrapper.get('[data-testid="account-profile-form"]').trigger('submit');await flushPromises()
    expect(wrapper.find('.media-item').exists()).toBe(true);expect(discard).not.toHaveBeenCalled();await wrapper.get('.media-item button.danger').trigger('click');await flushPromises();expect(discard).toHaveBeenCalledWith(reference)
  })

  it('marks an avatar bound after profile success so removal and unmount never use generic DELETE',async()=>{
    const reference='media:eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee';vi.spyOn(mediaApi,'uploadImage').mockResolvedValue({reference,purpose:'avatar',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'});const discard=vi.spyOn(mediaApi,'discard').mockResolvedValue();vi.spyOn(authApi,'updateProfile').mockResolvedValue({...account,avatar:reference})
    const {wrapper}=await mountProfile();const input=wrapper.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'avatar.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises();await wrapper.get('[data-testid="account-profile-form"]').trigger('submit');await flushPromises();await wrapper.get('.media-item button.danger').trigger('click');wrapper.unmount();await flushPromises();expect(discard).not.toHaveBeenCalled()
  })

  it('hard-validates current password and deduplicates a successful password change',async()=>{
    const {wrapper,auth,router}=await mountSecurity();const alerts=useAlertsStore();alerts.unreadCount=6;const change=vi.spyOn(authApi,'changePassword')
    await wrapper.get('[data-testid="new-password"]').setValue('new-password');await wrapper.get('[data-testid="confirm-password"]').setValue('new-password');await wrapper.get('form').trigger('submit')
    expect(change).not.toHaveBeenCalled();expect(wrapper.text()).toContain('请输入当前密码')
    await wrapper.get('[data-testid="current-password"]').setValue('old-password')
    let release!:()=>void;change.mockReturnValue(new Promise(resolve=>{release=resolve}));await Promise.all([wrapper.get('form').trigger('submit'),wrapper.get('form').trigger('submit')]);expect(change).toHaveBeenCalledOnce();expect(change).toHaveBeenCalledWith('old-password','new-password')
    release();await flushPromises();expect(auth.user).toBeNull();expect(alerts.unreadCount).toBe(0);await vi.waitFor(()=>expect(router.currentRoute.value.path).toBe('/login'));for(const input of wrapper.findAll('input'))expect((input.element as HTMLInputElement).value).toBe('')
  })

  it('keeps password input on safe failure and never renders backend code or message',async()=>{
    const {wrapper}=await mountSecurity();vi.spyOn(authApi,'changePassword').mockRejectedValue({isAxiosError:true,response:{status:400,data:{error:{code:'invalid_current_password',message:'raw password',details:{fields:{current_password:['当前密码不正确'],role:['不得显示']}}}}}})
    await wrapper.get('[data-testid="current-password"]').setValue('wrong-password');await wrapper.get('[data-testid="new-password"]').setValue('new-password');await wrapper.get('[data-testid="confirm-password"]').setValue('new-password');await wrapper.get('form').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('当前密码不正确');expect(wrapper.text()).not.toContain('invalid_current_password');expect(wrapper.text()).not.toContain('raw password');expect((wrapper.get('[data-testid="current-password"]').element as HTMLInputElement).value).toBe('wrong-password')
  })

  it.each([
    [{isAxiosError:true,response:{status:403,data:{error:{code:'password_forbidden',message:'raw forbidden'}}}},'当前账号无权'],
    [{isAxiosError:true,response:{status:503,data:{error:{code:'password_down',message:'raw server'}}}},'服务暂时不可用'],
    [{isAxiosError:true,request:{}},'无法连接服务器'],
  ])('shows a safe password permission/server/network failure',async(error,expected)=>{
    const {wrapper}=await mountSecurity();vi.spyOn(authApi,'changePassword').mockRejectedValue(error);await wrapper.get('[data-testid="current-password"]').setValue('old-password');await wrapper.get('[data-testid="new-password"]').setValue('new-password');await wrapper.get('[data-testid="confirm-password"]').setValue('new-password');await wrapper.get('form').trigger('submit');await flushPromises();expect(wrapper.text()).toContain(expected);expect(wrapper.text()).not.toContain('raw ');expect(wrapper.text()).not.toContain('password_')
  })

  it('actively logs out without deleting independent registration query credentials',async()=>{
    sessionStorage.setItem('registration_tracking:8','private-registration-token')
    const {wrapper,auth,router}=await mountSecurity();const alerts=useAlertsStore();alerts.unreadCount=4;await wrapper.get('[data-testid="logout"]').trigger('click');await flushPromises()
    expect(auth.user).toBeNull();expect(alerts.unreadCount).toBe(0);expect(localStorage.getItem('access_token')).toBeNull();expect(localStorage.getItem('refresh_token')).toBeNull();expect(sessionStorage.getItem('registration_tracking:8')).toBe('private-registration-token');await vi.waitFor(()=>expect(router.currentRoute.value.path).toBe('/login'))
  })

  it('blocks dirty profile navigation and beforeunload, then updates the baseline after save',async()=>{
    const {host,router}=await mountRouted('/student/profile');await host.get('[data-testid="account-name"]').setValue('未保存姓名')
    const event=new Event('beforeunload',{cancelable:true});window.dispatchEvent(event);expect(event.defaultPrevented).toBe(true)
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(false);await router.push('/student/security');expect(router.currentRoute.value.path).toBe('/student/profile');expect(confirm).toHaveBeenCalledOnce()
    vi.spyOn(authApi,'updateProfile').mockResolvedValue({...account,name:'未保存姓名'});await host.get('[data-testid="account-profile-form"]').trigger('submit');await flushPromises();confirm.mockClear();await router.push('/student/security');expect(router.currentRoute.value.path).toBe('/student/security');expect(confirm).not.toHaveBeenCalled()
  })

  it('cleans an unbound session avatar only after navigation is confirmed',async()=>{
    const reference='media:ffffffffffffffffffffffffffffffff';vi.spyOn(mediaApi,'uploadImage').mockResolvedValue({reference,purpose:'avatar',state:'available',object_id:null,content_type:'image/png',file_size:2,access_url:'/original',thumbnail_access_url:'/temporary',expires_at:'2099-01-01T00:00:00Z'});const discard=vi.spyOn(mediaApi,'discard').mockResolvedValue()
    const {host,router}=await mountRouted('/student/profile');const input=host.get('input[type="file"]');Object.defineProperty(input.element,'files',{value:[new File(['ok'],'avatar.png',{type:'image/png'})],configurable:true});await input.trigger('change');await flushPromises()
    const confirm=vi.spyOn(window,'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);await router.push('/student/security');expect(router.currentRoute.value.path).toBe('/student/profile');expect(discard).not.toHaveBeenCalled();await router.push('/student/security');await flushPromises();expect(discard).toHaveBeenCalledWith(reference)
  })

  it('blocks dirty security navigation but active logout bypasses the prompt',async()=>{
    const {host,router}=await mountRouted('/student/security');await host.get('[data-testid="current-password"]').setValue('unsaved')
    const event=new Event('beforeunload',{cancelable:true});window.dispatchEvent(event);expect(event.defaultPrevented).toBe(true)
    const confirm=vi.spyOn(window,'confirm').mockReturnValue(false);await router.push('/student/profile');expect(router.currentRoute.value.path).toBe('/student/security')
    confirm.mockClear();await host.get('[data-testid="logout"]').trigger('click');await vi.waitFor(()=>expect(router.currentRoute.value.path).toBe('/login'));expect(confirm).not.toHaveBeenCalled()
  })

  it('keeps G05 and G06 inside each of the five role workspaces and rejects cross-area entry',async()=>{
    const cases=[
      ['super_admin','admin','/admin/home'],['company_admin','admin','/admin/home'],['store_manager','admin','/admin/home'],['trainer','trainer','/trainer/home'],['student','student','/student/home'],
    ] as const
    for(const [role,area,home] of cases){
      const pinia=createPinia();setActivePinia(pinia);const auth=useAuthStore(pinia);auth.token='access';auth.user={...account,role,company_id:role==='super_admin'?null:'2'}
      const router=createAppRouter(pinia,createMemoryHistory());await router.push(`/${area}/profile`);expect(router.currentRoute.value.meta.pageId).toBe('G05');await router.push(`/${area}/security`);expect(router.currentRoute.value.meta.pageId).toBe('G06')
      const foreign=area==='admin'?'/trainer/profile':'/admin/profile';await router.push(foreign);expect(router.currentRoute.value.path).toBe(home)
    }
  })
})
