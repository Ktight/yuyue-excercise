export interface StudentProfileCard {
  nickname: string;
  bio: string;
  city: string;
  avatarUrl: string;
  coverUrl: string;
  followingCount: number;
  followerCount: number;
  encouragementCount: number;
  showAchievements: boolean;
  showData: boolean;
}

export type StudentProfilePage =
  'overview' | 'public' | 'edit' | 'activity' | 'courses' | 'membership' | 'settings';

export const STUDENT_PROFILE_STORAGE_KEY = 'yuyuelian.student.profile-card.v1';
