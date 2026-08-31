import { afterEach, describe, expect, it, vi } from 'vitest'

import { apiClient } from '@/api/client'
import { mediaApi } from '@/api/modules/media'

describe('private media API contract', () => {
  afterEach(() => vi.restoreAllMocks())

  it('uploads each image as multipart and refreshes access by opaque reference', async () => {
    const response = {
      reference: 'media:0123456789abcdef0123456789abcdef',
      purpose: 'body_assessment' as const,
      state: 'available' as const,
      object_id: null,
      content_type: 'image/png' as const,
      file_size: 3,
      access_url: '/api/media/content/?token=original',
      thumbnail_access_url: '/api/media/content/?token=thumbnail',
      expires_at: '2026-08-25T12:00:00Z',
    }
    const post = vi.spyOn(apiClient, 'post').mockResolvedValue({ data: response })
    const get = vi.spyOn(apiClient, 'get').mockResolvedValue({ data: response })
    const remove = vi.spyOn(apiClient, 'delete').mockResolvedValue({ data: undefined })
    const file = new File(['png'], 'assessment.png', { type: 'image/png' })

    expect(await mediaApi.uploadImage(file, 'body_assessment', { companyId: 4 })).toEqual(response)
    const body = post.mock.calls[0][1] as FormData
    expect(post.mock.calls[0][0]).toBe('media/images/')
    expect(body.get('file')).toBe(file)
    expect(body.get('purpose')).toBe('body_assessment')
    expect(body.get('company_id')).toBe('4')

    await mediaApi.getAccess(response.reference)
    await mediaApi.discard(response.reference)
    expect(get).toHaveBeenCalledWith('media/access/', { params: { reference: response.reference } })
    expect(remove).toHaveBeenCalledWith('media/images/', { params: { reference: response.reference } })
  })
})
