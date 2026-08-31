import { apiClient } from '@/api/client'

export type MediaPurpose = 'avatar' | 'course_template_cover' | 'body_assessment' | 'student_feedback'

export interface MediaAccess {
  reference: string
  purpose: MediaPurpose
  state: 'available'
  object_id: number | null
  content_type: 'image/jpeg' | 'image/png' | 'image/webp'
  file_size: number
  access_url: string
  thumbnail_access_url: string
  expires_at: string
}

export const mediaApi = {
  async uploadImage(file: File, purpose: MediaPurpose, options?: { companyId?: number }) {
    const body = new FormData()
    body.append('file', file)
    body.append('purpose', purpose)
    if (options?.companyId) body.append('company_id', String(options.companyId))
    return (await apiClient.post<MediaAccess>('media/images/', body)).data
  },
  async getAccess(reference: string) {
    return (await apiClient.get<MediaAccess>('media/access/', { params: { reference } })).data
  },
  async discard(reference: string) {
    await apiClient.delete('media/images/', { params: { reference } })
  },
}
