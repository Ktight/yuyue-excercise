import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export type ClassRecordStatus = 'draft' | 'completed'
export type ClassTemplateScope = 'personal' | 'company_shared'
export type LifecycleStatus = 'active' | 'disabled'
export type PoseEntry = { name:string; duration:number; notes:string; variations:string; assists:string }
export type PoseSequence = { warmup:PoseEntry[]; main:PoseEntry[]; cooldown:PoseEntry[] }

export interface ClassMedia {
  id:string; media_type:'image'|'video'; original_filename:string; file_size:number
  caption:string; annotations:unknown|null; sort_order:number
  storage_state:'uploading'|'available'|'pending_delete'|'upload_failed'
  access_url?:string|null; thumbnail_access_url?:string|null; expires_at?:string|null
}

export interface ClassRecord {
  id:string; company_id:string; attendance_id:string; attendance_status:string; schedule_id:string
  student_id:string; student_name:string; trainer_id:string; trainer_name:string
  store_id:string; store_name:string; plan_id:string|null; plan:{id:string;title:string;progress_percentage:number}|null; source_template_id:string|null
  class_date:string; theme:string; session_number:number|null; pose_sequence:PoseSequence
  trainer_notes:string; homework:string; completion_rating:number|null
  improvement_tags:string[]; next_focus:string; status:ClassRecordStatus; media:ClassMedia[]
  created_at:string; updated_at:string
}

export interface ClassRecordListFilters {
  student_id?:number; schedule_id?:number; trainer_id?:number; status?:ClassRecordStatus
  date_from?:string; date_to?:string; ordering?:'class_date'|'-class_date'
}

export interface ClassRecordCreate {
  attendance_id:number; plan_id?:number|null; theme:string; source_template_id?:number|null; pose_sequence?:PoseSequence
  trainer_notes?:string; homework?:string; completion_rating?:number|null
  improvement_tags?:string[]; next_focus?:string; status?:ClassRecordStatus
}

export interface ClassRecordUpdate {
  plan_id?:number|null; theme?:string; pose_sequence?:PoseSequence; trainer_notes?:string; homework?:string
  completion_rating?:number|null; improvement_tags?:string[]; next_focus?:string; status?:ClassRecordStatus
}

export type BatchClassRecordValues = Partial<Omit<ClassRecordCreate,'attendance_id'>>
export interface BatchClassRecordCreate {
  schedule_id:number
  common_data:BatchClassRecordValues & {theme:string}
  student_overrides?:Record<string,BatchClassRecordValues>
}

export interface ClassTemplate {
  id:string; company_id:string; creator_id:string; creator_name:string; name:string
  scope:ClassTemplateScope; course_template_id:string|null; course_template_name:string|null
  pose_sequence:PoseSequence; notes_template:string; status:LifecycleStatus
  created_at:string; updated_at:string
}

export interface ClassTemplateListFilters {
  scope?:ClassTemplateScope; status?:LifecycleStatus; course_template_id?:number
}

export interface ClassTemplateCreate {
  company_id?:number|null; name:string; scope:ClassTemplateScope; course_template_id?:number|null
  pose_sequence:PoseSequence; notes_template?:string
}

export interface ClassTemplateUpdate {
  name?:string; course_template_id?:number|null; pose_sequence?:PoseSequence
  notes_template?:string; status?:LifecycleStatus
}

export interface ClassMediaUpdate {
  caption?:string; annotations?:unknown|null; sort_order?:number
}

export const emptyPoseSequence = ():PoseSequence => ({ warmup:[], main:[], cooldown:[] })

export const classRecordsApi = {
  async list(params?:ClassRecordListFilters) {
    return getAllPages<ClassRecord>('class-records/', params)
  },
  async get(id:string) { return (await apiClient.get<ClassRecord>(`class-records/${id}/`)).data },
  async create(payload:ClassRecordCreate) {
    return (await apiClient.post<ClassRecord>('class-records/', payload)).data
  },
  async update(id:string, payload:ClassRecordUpdate) {
    return (await apiClient.patch<ClassRecord>(`class-records/${id}/`, payload)).data
  },
  async batchCreate(payload:BatchClassRecordCreate) {
    return (await apiClient.post<{results:ClassRecord[]}>('class-records/batch/', payload)).data.results
  },
}

export const classMediaApi = {
  async list(recordId:string) { return (await apiClient.get<ClassMedia[]>(`class-records/${recordId}/media/`)).data },
  async upload(recordId:string, file:File) {
    const body = new FormData(); body.append('file', file)
    return (await apiClient.post<ClassMedia>(`class-records/${recordId}/media/`, body)).data
  },
  async update(recordId:string, mediaId:string, payload:ClassMediaUpdate) {
    return (await apiClient.patch<ClassMedia>(`class-records/${recordId}/media/${mediaId}/`, payload)).data
  },
  async remove(recordId:string, mediaId:string) { await apiClient.delete(`class-records/${recordId}/media/${mediaId}/`) },
}

export const classTemplatesApi = {
  async list(params?:ClassTemplateListFilters) {
    return getAllPages<ClassTemplate>('class-templates/', params)
  },
  async get(id:string) { return (await apiClient.get<ClassTemplate>(`class-templates/${id}/`)).data },
  async create(payload:ClassTemplateCreate) {
    return (await apiClient.post<ClassTemplate>('class-templates/', payload)).data
  },
  async update(id:string, payload:ClassTemplateUpdate) {
    return (await apiClient.patch<ClassTemplate>(`class-templates/${id}/`, payload)).data
  },
  async remove(id:string) { await apiClient.delete(`class-templates/${id}/`) },
}
