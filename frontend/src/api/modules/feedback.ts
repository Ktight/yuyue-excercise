import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export type FeedbackFeeling = 'easy' | 'moderate' | 'hard'

export interface StudentFeedback {
  id:string
  company_id:string
  class_record_id:string
  class_record:{id:string;class_date:string;theme:string;trainer_id:string;trainer_name:string}
  student_id:string
  student:{id:string;name:string;mobile:string}
  feeling:FeedbackFeeling
  improvement_note:string
  comment:string
  photos:string[]
  created_at:string
  updated_at:string
}

export interface StudentFeedbackListParams {
  class_record_id?:number
  student_id?:number
  trainer_id?:number
  feeling?:FeedbackFeeling
  has_photos?:boolean
}

export interface StudentFeedbackCreate {
  class_record_id:number
  feeling:FeedbackFeeling
  improvement_note?:string
  comment?:string
  photos?:string[]
}

export type StudentFeedbackUpdate=Partial<Omit<StudentFeedbackCreate,'class_record_id'>>

export const studentFeedbacksApi={
  async list(params?:StudentFeedbackListParams){return getAllPages<StudentFeedback>('student-feedbacks/',params)},
  async get(id:string){return(await apiClient.get<StudentFeedback>(`student-feedbacks/${id}/`)).data},
  async create(payload:StudentFeedbackCreate){return(await apiClient.post<StudentFeedback>('student-feedbacks/',payload)).data},
  async update(id:string,payload:StudentFeedbackUpdate){return(await apiClient.patch<StudentFeedback>(`student-feedbacks/${id}/`,payload)).data},
}
