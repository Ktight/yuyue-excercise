import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export interface ReportAssessmentSnapshot {
  id:string;assess_date:string;height:number|null;weight:number|null
  posture_spine:string;posture_pelvis:string;posture_shoulder:string
  flexibility_score:number|null;core_strength_score:number|null;photos:string[];notes:string
}
export interface StageReportSnapshot {
  schema_version:number;generated_at:string;period:{start_date:string;end_date:string};total_sessions:number
  attendance:{present:number;late:number;absent:number;leave:number;total:number;attendance_rate:number|null}
  rating_trend:Array<{date:string;rating:number}>
  assessment_comparison:{before:ReportAssessmentSnapshot|null;after:ReportAssessmentSnapshot|null}
  feedback_distribution:{easy:number;moderate:number;hard:number;total:number}
  trainer_comment_summary:Array<{class_record_id:string;date:string;trainer_id:string;trainer_name:string;comment:string}>
  student_feedback_summary:Array<{feedback_id:string;class_record_id:string;date:string;feeling:string;improvement_note:string;comment:string}>
}
export interface StageReport {
  id:string;company_id:string;student_id:string;student:{id:string;name:string;mobile:string}
  generated_by_id:string;generated_by:{id:string;name:string};version:number
  start_date:string;end_date:string;snapshot:StageReportSnapshot;trainer_comment:string;next_stage_advice:string
  status:'draft'|'published';published_at:string|null;created_at:string;updated_at:string
}
export interface StageReportListParams {status?:StageReport['status'];student_id?:number;trainer_id?:number}
export interface StageReportCreate {student_id:number;start_date:string;end_date:string;trainer_comment?:string;next_stage_advice?:string}
export type StageReportUpdate=Partial<Omit<StageReportCreate,'student_id'>>
export const stageReportsApi={
  async list(params?:StageReportListParams){return getAllPages<StageReport>('stage-reports/',params)},
  async get(id:string){return(await apiClient.get<StageReport>(`stage-reports/${id}/`)).data},
  async preview(params:{student_id:number;start_date:string;end_date:string}){return(await apiClient.get<StageReportSnapshot>('stage-reports/preview/',{params})).data},
  async create(payload:StageReportCreate){return(await apiClient.post<StageReport>('stage-reports/',payload)).data},
  async update(id:string,payload:StageReportUpdate){return(await apiClient.patch<StageReport>(`stage-reports/${id}/`,payload)).data},
  async refresh(id:string){return(await apiClient.post<StageReport>(`stage-reports/${id}/refresh/`)).data},
  async publish(id:string){return(await apiClient.post<StageReport>(`stage-reports/${id}/publish/`)).data},
}
