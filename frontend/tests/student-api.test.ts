import { afterEach, describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import { assessmentsApi, membershipChangesApi, studentsApi } from '@/api/modules/members'

describe('student profile and assessment API contract', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uses the published student and nested assessment endpoints', async () => {
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: { results: [] } })
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: { id: '7' } })
    const patch = vi.spyOn(apiClient, 'patch').mockResolvedValue({ data: { id: '7' } })

    await studentsApi.getList({ membership_status: 'expiring' })
    await studentsApi.create({ name: '新学员' } as never)
    await studentsApi.update('7', { membership_balance: 8, membership_change_type: 'balance_correction', membership_change_reason: '盘点更正' })
    await membershipChangesApi.getList('7')
    await assessmentsApi.getList('7')
    await assessmentsApi.create('7', { assess_date: '2026-08-25', photos: [] } as never)
    await assessmentsApi.update('7', '3', { notes: '复核' })

    expect(get).toHaveBeenNthCalledWith(1, 'students/', { params: { membership_status: 'expiring' } })
    expect(get).toHaveBeenNthCalledWith(2, 'students/7/membership-changes/')
    expect(get).toHaveBeenNthCalledWith(3, 'students/7/assessments/', { params: undefined })
    expect(post).toHaveBeenNthCalledWith(1, 'students/', { name: '新学员' })
    expect(post).toHaveBeenNthCalledWith(2, 'students/7/assessments/', { assess_date: '2026-08-25', photos: [] })
    expect(patch).toHaveBeenNthCalledWith(1, 'students/7/', { membership_balance: 8, membership_change_type: 'balance_correction', membership_change_reason: '盘点更正' })
    expect(patch).toHaveBeenNthCalledWith(2, 'students/7/assessments/3/', { notes: '复核' })
  })

  it('does not expose an assessment delete operation', () => {
    expect('delete' in assessmentsApi).toBe(false)
  })
})
