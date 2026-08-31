import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '@/api/client'
import { usersApi } from '@/api/modules/auth'

if (false) {
  // @ts-expect-error users only exposes q and role query parameters
  void usersApi.getList({ status:'active' })
  // @ts-expect-error role must be one of the five frozen values
  void usersApi.getList({ role:'coach' })
}

describe('usersApi', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('lists and creates tenant users through the published V2 API', async () => {
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: { results: [{ id: '1' }] } })
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: { id: '2' } })
    await expect(usersApi.getList({ q:'林',role: 'trainer' })).resolves.toEqual([{ id: '1' }])
    await usersApi.getList()
    await usersApi.create({ mobile: '13800000000', password: 'secret123', name: '教练', role: 'trainer', status: 'active' })
    expect(get).toHaveBeenNthCalledWith(1,'users/', { params: { q:'林',role: 'trainer' } })
    expect(get).toHaveBeenNthCalledWith(2,'users/', { params: {} })
    expect(post).toHaveBeenCalledWith('users/', expect.objectContaining({ role: 'trainer' }))
  })
})
