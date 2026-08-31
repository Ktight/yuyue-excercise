import { afterEach,describe,expect,it,vi } from 'vitest'
import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

describe('fixed V2 page-number consumption',()=>{
  afterEach(()=>vi.restoreAllMocks())
  it('keeps the first request literal and follows page 2 until count is complete',async()=>{
    const first=Array.from({length:20},(_,index)=>index+1)
    const get=vi.spyOn(apiClient,'get')
      .mockResolvedValueOnce({data:{count:21,next:'http://test/api/items/?page=2',previous:null,results:first}})
      .mockResolvedValueOnce({data:{count:21,next:null,previous:'http://test/api/items/',results:[21]}})
    await expect(getAllPages<number>('items/',{status:'active'})).resolves.toEqual([...first,21])
    expect(get).toHaveBeenNthCalledWith(1,'items/',{params:{status:'active'}})
    expect(get).toHaveBeenNthCalledWith(2,'items/',{params:{status:'active',page:2}})
  })
})
