import { apiClient } from '@/api/client'
import { getAllPages } from '@/api/pagination'

export type LifecycleStatus = 'active' | 'disabled'
export type Weekday = 'mon' | 'tue' | 'wed' | 'thu' | 'fri' | 'sat' | 'sun'
export interface BusinessHourInterval { start: string; end: string }
export type WeeklyBusinessHours = Record<Weekday, BusinessHourInterval[]>

export const emptyWeeklyBusinessHours = (): WeeklyBusinessHours => ({
  mon: [], tue: [], wed: [], thu: [], fri: [], sat: [], sun: [],
})

export interface Room {
  id: string
  company_id: string
  store_id: string
  name: string
  capacity: number
  facilities: string[]
  status: LifecycleStatus
}

export interface Store {
  id: string
  company_id: string
  name: string
  address: string
  contact_mobile: string
  business_hours: string
  weekly_business_hours: WeeklyBusinessHours
  status: LifecycleStatus
  rooms: Room[]
  created_at: string
  updated_at: string
}

export interface Company {
  id: string
  name: string
  registration_slug: string
  contact_name: string
  contact_mobile: string
  contract_starts_on: string
  contract_ends_on: string
  status: LifecycleStatus
  first_activated_at: string | null
  created_at: string
  updated_at: string
}

export type CompanyCreate = Pick<Company, 'name' | 'contact_name' | 'contact_mobile' | 'contract_starts_on' | 'contract_ends_on'>
export type CompanyUpdate = Partial<Pick<Company, 'name' | 'contact_name' | 'contact_mobile' | 'contract_starts_on' | 'contract_ends_on' | 'status'>>
export interface StoreWrite {
  company_id?: number
  name: string
  address: string
  contact_mobile?: string
  weekly_business_hours: WeeklyBusinessHours
  status?: LifecycleStatus
}
export type StoreUpdate = Partial<Omit<StoreWrite, 'company_id'>>
export type RoomWrite = Omit<Room, 'id' | 'company_id' | 'store_id' | 'status'> & { store_id: number; status?: LifecycleStatus }

export const companiesApi = {
  async getList() {
    return getAllPages<Company>('companies/')
  },
  async getDetail(id: string) { return (await apiClient.get<Company>(`companies/${id}/`)).data },
  async create(payload: CompanyCreate) { return (await apiClient.post<Company>('companies/', payload)).data },
  async update(id: string, payload: CompanyUpdate) { return (await apiClient.patch<Company>(`companies/${id}/`, payload)).data },
  async delete(id: string) { await apiClient.delete(`companies/${id}/`) },
}

export const storesApi = {
  async getList() {
    return getAllPages<Store>('stores/')
  },
  async getDetail(id: string) { return (await apiClient.get<Store>(`stores/${id}/`)).data },
  async create(payload: StoreWrite) { return (await apiClient.post<Store>('stores/', payload)).data },
  async update(id: string, payload: StoreUpdate) { return (await apiClient.patch<Store>(`stores/${id}/`, payload)).data },
  async delete(id: string) { await apiClient.delete(`stores/${id}/`) },
}

export const roomsApi = {
  async getList() {
    return getAllPages<Room>('rooms/')
  },
  async getDetail(id: string) { return (await apiClient.get<Room>(`rooms/${id}/`)).data },
  async create(payload: RoomWrite) { return (await apiClient.post<Room>('rooms/', payload)).data },
  async update(id: string, payload: Partial<Omit<RoomWrite, 'store_id'>>) { return (await apiClient.patch<Room>(`rooms/${id}/`, payload)).data },
  async delete(id: string) { await apiClient.delete(`rooms/${id}/`) },
}
