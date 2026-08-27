export type Role = 'owner' | 'coach' | 'member';
export type EntityStatus = 'active' | 'disabled';

export interface Identity {
  account: { id: string; login: string };
  roles: Role[];
  coach_profile_id: string | null;
  member_profile_id: string | null;
}

export interface Account {
  id: string;
  mobile: string;
  status: EntityStatus;
  roles: Role[];
  coach_profile_id: string | null;
  member_profile_id: string | null;
}

export interface MemberRegistrationApplication {
  id: string;
  name: string;
  mobile: string;
  status: 'pending' | 'approved' | 'rejected';
  created_at: string;
  reviewed_at: string | null;
  created_member_id: string | null;
}

export interface Course {
  id: string;
  coach_id: string;
  coach_name: string;
  member_id: string;
  member_name: string;
  member_ids: string[];
  member_names: string[];
  venue_id: string;
  venue_name: string;
  title: string;
  description: string;
  practice_reminder: string;
  starts_at: string;
  ends_at: string;
  schedule_status: 'scheduled' | 'cancelled';
  display_status: 'scheduled' | 'in_progress' | 'finished' | 'cancelled';
  cancelled_at: string | null;
  cancelled_by_id: string | null;
  cancellation_reason: string;
  created_at: string;
  updated_at: string;
}

export interface CourseMedia {
  id: string;
  course_id: string;
  media_type: 'image' | 'video';
  access_url: string;
  expires_at: string;
  original_filename: string;
  file_size: number;
  uploaded_by_id: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface Member {
  id: string;
  account_id: string | null;
  current_coach_id: string | null;
  name: string;
  avatar: string;
  contact: string;
  training_goal: string;
  current_condition: string;
  precautions: string;
  status: EntityStatus;
}

export interface Coach {
  id: string;
  account_id: string | null;
  name: string;
  avatar: string;
  contact: string;
  bio: string;
  status: EntityStatus;
}

export interface TrainingPlan {
  id: string;
  member_id: string;
  content: string;
  created_at: string;
  updated_at: string;
}

export interface TrainingMedia {
  id: string;
  media_type: 'image' | 'video';
  access_url: string;
  expires_at: string;
  original_filename: string;
  file_size: number;
  uploaded_by_id: string;
  uploaded_at: string;
  updated_at: string;
  sort_order: number;
}

export interface TrainingRecord {
  id: string;
  course_id: string;
  coach_id: string;
  coach_name: string;
  member_id: string;
  member_name: string;
  venue_id: string;
  venue_name: string;
  starts_at: string;
  ends_at: string;
  schedule_status: 'scheduled' | 'cancelled';
  display_status: 'scheduled' | 'in_progress' | 'finished' | 'cancelled';
  action_teaching: string;
  exercise_rationale: string;
  diet_guidance: string;
  completion_notes: string;
  follow_up_advice: string;
  created_at: string;
  updated_at: string;
  media: TrainingMedia[];
}

export interface Venue {
  id: string;
  name: string;
  image: string;
  address: string;
  location_info: string;
  contact: string;
  status: EntityStatus;
}

export interface ListEnvelope<T> {
  data: T[];
  meta: { page_size: number };
  links: { next: string | null };
}

export interface DataEnvelope<T> { data: T }
