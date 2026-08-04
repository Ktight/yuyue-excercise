import { attendanceAdapter } from '@/backend-adapters';
export const fetchAttendances = attendanceAdapter.fetchAttendances;
export const fetchAttendance = attendanceAdapter.fetchAttendance;
export const checkInAttendance = attendanceAdapter.checkInAttendance;
export const confirmAttendance = attendanceAdapter.confirmAttendance;
export const fetchAttendanceStats = attendanceAdapter.fetchAttendanceStats;
