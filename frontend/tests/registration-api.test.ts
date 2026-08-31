import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '@/api/client'
import { registrationApi } from '@/api/modules/registration'

describe('public registration API contract',()=>{
  afterEach(()=>vi.restoreAllMocks())
  it('uses the six-path OpenAPI public entry, submit and credentialed result subset literally',async()=>{
    const get=vi.spyOn(apiClient,'get').mockResolvedValue({data:{registration_slug:'new_yoga',company_name:'新瑜伽',stores:[]}})
    const post=vi.spyOn(apiClient,'post').mockResolvedValue({data:{id:'8',status:'pending',tracking_token:'token',created_at:''}})
    await registrationApi.getEntry('new_yoga')
    await registrationApi.submit({registration_slug:'new_yoga',home_store_id:3,name:'学员甲',mobile:'13700000000',password:'password1'})
    await registrationApi.getResult('8','tracking-token')
    expect(get).toHaveBeenNthCalledWith(1,'registration-entries/new_yoga/',{skipAuthRefresh:true})
    expect(post).toHaveBeenCalledWith('registration-applications/',{registration_slug:'new_yoga',home_store_id:3,name:'学员甲',mobile:'13700000000',password:'password1'},{skipAuthRefresh:true})
    expect(get).toHaveBeenNthCalledWith(2,'registration-applications/8/result/',{headers:{'X-Registration-Token':'tracking-token'},skipAuthRefresh:true})
  })
})
