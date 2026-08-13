export interface TrainerProfileCard {
  nickname: string;
  bio: string;
  city: string;
  avatarUrl: string;
  coverUrl: string;
  studentCount: number;
  courseCount: number;
  praiseCount: number;
  showAchievements: boolean;
  showData: boolean;
}

export type TrainerProfilePage =
  'overview' | 'public' | 'edit' | 'teaching' | 'courses' | 'professional' | 'settings';

export const TRAINER_PROFILE_STORAGE_KEY = 'yuyuelian.trainer.profile-card.v1';
