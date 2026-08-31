import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '@/api/client'
import { stageReportsApi } from '@/api/modules/reports'

describe('stage report contracts',()=>{
  afterEach(()=>vi.restoreAllMocks())
  it('uses literal own-scope list and detail paths',async()=>{
    const get=vi.spyOn(apiClient,'get').mockResolvedValue({data:{results:[]}})
    await stageReportsApi.list({status:'published'})
    get.mockResolvedValue({data:{id:'8'}})
    await stageReportsApi.get('8')
    expect(get).toHaveBeenNthCalledWith(1,'stage-reports/',{params:{status:'published'}})
    expect(get).toHaveBeenNthCalledWith(2,'stage-reports/8/')
  })
  it('uses the literal preview, draft mutation, refresh and publish paths',async()=>{
    const get=vi.spyOn(apiClient,'get').mockResolvedValue({data:{total_sessions:0}})
    const post=vi.spyOn(apiClient,'post').mockResolvedValue({data:{id:'8'}})
    const patch=vi.spyOn(apiClient,'patch').mockResolvedValue({data:{id:'8'}})
    const preview={student_id:3,start_date:'2026-08-01',end_date:'2026-08-27'}
    const create={...preview,trainer_comment:'保持练习',next_stage_advice:'稳定呼吸'}
    await stageReportsApi.preview(preview)
    await stageReportsApi.create(create)
    await stageReportsApi.update('8',{trainer_comment:'更新总结'})
    await stageReportsApi.refresh('8')
    await stageReportsApi.publish('8')
    expect(get).toHaveBeenCalledWith('stage-reports/preview/',{params:preview})
    expect(post).toHaveBeenNthCalledWith(1,'stage-reports/',create)
    expect(patch).toHaveBeenCalledWith('stage-reports/8/',{trainer_comment:'更新总结'})
    expect(post).toHaveBeenNthCalledWith(2,'stage-reports/8/refresh/')
    expect(post).toHaveBeenNthCalledWith(3,'stage-reports/8/publish/')
  })
})
