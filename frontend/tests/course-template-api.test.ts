import { afterEach, describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import { courseTemplatesApi, type CourseTemplateListParams, type CourseTemplateUpdate } from '@/api/modules/courses'

describe('course template API contract', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uses only published course-template endpoints', async () => {
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: { results: [] } })
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: { id: '9' } })
    const patch = vi.spyOn(apiClient, 'patch').mockResolvedValue({ data: { id: '9' } })
    const remove = vi.spyOn(apiClient, 'delete').mockResolvedValue({ data: undefined })

    await courseTemplatesApi.getList({ category: 'private' })
    await courseTemplatesApi.create({ name: '肩颈理疗' } as never)
    await courseTemplatesApi.update('9', { description: '更新说明' })
    await courseTemplatesApi.delete('9')

    expect(get).toHaveBeenCalledWith('course-templates/', { params: { category: 'private' } })
    expect(post).toHaveBeenCalledWith('course-templates/', { name: '肩颈理疗' })
    expect(patch).toHaveBeenCalledWith('course-templates/9/', { description: '更新说明' })
    expect(remove).toHaveBeenCalledWith('course-templates/9/')
  })

  it('keeps list and update payloads inside the OpenAPI whitelist', async () => {
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: { results: [] } })
    const patch = vi.spyOn(apiClient, 'patch').mockResolvedValue({ data: { id: '9' } })
    const params = { q:'肩颈', category:'small_group', status:'active' } satisfies CourseTemplateListParams
    const payload = { name:'肩颈进阶', default_capacity:6, stored_value_cost:8800 } satisfies CourseTemplateUpdate
    await courseTemplatesApi.getList(params)
    await courseTemplatesApi.update('9', payload)
    expect(get).toHaveBeenCalledWith('course-templates/', { params })
    expect(patch).toHaveBeenCalledWith('course-templates/9/', payload)

    // @ts-expect-error list query does not accept tenant expansion
    const invalidList: CourseTemplateListParams = { company_id:'1' }
    // @ts-expect-error updates can never migrate a template to another company
    const invalidUpdate: CourseTemplateUpdate = { company_id:2 }
    expect(invalidList).toBeTruthy();expect(invalidUpdate).toBeTruthy()
  })
})
