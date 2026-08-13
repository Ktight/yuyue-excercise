export * from './types';
export * from './http';

import { apiRequest, prepareCsrf } from './http';
import type {
  Course, DataEnvelope, Identity, ListEnvelope, Member, Coach,
  TrainingPlan, TrainingRecord, Venue,
} from './types';

export const authApi = {
  session: () => apiRequest<DataEnvelope<Identity>>('/api/v1/auth/session'),
  async login(login: string, password: string) {
    await prepareCsrf();
    return apiRequest<DataEnvelope<Identity>>('/api/v1/auth/session', {
      method: 'POST', body: JSON.stringify({ login, password }),
    });
  },
  logout: () => apiRequest<void>('/api/v1/auth/session', { method: 'DELETE' }),
  changePassword: (currentPassword: string, newPassword: string) => apiRequest<DataEnvelope<Identity>>('/api/v1/auth/credentials', {
    method: 'PATCH', body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  }),
};

export const courseApi = {
  list: (url = '/api/v1/courses?page_size=50') => apiRequest<ListEnvelope<Course>>(url),
  get: (id: string) => apiRequest<DataEnvelope<Course>>(`/api/v1/courses/${id}`),
};

export const peopleApi = {
  members: (url = '/api/v1/members?page_size=50') => apiRequest<ListEnvelope<Member>>(url),
  member: (id: string) => apiRequest<DataEnvelope<Member>>(`/api/v1/members/${id}`),
  updateMember: (id: string, body: Pick<Member, 'name'> & Partial<Pick<Member, 'avatar' | 'contact'>>) =>
    apiRequest<DataEnvelope<Member>>(`/api/v1/members/${id}`, {
      method: 'PATCH', body: JSON.stringify(body),
    }),
  coaches: (url = '/api/v1/coaches?page_size=50') => apiRequest<ListEnvelope<Coach>>(url),
  coach: (id: string) => apiRequest<DataEnvelope<Coach>>(`/api/v1/coaches/${id}`),
  updateCoach: (id: string, body: Pick<Coach, 'name'> & Partial<Pick<Coach, 'avatar' | 'contact' | 'bio'>>) =>
    apiRequest<DataEnvelope<Coach>>(`/api/v1/coaches/${id}`, {
      method: 'PATCH', body: JSON.stringify(body),
    }),
  plan: (memberId: string) => apiRequest<DataEnvelope<TrainingPlan>>(`/api/v1/members/${memberId}/training-plan`),
  savePlan: (memberId: string, content: string) => apiRequest<DataEnvelope<TrainingPlan>>(`/api/v1/members/${memberId}/training-plan`, {
    method: 'PUT', body: JSON.stringify({ content }),
  }),
};

export const recordApi = {
  list: (url = '/api/v1/training-records?page_size=50') => apiRequest<ListEnvelope<TrainingRecord>>(url),
  get: (id: string) => apiRequest<DataEnvelope<TrainingRecord>>(`/api/v1/training-records/${id}`),
  forCourse: (courseId: string) => apiRequest<DataEnvelope<TrainingRecord>>(`/api/v1/courses/${courseId}/training-record`),
  create: (courseId: string, body: Partial<TrainingRecord>) => apiRequest<DataEnvelope<TrainingRecord>>(`/api/v1/courses/${courseId}/training-record`, {
    method: 'POST', body: JSON.stringify(body),
  }),
  update: (id: string, body: Partial<TrainingRecord>) => apiRequest<DataEnvelope<TrainingRecord>>(`/api/v1/training-records/${id}`, {
    method: 'PATCH', body: JSON.stringify(body),
  }),
  uploadMedia: (recordId: string, file: File) => {
    const body = new FormData();
    body.append('file', file);
    return apiRequest<DataEnvelope<TrainingRecord['media'][number]>>(`/api/v1/training-records/${recordId}/media`, {
      method: 'POST', body,
    });
  },
  deleteMedia: (recordId: string, mediaId: string) => apiRequest<void>(`/api/v1/training-records/${recordId}/media/${mediaId}`, {
    method: 'DELETE',
  }),
};

export const venueApi = {
  list: (url = '/api/v1/venues?page_size=50') => apiRequest<ListEnvelope<Venue>>(url),
  get: (id: string) => apiRequest<DataEnvelope<Venue>>(`/api/v1/venues/${id}`),
};
