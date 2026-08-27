export * from './types';
export * from './http';

import { apiRequest, prepareCsrf } from './http';
import { courseWritePayload, type CourseWriteBody } from './courseWritePayload';
export { courseWritePayload, type CourseWriteBody } from './courseWritePayload';
import type {
  Account, Course, CourseMedia, DataEnvelope, Identity, ListEnvelope, Member, Coach,
  MemberRegistrationApplication, TrainingPlan, TrainingRecord, Venue,
} from './types';

async function allPages<T>(path: string): Promise<T[]> {
  const items: T[] = [];
  let next: string | null = path;
  while (next) {
    const page: ListEnvelope<T> = await apiRequest<ListEnvelope<T>>(next);
    items.push(...page.data);
    next = page.links.next;
  }
  return items;
}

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

export const registrationApi = {
  async submit(body: { name: string; mobile: string; password: string }) {
    await prepareCsrf();
    return apiRequest<DataEnvelope<MemberRegistrationApplication>>(
      '/api/v1/member-registration-applications',
      { method: 'POST', body: JSON.stringify(body) },
    );
  },
  all: () => apiRequest<DataEnvelope<MemberRegistrationApplication[]>>(
    '/api/v1/member-registration-applications',
  ),
  approve: (id: string) => apiRequest<DataEnvelope<MemberRegistrationApplication>>(
    `/api/v1/member-registration-applications/${id}/approval`,
    { method: 'POST' },
  ),
  reject: (id: string) => apiRequest<DataEnvelope<MemberRegistrationApplication>>(
    `/api/v1/member-registration-applications/${id}/rejection`,
    { method: 'POST' },
  ),
};

export const accountApi = {
  list: (url = '/api/v1/accounts/?page_size=50') => apiRequest<ListEnvelope<Account>>(url),
  all: () => allPages<Account>('/api/v1/accounts/?page_size=100'),
  get: (id: string) => apiRequest<DataEnvelope<Account>>(`/api/v1/accounts/${id}`),
  create: (body: { mobile: string; password: string; role_codes: Array<'coach' | 'member'>; status?: 'active' | 'disabled' }) =>
    apiRequest<DataEnvelope<Account>>('/api/v1/accounts/', {
      method: 'POST', body: JSON.stringify({ status: 'active', ...body }),
    }),
};

export const courseApi = {
  list: (url = '/api/v1/courses?page_size=50') => apiRequest<ListEnvelope<Course>>(url),
  all: () => allPages<Course>('/api/v1/courses?page_size=100'),
  get: (id: string) => apiRequest<DataEnvelope<Course>>(`/api/v1/courses/${id}`),
  create: (body: Required<Pick<CourseWriteBody, 'title' | 'description' | 'practice_reminder' | 'coach_id' | 'member_id' | 'member_ids' | 'venue_id' | 'starts_at' | 'ends_at'>>) =>
    apiRequest<DataEnvelope<Course>>('/api/v1/courses', { method: 'POST', body: JSON.stringify(courseWritePayload(body)) }),
  update: (id: string, body: CourseWriteBody) =>
    apiRequest<DataEnvelope<Course>>(`/api/v1/courses/${id}`, { method: 'PATCH', body: JSON.stringify(courseWritePayload(body)) }),
  cancel: (id: string, cancellationReason = '') =>
    apiRequest<DataEnvelope<Course>>(`/api/v1/courses/${id}/cancellation`, {
      method: 'POST', body: JSON.stringify({ cancellation_reason: cancellationReason }),
    }),
  media: (id: string) => apiRequest<DataEnvelope<CourseMedia[]>>(`/api/v1/courses/${id}/media`),
  uploadMedia: (id: string, file: File) => {
    const body = new FormData();
    body.append('file', file);
    return apiRequest<DataEnvelope<CourseMedia>>(`/api/v1/courses/${id}/media`, {
      method: 'POST', body,
    });
  },
  deleteMedia: (courseId: string, mediaId: string) =>
    apiRequest<void>(`/api/v1/courses/${courseId}/media/${mediaId}`, { method: 'DELETE' }),
};

export const peopleApi = {
  members: (url = '/api/v1/members?page_size=50') => apiRequest<ListEnvelope<Member>>(url),
  allMembers: () => allPages<Member>('/api/v1/members?page_size=100'),
  member: (id: string) => apiRequest<DataEnvelope<Member>>(`/api/v1/members/${id}`),
  createMember: (body: Pick<Member, 'name'> & Partial<Pick<Member, 'avatar' | 'contact' | 'training_goal' | 'current_condition' | 'precautions'>>) =>
    apiRequest<DataEnvelope<Member>>('/api/v1/members', { method: 'POST', body: JSON.stringify(body) }),
  updateMember: (id: string, body: Pick<Member, 'name'> & Partial<Pick<Member, 'avatar' | 'contact'>>) =>
    apiRequest<DataEnvelope<Member>>(`/api/v1/members/${id}`, {
      method: 'PATCH', body: JSON.stringify(body),
    }),
  setMemberStatus: (id: string, status: 'active' | 'disabled') =>
    apiRequest<DataEnvelope<Member>>(`/api/v1/members/${id}`, {
      method: 'PATCH', body: JSON.stringify({ status }),
    }),
  deleteMember: (id: string) =>
    apiRequest<void>(`/api/v1/members/${id}`, { method: 'DELETE' }),
  bindMemberAccount: (id: string, accountId: string | null) =>
    apiRequest<DataEnvelope<Member>>(`/api/v1/members/${id}`, {
      method: 'PATCH', body: JSON.stringify({ account_id: accountId }),
    }),
  assignMemberCoach: (memberId: string, coachId: string) =>
    apiRequest<DataEnvelope<Member>>(`/api/v1/members/${memberId}/coach-assignment`, {
      method: 'PUT', body: JSON.stringify({ coach_id: coachId }),
    }),
  unassignMemberCoach: (memberId: string) =>
    apiRequest<void>(`/api/v1/members/${memberId}/coach-assignment`, { method: 'DELETE' }),
  coaches: (url = '/api/v1/coaches?page_size=50') => apiRequest<ListEnvelope<Coach>>(url),
  allCoaches: () => allPages<Coach>('/api/v1/coaches?page_size=100'),
  coach: (id: string) => apiRequest<DataEnvelope<Coach>>(`/api/v1/coaches/${id}`),
  createCoach: (body: Pick<Coach, 'name'> & Partial<Pick<Coach, 'avatar' | 'contact' | 'bio'>> & { mobile: string; password: string }) =>
    apiRequest<DataEnvelope<Coach>>('/api/v1/coaches', { method: 'POST', body: JSON.stringify(body) }),
  updateCoach: (id: string, body: Pick<Coach, 'name'> & Partial<Pick<Coach, 'avatar' | 'contact' | 'bio'>>) =>
    apiRequest<DataEnvelope<Coach>>(`/api/v1/coaches/${id}`, {
      method: 'PATCH', body: JSON.stringify(body),
    }),
  setCoachStatus: (id: string, status: 'active' | 'disabled') =>
    apiRequest<DataEnvelope<Coach>>(`/api/v1/coaches/${id}`, {
      method: 'PATCH', body: JSON.stringify({ status }),
    }),
  resetCoachPassword: (id: string, password: string) =>
    apiRequest<void>(`/api/v1/coaches/${id}/credentials`, {
      method: 'PATCH', body: JSON.stringify({ password }),
    }),
  deleteCoach: (id: string) =>
    apiRequest<void>(`/api/v1/coaches/${id}`, { method: 'DELETE' }),
  bindCoachAccount: (id: string, accountId: string | null) =>
    apiRequest<DataEnvelope<Coach>>(`/api/v1/coaches/${id}`, {
      method: 'PATCH', body: JSON.stringify({ account_id: accountId }),
    }),
  plan: (memberId: string) => apiRequest<DataEnvelope<TrainingPlan>>(`/api/v1/members/${memberId}/training-plan`),
  savePlan: (memberId: string, content: string) => apiRequest<DataEnvelope<TrainingPlan>>(`/api/v1/members/${memberId}/training-plan`, {
    method: 'PUT', body: JSON.stringify({ content }),
  }),
};

export const recordApi = {
  list: (url = '/api/v1/training-records?page_size=50') => apiRequest<ListEnvelope<TrainingRecord>>(url),
  all: () => allPages<TrainingRecord>('/api/v1/training-records?page_size=100'),
  get: (id: string) => apiRequest<DataEnvelope<TrainingRecord>>(`/api/v1/training-records/${id}`),
  forCourse: (courseId: string) => apiRequest<DataEnvelope<TrainingRecord>>(`/api/v1/courses/${courseId}/training-record`),
  forCourseMember: (courseId: string, memberId: string) =>
    apiRequest<DataEnvelope<TrainingRecord>>(
      `/api/v1/courses/${courseId}/members/${memberId}/training-record`,
    ),
  create: (courseId: string, body: Partial<TrainingRecord>) => apiRequest<DataEnvelope<TrainingRecord>>(`/api/v1/courses/${courseId}/training-record`, {
    method: 'POST', body: JSON.stringify(body),
  }),
  createForMember: (courseId: string, memberId: string, body: Partial<TrainingRecord>) =>
    apiRequest<DataEnvelope<TrainingRecord>>(
      `/api/v1/courses/${courseId}/members/${memberId}/training-record`,
      { method: 'POST', body: JSON.stringify(body) },
    ),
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
  all: () => allPages<Venue>('/api/v1/venues?page_size=100'),
  get: (id: string) => apiRequest<DataEnvelope<Venue>>(`/api/v1/venues/${id}`),
  create: (body: Pick<Venue, 'name' | 'address'> & Partial<Pick<Venue, 'image' | 'location_info' | 'contact'>>) =>
    apiRequest<DataEnvelope<Venue>>('/api/v1/venues', { method: 'POST', body: JSON.stringify(body) }),
  update: (id: string, body: Partial<Pick<Venue, 'name' | 'image' | 'address' | 'location_info' | 'contact'>>) =>
    apiRequest<DataEnvelope<Venue>>(`/api/v1/venues/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
};
