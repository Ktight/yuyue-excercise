export interface CourseMediaItem {
  src: string;
  alt: string;
  caption?: string;
  kind?: 'image' | 'video';
}

export interface StudentCourse {
  id: number;
  sourceId?: string;
  scheduleState: 'upcoming' | 'completed' | 'cancelled';
  day: string;
  weekday: string;
  date: string;
  name: string;
  category: string;
  level: string;
  time: string;
  duration: number;
  coach: string;
  room: string;
  remaining: number;
  capacity: number;
  summary: string;
  description: string;
  practiceReminder: string;
  mediaItems: CourseMediaItem[];
}

export interface TrainingRecord {
  id: number;
  date: string;
  createdAt: string;
  name: string;
  source: string;
  duration: number;
  mediaKinds: Array<'image' | 'video'>;
  note: string;
  feedback: string;
  suggestion: string;
}
