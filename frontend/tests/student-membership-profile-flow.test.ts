import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'

import { authApi, type AuthenticatedUser, type UserRole } from '@/api/modules/auth'
import { membershipChangesApi, studentsApi, type MembershipChange, type StudentProfile } from '@/api/modules/members'
import { createAppRouter } from '@/router'
import { useAuthStore } from '@/stores/auth'
import ProfileView from '@/views/common/ProfileView.vue'
import Membership from '@/views/student/Membership.vue'

const actor: AuthenticatedUser = { id:'9', mobile:'13700000000', name:'周同学', avatar:'', role:'student', company_id:'2', primary_store_id:'11', status:'active' }
const student: StudentProfile = {
  id:'31', company_id:'2', account:{ id:'9', mobile:actor.mobile, name:actor.name, avatar:'', status:'active' },
  home_store:{ id:'11', name:'中心店' }, primary_trainer:null, gender:'female', birth_date:'2000-05-02',
  emergency_contact:'周女士', health_notes:'避免空腹训练', injury_history:'旧膝伤', contraindications:'避免深蹲',
  training_goal:'改善柔韧', preferred_style:'流瑜伽', status:'active',
  membership:{ kind:'count', starts_on:'2026-01-01', expires_on:'2026-12-31', balance:10, validity_status:'active' },
  latest_assessment:null, latest_class_date:null, created_at:'2026-01-01T00:00:00Z', updated_at:'2026-01-01T00:00:00Z',
}
const change = (overrides: Partial<MembershipChange> = {}): MembershipChange => ({
  id:'41', kind:'create', before_snapshot:null,
  after_snapshot:{ kind:'count', starts_on:'2026-01-01', expires_on:'2026-12-31', balance:10 },
  reason:'开户注册', actor:{ id:'3', name:'公司管理员' }, operated_at:'2026-01-01T08:00:00+08:00', ...overrides,
})

const wrappers: VueWrapper[] = []
function track<T extends VueWrapper>(wrapper:T){ wrappers.push(wrapper); return wrapper }
function setup(user:AuthenticatedUser=actor){
  const pinia=createPinia(); setActivePinia(pinia); const auth=useAuthStore(pinia); auth.token='access'; auth.user=user
  return { pinia, auth }
}
async function mountMembership(user=actor){
  const {pinia}=setup(user)
  return track(mount(Membership,{global:{plugins:[pinia]}}))
}
async function mountProfile(user=actor, row=student){
  const {pinia,auth}=setup(user); const router=createAppRouter(pinia,createMemoryHistory()); await router.push(user.role==='trainer'?'/trainer/profile':user.role==='student'?'/student/profile':'/admin/profile')
  vi.mocked(authApi.getProfile).mockResolvedValue(user); vi.mocked(studentsApi.getList).mockResolvedValue([row])
  const wrapper=track(mount(ProfileView,{global:{plugins:[pinia,router],config:{warnHandler:()=>undefined}}})); await flushPromises()
  return {wrapper,auth,router}
}

describe('F-STUDENT-06 membership and profile flow',()=>{
  beforeEach(()=>{
    vi.restoreAllMocks(); localStorage.clear(); sessionStorage.clear()
    vi.spyOn(studentsApi,'getList').mockResolvedValue([student])
    vi.spyOn(studentsApi,'getDetail').mockResolvedValue(student)
    vi.spyOn(membershipChangesApi,'getList').mockResolvedValue([change()])
    vi.spyOn(authApi,'getProfile').mockResolvedValue(actor)
  })
  afterEach(()=>{ for(const wrapper of wrappers.splice(0)) if(wrapper.exists()) wrapper.unmount(); vi.useRealTimers() })

  it.each<UserRole>(['super_admin','company_admin','store_manager','trainer'])('S13 hard-blocks %s before any student request',async(role)=>{
    const user={...actor,role,company_id:role==='super_admin'?null:'2'}
    const wrapper=await mountMembership(user); await flushPromises()
    expect(studentsApi.getList).not.toHaveBeenCalled(); expect(membershipChangesApi.getList).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('仅学员本人可查看')
  })

  it('S13 rejects disabled or mismatched profiles and never requests their audit',async()=>{
    let wrapper=await mountMembership({...actor,status:'disabled'}); await flushPromises()
    expect(studentsApi.getList).not.toHaveBeenCalled(); expect(membershipChangesApi.getList).not.toHaveBeenCalled(); wrapper.unmount()
    vi.mocked(studentsApi.getList).mockResolvedValueOnce([{...student,account:{...student.account,id:'88'}}])
    wrapper=await mountMembership(); await flushPromises()
    expect(membershipChangesApi.getList).not.toHaveBeenCalled(); expect(wrapper.text()).toContain('无法确认本人学员档案')
  })

  it('S13 validates entitlement and audit, isolates bad/duplicate rows, sorts newest first, and converges the latest snapshot',async()=>{
    vi.mocked(membershipChangesApi.getList).mockResolvedValue([
      change({id:'41'}),
      change({id:'42',kind:'balance_correction',before_snapshot:change().after_snapshot,reason:'课次调整',operated_at:'2026-08-01T10:00:00+08:00'}),
      change({id:'44',reason:'重复技术记录<script>'}),
      change({id:'44',reason:'重复技术记录'}),
      change({id:'43',kind:'unknown' as MembershipChange['kind'],reason:'technical-secret'}),
    ])
    const wrapper=await mountMembership(); await flushPromises()
    expect(wrapper.text()).toContain('10 次'); expect(wrapper.text()).toContain('课次调整')
    expect(wrapper.text()).not.toContain('technical-secret'); expect(wrapper.text()).not.toContain('重复技术记录')
    const cards=wrapper.findAll('.timeline .card'); expect(cards).toHaveLength(2); expect(cards[0].text()).toContain('课次调整')
    expect(wrapper.text()).toContain('部分异常记录已安全隐藏')
  })

  it('S13 preserves a valid entitlement when audit fails and retries only the audit',async()=>{
    vi.mocked(membershipChangesApi.getList).mockRejectedValueOnce(new Error('technical-secret')).mockResolvedValueOnce([change()])
    const wrapper=await mountMembership(); await flushPromises()
    expect(wrapper.text()).toContain('10 次'); expect(wrapper.text()).toContain('变更记录暂时无法读取'); expect(wrapper.text()).not.toContain('technical-secret')
    await wrapper.get('[data-testid="retry-membership-audit"]').trigger('click'); await flushPromises()
    expect(studentsApi.getList).toHaveBeenCalledOnce(); expect(membershipChangesApi.getList).toHaveBeenCalledTimes(2); expect(wrapper.text()).toContain('开户注册')
  })

  it('S13 treats a conflicting latest after snapshot as unconfirmed instead of normal facts',async()=>{
    vi.mocked(membershipChangesApi.getList).mockResolvedValueOnce([change({after_snapshot:{...change().after_snapshot,balance:9}})])
    const wrapper=await mountMembership(); await flushPromises()
    expect(wrapper.text()).toContain('当前权益与最新审计无法相互确认'); expect(wrapper.find('.timeline .card').exists()).toBe(false)
  })

  it('S13 preserves old audit on failed background refresh, clears only on authoritative empty, then recovers',async()=>{
    const wrapper=await mountMembership();await flushPromises();expect(wrapper.text()).toContain('开户注册')
    vi.mocked(membershipChangesApi.getList).mockRejectedValueOnce(new Error('technical-secret'))
    await wrapper.get('[data-testid="refresh-membership-audit"]').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('开户注册');expect(wrapper.text()).toContain('暂时无法读取');expect(wrapper.text()).not.toContain('technical-secret')
    vi.mocked(membershipChangesApi.getList).mockResolvedValueOnce([])
    await wrapper.get('[data-testid="retry-membership-audit"]').trigger('click');await flushPromises()
    expect(wrapper.text()).toContain('暂无权益变更记录');expect(wrapper.text()).not.toContain('开户注册')
  })

  it('S13 binds an audit flight to the current profile and membership when entitlement changes',async()=>{
    const membershipB={...student.membership,balance:8}
    const studentB={...student,membership:membershipB}
    const changeB=change({
      id:'52',kind:'balance_correction',before_snapshot:change().after_snapshot,
      after_snapshot:{...change().after_snapshot,balance:8},reason:'权益 B 调整',operated_at:'2026-08-20T10:00:00+08:00',
    })
    let resolveA!:(value:MembershipChange[])=>void
    let resolveB!:(value:MembershipChange[])=>void
    vi.mocked(studentsApi.getList).mockResolvedValueOnce([student]).mockResolvedValueOnce([studentB])
    vi.mocked(membershipChangesApi.getList)
      .mockReturnValueOnce(new Promise(resolve=>{resolveA=resolve}))
      .mockReturnValueOnce(new Promise(resolve=>{resolveB=resolve}))

    const wrapper=await mountMembership();await flushPromises()
    expect(wrapper.text()).toContain('10 次')
    await wrapper.get('[data-testid="refresh-membership-profile"]').trigger('click');await flushPromises()
    expect(studentsApi.getList).toHaveBeenCalledTimes(2)
    expect(membershipChangesApi.getList).toHaveBeenCalledTimes(2)
    expect(wrapper.text()).toContain('8 次')

    resolveA([change()]);await flushPromises()
    expect(wrapper.text()).not.toContain('开户注册')
    expect(wrapper.text()).not.toContain('当前权益与最新审计无法相互确认')

    resolveB([changeB]);await flushPromises()
    expect(wrapper.text()).toContain('权益 B 调整')
    expect(wrapper.text()).not.toContain('开户注册')
  })

  it('S13 validates Shanghai-derived states and all five balance semantics',async()=>{
    vi.useFakeTimers();vi.setSystemTime(new Date('2026-08-28T04:00:00Z'))
    const cases=[
      [{kind:'count',starts_on:'2026-01-01',expires_on:'2026-12-31',balance:3,validity_status:'active'},'3 次','有效'],
      [{kind:'stored_value',starts_on:'2026-01-01',expires_on:'2026-12-31',balance:1234,validity_status:'active'},'¥12.34','有效'],
      [{kind:'month',starts_on:'2026-09-01',expires_on:'2026-09-30',balance:0,validity_status:'not_started'},'按有效期使用','未生效'],
      [{kind:'quarter',starts_on:'2026-01-01',expires_on:'2026-09-02',balance:0,validity_status:'expiring'},'按有效期使用','即将到期'],
      [{kind:'year',starts_on:'2025-01-01',expires_on:'2026-08-27',balance:0,validity_status:'expired'},'按有效期使用','已到期'],
    ] as const
    for(const [membership,balance,label] of cases){
      vi.mocked(studentsApi.getList).mockResolvedValueOnce([{...student,membership:{...membership}} as StudentProfile])
      vi.mocked(membershipChangesApi.getList).mockResolvedValueOnce([change({after_snapshot:{kind:membership.kind,starts_on:membership.starts_on,expires_on:membership.expires_on,balance:membership.balance}})])
      const wrapper=await mountMembership();await flushPromises();expect(wrapper.text()).toContain(balance);expect(wrapper.text()).toContain(label);wrapper.unmount()
    }
  })

  it('G05 sends no PATCH for zero change and sends changed-only account data after an authoritative preflight',async()=>{
    const {wrapper}=await mountProfile(); const update=vi.spyOn(authApi,'updateProfile').mockResolvedValue({...actor,name:'新姓名'})
    await wrapper.get('[data-testid="account-profile-form"]').trigger('submit'); await flushPromises(); expect(update).not.toHaveBeenCalled()
    await wrapper.get('[data-testid="account-name"]').setValue(' 新姓名 '); await wrapper.get('[data-testid="account-profile-form"]').trigger('submit'); await flushPromises()
    expect(authApi.getProfile).toHaveBeenCalledTimes(2); expect(update).toHaveBeenCalledWith({name:'新姓名'}); expect(wrapper.text()).toContain('账号资料已保存')
  })

  it('G05 preserves account draft and blocks PATCH when the preflight actor drifts',async()=>{
    const {wrapper}=await mountProfile(); const update=vi.spyOn(authApi,'updateProfile')
    vi.mocked(authApi.getProfile).mockResolvedValueOnce({...actor,company_id:'8'})
    await wrapper.get('[data-testid="account-name"]').setValue('未保存姓名'); await wrapper.get('[data-testid="account-profile-form"]').trigger('submit'); await flushPromises()
    expect(update).not.toHaveBeenCalled(); expect((wrapper.get('[data-testid="account-name"]').element as HTMLInputElement).value).toBe('未保存姓名'); expect(wrapper.text()).toContain('账号身份已发生变化')
  })

  it('G05 rejects malformed account PATCH success without mutating Pinia or binding success',async()=>{
    const {wrapper,auth}=await mountProfile(); vi.spyOn(authApi,'updateProfile').mockResolvedValue({...actor,id:'88',name:'新姓名'})
    await wrapper.get('[data-testid="account-name"]').setValue('新姓名'); await wrapper.get('[data-testid="account-profile-form"]').trigger('submit'); await flushPromises()
    expect(auth.user?.id).toBe('9'); expect(wrapper.text()).toContain('无法确认保存结果'); expect(wrapper.text()).not.toContain('账号资料已保存')
  })

  it('G05 sends only changed student fields after actor and owned-profile preflight',async()=>{
    const {wrapper}=await mountProfile(); const update=vi.spyOn(studentsApi,'update').mockResolvedValue({...student,training_goal:'增强核心'})
    await wrapper.get('[data-testid="student-goal"]').setValue('增强核心'); await wrapper.get('[data-testid="student-profile-form"]').trigger('submit'); await flushPromises()
    expect(authApi.getProfile).toHaveBeenCalledTimes(2); expect(studentsApi.getDetail).toHaveBeenCalledWith('31'); expect(update).toHaveBeenCalledWith('31',{training_goal:'增强核心'})
  })

  it('G05 accepts the verified account projection when saving an already edited student section',async()=>{
    const {wrapper}=await mountProfile()
    const updatedActor={...actor,name:'新姓名'}
    const studentWithUpdatedAccount={...student,account:{...student.account,name:'新姓名'}}
    vi.mocked(authApi.getProfile).mockResolvedValueOnce(actor).mockResolvedValueOnce(updatedActor)
    vi.spyOn(authApi,'updateProfile').mockResolvedValue(updatedActor)
    vi.mocked(studentsApi.getDetail).mockResolvedValueOnce(studentWithUpdatedAccount)
    const updateStudent=vi.spyOn(studentsApi,'update').mockResolvedValue({...studentWithUpdatedAccount,training_goal:'增强核心'})

    await wrapper.get('[data-testid="account-name"]').setValue('新姓名')
    await wrapper.get('[data-testid="student-goal"]').setValue('增强核心')
    await wrapper.get('[data-testid="account-profile-form"]').trigger('submit');await flushPromises()
    expect(wrapper.text()).toContain('账号资料已保存')
    expect((wrapper.get('[data-testid="student-goal"]').element as HTMLTextAreaElement).value).toBe('增强核心')

    await wrapper.get('[data-testid="student-profile-form"]').trigger('submit');await flushPromises()
    expect(updateStudent).toHaveBeenCalledWith('31',{training_goal:'增强核心'})
    expect(wrapper.text()).toContain('学员资料已保存')
  })

  it('G05 blocks invalid dates and unsafe text at the function boundary',async()=>{
    const {wrapper}=await mountProfile(); const update=vi.spyOn(studentsApi,'update')
    await wrapper.get('[data-testid="student-birth-date"]').setValue('2026-02-30'); await wrapper.get('[data-testid="student-goal"]').setValue('<script>bad</script>'); await wrapper.get('[data-testid="student-profile-form"]').trigger('submit'); await flushPromises()
    expect(update).not.toHaveBeenCalled(); expect(wrapper.text()).toContain('有效出生日期'); expect(wrapper.text()).not.toContain('<script>')
  })

  it('G05 keeps the student draft when an abnormal 2xx changes immutable facts',async()=>{
    const {wrapper}=await mountProfile(); vi.spyOn(studentsApi,'update').mockResolvedValue({...student,training_goal:'增强核心',health_notes:'被越权改写'})
    await wrapper.get('[data-testid="student-goal"]').setValue('增强核心'); await wrapper.get('[data-testid="student-profile-form"]').trigger('submit'); await flushPromises()
    expect((wrapper.get('[data-testid="student-goal"]').element as HTMLTextAreaElement).value).toBe('增强核心'); expect(wrapper.text()).toContain('无法确认保存结果'); expect(wrapper.text()).not.toContain('学员资料已保存')
  })

  it.each<UserRole>(['super_admin','company_admin','store_manager','trainer'])('G05 loads active %s without requesting student facts',async(role)=>{
    const user={...actor,role,company_id:role==='super_admin'?null:'2'};const {wrapper}=await mountProfile(user)
    expect(wrapper.get('[data-account-state="ready"]')).toBeTruthy();expect(studentsApi.getList).not.toHaveBeenCalled();expect(wrapper.find('[data-student-state]').exists()).toBe(false)
  })

  it('G05 clears old facts and ignores a late response when the active actor changes',async()=>{
    const {wrapper,auth}=await mountProfile();let release!:(value:AuthenticatedUser)=>void
    vi.mocked(authApi.getProfile).mockReturnValueOnce(new Promise(resolve=>{release=resolve}))
    auth.user={...actor,id:'10',name:'另一账号'};await flushPromises();release(actor);await flushPromises()
    expect(wrapper.text()).not.toContain('周同学');expect(auth.user?.id).toBe('10')
  })
})
