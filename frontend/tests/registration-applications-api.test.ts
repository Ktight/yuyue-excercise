import { beforeEach,describe,expect,it,vi } from 'vitest'

import { apiClient } from '@/api/client'
import { registrationApplicationsApi, type RegistrationApplication } from '@/components/admin/registrationApplicationsApi'

vi.mock('@/api/client',()=>({apiClient:{get:vi.fn(),post:vi.fn()}}))
const item:RegistrationApplication={id:'8',company:{id:'1',name:'晴空瑜伽'},home_store:{id:'2',name:'中心店'},name:'申请学员',mobile:'13800000003',status:'pending',reviewed_by:null,reviewed_at:null,rejection_reason:'',created_student_id:null,created_at:'2026-08-26T08:00:00Z',updated_at:'2026-08-26T08:00:00Z'}

describe('admin registration applications API',()=>{
  beforeEach(()=>vi.clearAllMocks())
  it('rejects undeclared list parameters at the type boundary',()=>{
    if(false){
      // @ts-expect-error pagination is not declared by the registration list contract
      void registrationApplicationsApi.getList({page:2})
      // @ts-expect-error company scope is derived from JWT and cannot be overridden
      void registrationApplicationsApi.getList({company_id:9})
    }
    expect(true).toBe(true)
  })
  it('uses only the declared list filters and detail route',async()=>{
    vi.mocked(apiClient.get).mockResolvedValueOnce({data:{results:[item]}}).mockResolvedValueOnce({data:item})
    await registrationApplicationsApi.getList({q:'申请',status:'pending',home_store_id:2})
    await registrationApplicationsApi.getDetail('8')
    expect(apiClient.get).toHaveBeenNthCalledWith(1,'registration-applications/',{params:{q:'申请',status:'pending',home_store_id:2}})
    expect(apiClient.get).toHaveBeenNthCalledWith(2,'registration-applications/8/')
  })
  it('sends the exact approve fields and reject reason',async()=>{
    vi.mocked(apiClient.post).mockResolvedValue({data:item})
    const approval={membership_kind:'count' as const,membership_starts_on:'2026-09-01',membership_expires_on:'2027-08-31',membership_balance:12,primary_trainer_id:7}
    await registrationApplicationsApi.approve('8',approval);await registrationApplicationsApi.reject('8','资料不符合要求')
    expect(apiClient.post).toHaveBeenNthCalledWith(1,'registration-applications/8/approve/',approval)
    expect(apiClient.post).toHaveBeenNthCalledWith(2,'registration-applications/8/reject/',{reason:'资料不符合要求'})
  })
})
