export const UserRole = {
  SUPER_ADMIN: 'super_admin',
  COMPANY_ADMIN: 'company_admin',
  STORE_MANAGER: 'store_manager',
  TRAINER: 'trainer',
  STUDENT: 'student',
} as const

export const MemberCardType = {
  COUNT: 'count', MONTH: 'month', QUARTER: 'quarter', YEAR: 'year', STORED_VALUE: 'stored_value',
} as const

export const CourseCategory = {
  PRIVATE: 'private', SMALL_GROUP: 'small_group', GROUP: 'group',
} as const

export const AttendanceStatus = {
  PRESENT: 'present', LATE: 'late', ABSENT: 'absent', LEAVE: 'leave',
} as const

export const ClassRecordStatus = { DRAFT: 'draft', COMPLETED: 'completed' } as const
