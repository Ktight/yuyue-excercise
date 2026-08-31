import { beforeEach, describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import { alertsApi } from '@/api/modules/alerts'

describe('operational alerts API contract', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('lists with only the frozen optional disposition parameter', async () => {
    const response = { results: [], unread_count: 3 }
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: response })

    await expect(alertsApi.list('unread')).resolves.toEqual(response)
    expect(get).toHaveBeenCalledWith('alerts/', { params: { disposition: 'unread' } })

    await alertsApi.list()
    expect(get).toHaveBeenLastCalledWith('alerts/', { params: undefined })
  })

  it('encodes the stable key once and posts an explicit empty body for every receipt action', async () => {
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({
      data: { alert_key: 'plan:7/active', status: 'read', disposed_at: '2026-08-26T08:00:00Z' },
    })

    await alertsApi.read('plan:7/active')
    expect(post).toHaveBeenNthCalledWith(1, 'alerts/plan%3A7%2Factive/read/', {})
    await alertsApi.ignore('already%20encoded')
    expect(post).toHaveBeenNthCalledWith(2, 'alerts/already%2520encoded/ignore/', {})
    await alertsApi.readAll()
    expect(post).toHaveBeenNthCalledWith(3, 'alerts/read-all/', {})
  })
})
