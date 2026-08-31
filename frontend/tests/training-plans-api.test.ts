import { beforeEach,describe,expect,it,vi } from 'vitest'
import { apiClient } from '@/api/client'
import { trainingPlansApi } from '@/api/modules/trainingPlans'

vi.mock('@/api/client',()=>({apiClient:{get:vi.fn(),post:vi.fn(),patch:vi.fn(),delete:vi.fn()}}))

describe('training plan API contract',()=>{
  beforeEach(()=>{vi.clearAllMocks();vi.mocked(apiClient.get).mockResolvedValue({data:{results:[]}});vi.mocked(apiClient.post).mockResolvedValue({data:{}});vi.mocked(apiClient.patch).mockResolvedValue({data:{}});vi.mocked(apiClient.delete).mockResolvedValue({data:undefined})})
  it('keeps list and detail query parameters closed',()=>{
    if(false){
      // @ts-expect-error tenant scope is JWT-derived
      void trainingPlansApi.list({company_id:1})
      // @ts-expect-error linked page size belongs only to detail
      void trainingPlansApi.list({linked_records_limit:20})
      // @ts-expect-error detail has no arbitrary query
      void trainingPlansApi.get('5',{status:'active'})
    }
    expect(true).toBe(true)
  })
  it('uses literal /api-relative paths and truly empty transition bodies',async()=>{
    await trainingPlansApi.list({student_id:3,status:'paused'})
    await trainingPlansApi.get('5',{linked_records_limit:20,linked_records_offset:0})
    await trainingPlansApi.pause('5');await trainingPlansApi.resume('5');await trainingPlansApi.complete('5')
    expect(apiClient.get).toHaveBeenNthCalledWith(1,'training-plans/',{params:{student_id:3,status:'paused'}})
    expect(apiClient.get).toHaveBeenNthCalledWith(2,'training-plans/5/',{params:{linked_records_limit:20,linked_records_offset:0}})
    expect(apiClient.post).toHaveBeenNthCalledWith(1,'training-plans/5/pause/')
    expect(apiClient.post).toHaveBeenNthCalledWith(2,'training-plans/5/resume/')
    expect(apiClient.post).toHaveBeenNthCalledWith(3,'training-plans/5/complete/')
  })
})
