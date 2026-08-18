export interface CourseMediaItem {
  src: string;
  alt: string;
  caption?: string;
  kind?: 'image' | 'video';
}

export interface TrainerCourse {
  id: number;
  sourceId?: string;
  date: string;
  time: string;
  endTime: string;
  name: string;
  room: string;
  duration: number;
  booked: number;
  capacity: number;
  studentIds: number[];
  studentNames: string[];
  state: string;
  stateTone: 'upcoming' | 'attention';
  focus: string;
  note: string;
  mediaItems: CourseMediaItem[];
  recordEligible: boolean;
}

export interface TrainerStudentAccount {
  id: string;
  name: string;
  phone: string;
  avatarUrl: string;
}

export interface TrainerStudent {
  id: number;
  account: TrainerStudentAccount;
  age: number;
  goal: string;
  days: number;
  tone: 'green' | 'amber' | 'red';
  needsAttention: boolean;
  gender?: 'male' | 'female';
  birthDate?: string | null;
  membershipType?: string;
  membershipExpiresOn?: string;
  recentAssessment?: {
    assessedAt: string;
    flexibilityScore: number | null;
    coreStrengthScore: number | null;
    shoulder: string;
    spine: string;
    pelvis: string;
  } | null;
}

export interface TrainerRecord {
  id: number;
  courseId: number;
  studentId?: number;
  name: string;
  date: string;
  time: string;
  room: string;
  students: number;
  status: string;
  tone: 'pending' | 'done';
  completion?: string;
  intensity?: string;
  performance?: string;
  suggestion?: string;
  theme?: string;
  homework?: string;
  dietGuidance?: string;
  completionRating?: number | null;
  improvementTags?: string[];
  nextFocus?: string;
}
