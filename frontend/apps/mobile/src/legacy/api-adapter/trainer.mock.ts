import type {
  MobileAttendance,
  MobileSchedule,
  TrainerClassRecord,
  TrainerMobileGateway,
  TrainerMobileStudent,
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

export function createMockTrainerGateway(): TrainerMobileGateway {
  const schedules: MobileSchedule[] = [
    {
      id: 1,
      date: isoDate(0),
      startTime: '09:30:00',
      endTime: '10:30:00',
      name: '哈他瑜伽基础',
      trainerName: '张教练',
      roomName: '云水教室',
      capacity: 12,
      bookingsCount: 3,
      remainingCapacity: 9,
      status: 'published',
    },
    {
      id: 2,
      date: isoDate(1),
      startTime: '14:00:00',
      endTime: '15:00:00',
      name: '肩颈理疗舒缓',
      trainerName: '张教练',
      roomName: '私教室 A',
      capacity: 1,
      bookingsCount: 1,
      remainingCapacity: 0,
      status: 'published',
    },
  ];
  const students: TrainerMobileStudent[] = [
    {
      id: 1,
      userId: 4,
      name: '陈语桐',
      phone: '13812345678',
      avatarUrl: null,
      gender: 'female',
      birthDate: '1998-03-12',
      trainingGoal: '核心稳定·肩颈舒展',
      membershipType: '私教会员',
      membershipExpiresOn: isoDate(18),
      membershipActive: true,
      status: 'active',
      recentAssessment: null,
    },
    {
      id: 2,
      userId: 6,
      name: '李沐阳',
      phone: '13812345681',
      avatarUrl: null,
      gender: 'male',
      birthDate: '1996-06-08',
      trainingGoal: '髋部打开·后弯安全',
      membershipType: '私教会员',
      membershipExpiresOn: isoDate(32),
      membershipActive: true,
      status: 'active',
      recentAssessment: null,
    },
  ];
  let records: TrainerClassRecord[] = [
    {
      id: 1,
      scheduleId: 1,
      studentId: 1,
      studentName: '陈语桐',
      classDate: isoDate(0),
      theme: '哈他瑜伽基础',
      trainerNotes: '',
      homework: '',
      dietGuidance: '',
      completionRating: null,
      improvementTags: [],
      nextFocus: '',
      status: 'draft',
      media: [],
    },
  ];
  let attendances: MobileAttendance[] = [];
  let nextRecordId = 20;
  let nextMediaId = 100;

  function requireRecord(recordId: number): TrainerClassRecord {
    const value = records.find((item) => item.id === recordId);
    if (!value) throw new Error('课堂记录不存在');
    return value;
  }

  return {
    async fetchSchedules() {
      return clone(schedules);
    },
    async fetchStudents() {
      return clone(students);
    },
    async fetchClassRecords() {
      return clone(records);
    },
    async createClassRecordForMember(scheduleId, memberId, theme) {
      const existing = records.find(
        (item) => item.scheduleId === scheduleId && item.studentId === memberId,
      );
      if (existing) return clone(existing);
      const student = students.find((item) => item.id === memberId);
      const created = {
        id: nextRecordId++,
        scheduleId,
        studentId: memberId,
        studentName: student?.name ?? `会员 #${memberId}`,
        classDate: isoDate(0),
        theme,
        trainerNotes: '',
        homework: '',
        dietGuidance: '',
        completionRating: null,
        improvementTags: [],
        nextFocus: '',
        status: 'draft' as const,
        media: [],
      };
      records = [created, ...records];
      return clone(created);
    },
    async updateClassRecord(recordId, input) {
      const current = requireRecord(recordId);
      const updated = { ...current, ...input };
      records = records.map((item) => (item.id === recordId ? updated : item));
      return clone(updated);
    },
    async completeClassRecord(recordId) {
      const current = requireRecord(recordId);
      const updated = { ...current, status: 'completed' as const };
      records = records.map((item) => (item.id === recordId ? updated : item));
      return clone(updated);
    },
    async uploadClassMediaFile(file) {
      return {
        fileUrl: `mock-upload://${encodeURIComponent(file.name)}`,
        thumbnailUrl: `mock-upload://${encodeURIComponent(file.name)}`,
      };
    },
    async createClassMedia(recordId, input) {
      const current = requireRecord(recordId);
      const media = {
        id: nextMediaId++,
        type: input.type,
        url: input.fileUrl,
        thumbnailUrl: input.thumbnailUrl,
        caption: input.caption,
      };
      records = records.map((item) =>
        item.id === recordId ? { ...current, media: [...current.media, media] } : item,
      );
      return clone(media);
    },
    async deleteClassMedia(recordId, mediaId) {
      const current = requireRecord(recordId);
      records = records.map((item) =>
        item.id === recordId
          ? { ...current, media: current.media.filter((media) => media.id !== mediaId) }
          : item,
      );
    },
    async autoCreateAttendances(scheduleId) {
      if (attendances.some((item) => item.scheduleId === scheduleId)) return 0;
      const created = students.map((student, index) => ({
        id: scheduleId * 100 + index,
        scheduleId,
        studentUserId: student.id,
        studentName: student.name,
        status: 'absent' as const,
        checkInTime: null,
      }));
      attendances = [...attendances, ...created];
      return created.length;
    },
    async fetchAttendances(scheduleId) {
      return clone(
        scheduleId === undefined
          ? attendances
          : attendances.filter((item) => item.scheduleId === scheduleId),
      );
    },
    async checkInAttendance(attendanceId) {
      const current = attendances.find((item) => item.id === attendanceId);
      if (!current) throw new Error('考勤记录不存在');
      const updated = {
        ...current,
        status: 'present' as const,
        checkInTime: new Date().toISOString(),
      };
      attendances = attendances.map((item) => (item.id === attendanceId ? updated : item));
      return clone(updated);
    },
    async markAttendanceLeave(attendanceId) {
      const current = attendances.find((item) => item.id === attendanceId);
      if (!current) throw new Error('考勤记录不存在');
      const updated = { ...current, status: 'leave' as const, checkInTime: null };
      attendances = attendances.map((item) => (item.id === attendanceId ? updated : item));
      return clone(updated);
    },
  };
}
