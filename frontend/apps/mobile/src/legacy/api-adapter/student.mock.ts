import type {
  MobileAttendance,
  MobileBooking,
  MobileSchedule,
  StudentClassRecordDetail,
  StudentFeedback,
  StudentMobileGateway,
  StudentMobileHome,
  StudentMobileProfile,
  StudentTrainingPlan,
} from './mobile.types';

function isoDate(offsetDays: number): string {
  const value = new Date();
  value.setHours(12, 0, 0, 0);
  value.setDate(value.getDate() + offsetDays);
  return value.toISOString().slice(0, 10);
}

function clone<T>(value: T): T {
  return structuredClone(value);
}

export function createMockStudentGateway(): StudentMobileGateway {
  const schedules: MobileSchedule[] = [
    {
      id: 1,
      date: isoDate(1),
      startTime: '19:00:00',
      endTime: '20:00:00',
      name: '肩颈理疗舒缓',
      trainerName: '张教练',
      roomName: '云水教室',
      capacity: 12,
      bookingsCount: 9,
      remainingCapacity: 3,
      status: 'published',
    },
    {
      id: 2,
      date: isoDate(2),
      startTime: '08:30:00',
      endTime: '09:30:00',
      name: '晨间流瑜伽',
      trainerName: '李教练',
      roomName: '晴光教室',
      capacity: 16,
      bookingsCount: 10,
      remainingCapacity: 6,
      status: 'published',
    },
    {
      id: 3,
      date: isoDate(-2),
      startTime: '18:30:00',
      endTime: '19:30:00',
      name: '哈他瑜伽基础',
      trainerName: '王教练',
      roomName: '云水教室',
      capacity: 14,
      bookingsCount: 6,
      remainingCapacity: 8,
      status: 'completed',
    },
  ];
  const firstSchedule = schedules[0];
  const thirdSchedule = schedules[2];
  if (!firstSchedule || !thirdSchedule) throw new Error('Student mock schedules are incomplete.');
  let bookings: MobileBooking[] = [
    { id: 101, scheduleId: 1, status: 'booked', schedule: firstSchedule },
    { id: 103, scheduleId: 3, status: 'booked', schedule: thirdSchedule },
  ];
  const record: StudentClassRecordDetail = {
    id: 801,
    classDate: isoDate(-2),
    theme: '肩颈理疗舒缓',
    trainerName: '张教练',
    sessionNumber: 8,
    completionRating: 5,
    improvementTags: ['肩颈放松', '呼吸稳定'],
    homework: '每天完成 10 分钟胸椎伸展。',
    hasFeedback: false,
    trainerNotes: '本节课肩颈活动度明显改善。',
    nextFocus: '继续巩固肩胛稳定与核心参与。',
    poses: [],
    media: [],
  };
  const plans: StudentTrainingPlan[] = [
    {
      id: 1,
      title: '肩颈舒缓与核心稳定',
      trainerName: '张教练',
      status: 'active',
      startDate: isoDate(-14),
      endDate: isoDate(70),
      completedSessionsCount: 4,
      progressPercentage: 33,
      goalDescription: '改善久坐不适并建立稳定练习习惯。',
      focusTags: ['肩颈', '呼吸', '核心'],
    },
  ];
  let attendances: MobileAttendance[] = [
    {
      id: 501,
      scheduleId: 1,
      studentUserId: 4,
      studentName: '李学员',
      status: 'absent',
      checkInTime: null,
    },
  ];
  let feedback: StudentFeedback | null = null;

  const home: StudentMobileHome = {
    generatedAt: new Date().toISOString(),
    studentName: '李学员',
    nextClass: firstSchedule,
    completedSessions: 12,
    attendanceRate: 92,
    currentStreakDays: 3,
    activePlanCount: 1,
  };
  const profile: StudentMobileProfile = {
    name: '李学员',
    phone: '13800000004',
    avatarUrl: null,
    storeName: '瑜悦练·朝阳店',
    trainerName: '张教练',
    joinedAt: isoDate(-180),
    trainingGoals: ['肩颈舒缓', '核心稳定'],
    membership: {
      typeLabel: '私教会员',
      status: 'active',
      expiresAt: isoDate(90),
      remainingSessions: 18,
    },
  };

  return {
    async fetchHome() {
      return clone(home);
    },
    async fetchProfile() {
      return clone(profile);
    },
    async fetchSchedules() {
      return clone(schedules.filter((item) => item.status === 'published'));
    },
    async fetchBookings() {
      return clone(bookings);
    },
    async bookSchedule(scheduleId) {
      const schedule = schedules.find((item) => item.id === scheduleId);
      if (!schedule) throw new Error('课程不存在');
      const booking = { id: 100 + scheduleId, scheduleId, status: 'booked' as const, schedule };
      bookings = [...bookings.filter((item) => item.scheduleId !== scheduleId), booking];
      return clone(booking);
    },
    async cancelBooking(bookingId) {
      const booking = bookings.find((item) => item.id === bookingId);
      if (!booking) throw new Error('预约不存在');
      const cancelled = { ...booking, status: 'cancelled' as const };
      bookings = bookings.map((item) => (item.id === bookingId ? cancelled : item));
      return clone(cancelled);
    },
    async fetchClassRecords() {
      return [clone(record)];
    },
    async fetchClassRecord(recordId) {
      if (recordId !== record.id) throw new Error('课堂记录不存在');
      return clone({ ...record, hasFeedback: feedback !== null });
    },
    async fetchTrainingPlans() {
      return clone(plans);
    },
    async fetchAttendances() {
      return clone(attendances);
    },
    async checkInAttendance(attendanceId) {
      const current = attendances.find((item) => item.id === attendanceId);
      if (!current) throw new Error('签到记录不存在');
      const updated = {
        ...current,
        status: 'present' as const,
        checkInTime: new Date().toISOString(),
      };
      attendances = attendances.map((item) => (item.id === attendanceId ? updated : item));
      return clone(updated);
    },
    async fetchClassRecordFeedback(classRecordId) {
      return feedback?.classRecordId === classRecordId ? clone(feedback) : null;
    },
    async createClassRecordFeedback(input) {
      feedback = { id: 1, ...input, createdAt: new Date().toISOString() };
      return clone(feedback);
    },
  };
}
