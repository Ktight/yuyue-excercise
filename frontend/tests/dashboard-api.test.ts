import { afterEach, describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import { dashboardApi, type DashboardParams } from '@/api/modules/dashboard'

describe('dashboard API contract', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uses the literal dashboard path without fake query parameters', async () => {
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: { kind: 'trainer' } })

    await dashboardApi.get()
    await dashboardApi.get({ start_date: '2026-08-01', end_date: '2026-08-27' })

    expect(get).toHaveBeenNthCalledWith(1, 'dashboard/')
    expect(get).toHaveBeenNthCalledWith(2, 'dashboard/', {
      params: { start_date: '2026-08-01', end_date: '2026-08-27' },
    })
  })

  it('types only the two frozen dashboard date parameters', () => {
    const valid: DashboardParams = { start_date: '2026-08-01', end_date: '2026-08-27' }
    const invalid: DashboardParams = {
      start_date: '2026-08-01',
      end_date: '2026-08-27',
      // @ts-expect-error dashboard scope is always derived from the signed-in account
      trainer_id: '7',
    }
    expect(valid).not.toHaveProperty('trainer_id')
    expect(invalid).toHaveProperty('trainer_id')
  })
})
