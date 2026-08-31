import { apiClient } from '@/api/client'

export type AlertDispositionFilter = 'all' | 'unread' | 'read'
export type AlertDisposition = 'unread' | 'read'
export type AlertSeverity = 'danger' | 'warning' | 'info'
export type AlertType = 'membership_expiring' | 'student_inactive' | 'plan_expiring' | 'class_record_draft'
export type AlertSubjectType = 'student' | 'training_plan' | 'class_record'

export interface OperationalAlert {
  key: string
  type: AlertType
  severity: AlertSeverity
  subject: { type: AlertSubjectType; id: string }
  trigger_window: string
  message: string
  link: string
  disposition: AlertDisposition
}

export interface AlertListResponse {
  count?: number
  next?: string | null
  previous?: string | null
  results: OperationalAlert[]
  unread_count: number
}

export interface AlertReceiptResponse {
  alert_key: string
  status: 'read' | 'ignored'
  disposed_at: string
}

export interface AlertReadAllResponse extends AlertListResponse {
  updated_count: number
}

const receiptPath = (key: string, action: 'read' | 'ignore') =>
  `alerts/${encodeURIComponent(key)}/${action}/`

export const alertsApi = {
  async list(disposition?: AlertDispositionFilter): Promise<AlertListResponse> {
    const results:OperationalAlert[]=[]
    const first=await apiClient.get<AlertListResponse>('alerts/',{params:disposition?{disposition}:undefined})
    results.push(...first.data.results)
    if(!first.data.next||first.data.count===undefined||results.length>=first.data.count)return first.data
    let unread_count=first.data.unread_count
    for(let page=2;results.length<first.data.count;page+=1){const {data}=await apiClient.get<AlertListResponse>('alerts/',{params:{...(disposition?{disposition}:{}),page}});results.push(...data.results);unread_count=data.unread_count;if(!data.next||!data.results.length)break}
    return{...first.data,results,unread_count,next:null}
  },
  async read(alertKey: string): Promise<AlertReceiptResponse> {
    return (await apiClient.post<AlertReceiptResponse>(receiptPath(alertKey, 'read'), {})).data
  },
  async ignore(alertKey: string): Promise<AlertReceiptResponse> {
    return (await apiClient.post<AlertReceiptResponse>(receiptPath(alertKey, 'ignore'), {})).data
  },
  async readAll(): Promise<AlertReadAllResponse> {
    return (await apiClient.post<AlertReadAllResponse>('alerts/read-all/', {})).data
  },
}
