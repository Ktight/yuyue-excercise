import type { UserRole } from '@/api/modules/auth'

export type PageMaturity = 'live' | 'partial' | 'target' | 'legacy' | 'visual'

export interface PageDefinition {
  id: string
  path: string
  title: string
  maturity: PageMaturity
  roles: UserRole[]
  depth?: number
  alias?: string | string[]
}

const managers: UserRole[] = ['super_admin', 'company_admin', 'store_manager']
const allRoles: UserRole[] = [...managers, 'trainer', 'student']

export const commonPages: PageDefinition[] = [
  { id: 'G01', path: '/splash', title: '启动', maturity: 'visual', roles: allRoles, depth: 0 },
  { id: 'G02', path: '/login', title: '登录', maturity: 'live', roles: allRoles, depth: 0 },
  { id: 'G03', path: '/register/:registrationSlug', title: '学员注册申请', maturity: 'live', roles: allRoles, depth: 1 },
  { id: 'G04', path: '/register/result/:applicationId', title: '注册申请结果', maturity: 'live', roles: allRoles, depth: 2 },
  { id: 'G05', path: '/profile', title: '我的资料', maturity: 'live', roles: allRoles, depth: 1 },
  { id: 'G06', path: '/security', title: '账号安全', maturity: 'live', roles: allRoles, depth: 1 },
  { id: 'G07', path: '/alerts', title: '提醒中心', maturity: 'live', roles: allRoles, depth: 1 },
]

export const adminPages: PageDefinition[] = [
  { id: 'ADM01', path: '/admin/home', title: '管理工作台', maturity: 'live', roles: managers },
  { id: 'ADM02', path: '/admin/organizations', alias: '/admin/companies', title: '公司列表', maturity: 'live', roles: ['super_admin'] },
  { id: 'ADM03', path: '/admin/organizations/:companyId', title: '公司详情', maturity: 'live', roles: ['super_admin', 'company_admin'], depth: 2 },
  { id: 'ADM04', path: '/admin/organizations/:companyId?/edit', title: '公司编辑', maturity: 'live', roles: ['super_admin'], depth: 3 },
  { id: 'ADM05', path: '/admin/stores', title: '门店列表', maturity: 'live', roles: ['super_admin', 'company_admin'] },
  { id: 'ADM06', path: '/admin/stores/:id', title: '门店详情', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM07', path: '/admin/stores/:id?/edit', title: '门店编辑', maturity: 'live', roles: ['super_admin', 'company_admin'], depth: 3 },
  { id: 'ADM08', path: '/admin/rooms', title: '教室列表', maturity: 'live', roles: managers },
  { id: 'ADM09', path: '/admin/rooms/:id', title: '教室详情', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM10', path: '/admin/rooms/:id?/edit', title: '教室编辑', maturity: 'live', roles: managers, depth: 3 },
  { id: 'ADM11', path: '/admin/users', title: '账号列表', maturity: 'live', roles: managers },
  { id: 'ADM12', path: '/admin/users/:id', title: '账号详情', maturity: 'target', roles: managers, depth: 2 },
  { id: 'ADM13', path: '/admin/users/:id?/edit', title: '账号创建与编辑', maturity: 'partial', roles: managers, depth: 3 },
  { id: 'ADM14', path: '/admin/registration-applications', title: '注册申请列表', maturity: 'live', roles: managers },
  { id: 'ADM15', path: '/admin/registration-applications/:id', title: '注册申请审核', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM16', path: '/admin/trainers', title: '训练师列表', maturity: 'target', roles: managers },
  { id: 'ADM17', path: '/admin/trainers/:id', title: '训练师详情', maturity: 'target', roles: managers, depth: 2 },
  { id: 'ADM18', path: '/admin/students', title: '学员列表', maturity: 'live', roles: managers },
  { id: 'ADM19', path: '/admin/students/:id', title: '学员详情', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM20', path: '/admin/students/:id/assessments', title: '体测列表', maturity: 'live', roles: managers, depth: 3 },
  { id: 'ADM21', path: '/admin/students/:id/assessments/new', title: '体测编辑', maturity: 'live', roles: ['company_admin'], depth: 4 },
  { id: 'ADM22', path: '/admin/students/:id/membership', title: '会员权益编辑', maturity: 'live', roles: managers, depth: 3 },
  { id: 'ADM23', path: '/admin/course-templates', alias: '/admin/courses', title: '课程模板列表', maturity: 'live', roles: managers },
  { id: 'ADM24', path: '/admin/course-templates/:id', title: '课程模板详情', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM25', path: '/admin/course-templates/:id?/edit', title: '课程模板编辑', maturity: 'live', roles: ['super_admin', 'company_admin'], depth: 3 },
  { id: 'ADM26', path: '/admin/schedules', title: '排课日历', maturity: 'live', roles: managers },
  { id: 'ADM27', path: '/admin/schedules/:id', title: '场次详情', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM28', path: '/admin/schedules/:id?/edit', title: '单次排课编辑', maturity: 'live', roles: managers, depth: 3 },
  { id: 'ADM29', path: '/admin/schedules/recurring/new', title: '周期排课编辑', maturity: 'live', roles: managers, depth: 3 },
  { id: 'ADM30', path: '/admin/bookings', title: '预约管理', maturity: 'live', roles: managers },
  { id: 'ADM31', path: '/admin/attendance', title: '签到管理', maturity: 'target', roles: managers },
  { id: 'ADM32', path: '/admin/training-plans', title: '训练规划查看', maturity: 'live', roles: managers },
  { id: 'ADM33', path: '/admin/class-records', title: '课时档案列表', maturity: 'live', roles: managers },
  { id: 'ADM34', path: '/admin/class-records/:id', title: '课时档案详情', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM35', path: '/admin/class-templates', title: '公司共享课时模板列表', maturity: 'live', roles: managers },
  { id: 'ADM36', path: '/admin/class-templates/:id?/edit', title: '公司共享课时模板编辑', maturity: 'live', roles: ['super_admin', 'company_admin'], depth: 2 },
  { id: 'ADM37', path: '/admin/feedback', title: '学员反馈列表', maturity: 'live', roles: managers },
  { id: 'ADM38', path: '/admin/feedback/:id', title: '学员反馈详情', maturity: 'live', roles: managers, depth: 2 },
  { id: 'ADM39', path: '/admin/reports', title: '阶段报告列表', maturity: 'live', roles: managers },
  { id: 'ADM40', path: '/admin/reports/:id', title: '阶段报告详情', maturity: 'live', roles: managers, depth: 2 },
]

export const trainerPages: PageDefinition[] = [
  { id: 'T01', path: '/trainer/home', title: '教练工作台', maturity: 'live', roles: ['trainer'] },
  { id: 'T02', path: '/trainer/schedule', alias: '/trainer/courses', title: '我的课表', maturity: 'live', roles: ['trainer'] },
  { id: 'T03', path: '/trainer/schedule/:id', title: '授课场次详情', maturity: 'live', roles: ['trainer'], depth: 2 },
  { id: 'T04', path: '/trainer/schedule/:id/attendance', title: '点名签到', maturity: 'live', roles: ['trainer'], depth: 3 },
  { id: 'T05', path: '/trainer/students', title: '负责学员列表', maturity: 'live', roles: ['trainer'] },
  { id: 'T06', path: '/trainer/students/:id', title: '学员详情', maturity: 'live', roles: ['trainer'], depth: 2 },
  { id: 'T07', path: '/trainer/students/:id/assessments', title: '体测历史', maturity: 'live', roles: ['trainer'], depth: 3 },
  { id: 'T08', path: '/trainer/students/:id/assessments/new', title: '体测编辑', maturity: 'live', roles: ['trainer'], depth: 4 },
  { id: 'T09', path: '/trainer/students/:id/training-plans', title: '训练规划详情', maturity: 'live', roles: ['trainer'], depth: 3 },
  { id: 'T10', path: '/trainer/students/:id/training-plans/:planId?/edit', title: '训练规划编辑', maturity: 'live', roles: ['trainer'], depth: 4 },
  { id: 'T11', path: '/trainer/records', title: '课时档案列表', maturity: 'live', roles: ['trainer'] },
  { id: 'T12', path: '/trainer/records/:id/edit', title: '课时档案编辑', maturity: 'live', roles: ['trainer'], depth: 2 },
  { id: 'T13', path: '/trainer/records/:id', title: '课时档案详情', maturity: 'live', roles: ['trainer'], depth: 2 },
  { id: 'T14', path: '/trainer/class-templates', title: '个人课时模板列表', maturity: 'live', roles: ['trainer'] },
  { id: 'T15', path: '/trainer/class-templates/:id?/edit', title: '个人课时模板编辑', maturity: 'live', roles: ['trainer'], depth: 2 },
  { id: 'T16', path: '/trainer/feedback', title: '学员反馈收件箱', maturity: 'live', roles: ['trainer'] },
  { id: 'T17', path: '/trainer/reports', title: '阶段报告列表', maturity: 'live', roles: ['trainer'] },
  { id: 'T18', path: '/trainer/reports/new', title: '阶段报告编辑与预览', maturity: 'live', roles: ['trainer'], depth: 2 },
  { id: 'T19', path: '/trainer/reports/:id', title: '阶段报告详情与发布', maturity: 'live', roles: ['trainer'], depth: 2 },
  { id: 'T20', path: '/trainer/data', title: '个人教学数据', maturity: 'live', roles: ['trainer'] },
]

export const studentPages: PageDefinition[] = [
  { id: 'S01', path: '/student/home', title: '学员首页', maturity: 'live', roles: ['student'] },
  { id: 'S02', path: '/student/courses', title: '可预约场次', maturity: 'live', roles: ['student'] },
  { id: 'S03', path: '/student/courses/:id', title: '场次详情', maturity: 'live', roles: ['student'], depth: 2 },
  { id: 'S04', path: '/student/bookings', alias: '/student/schedule', title: '我的预约', maturity: 'live', roles: ['student'] },
  { id: 'S05', path: '/student/bookings/:id/check-in', title: '自助签到', maturity: 'live', roles: ['student'], depth: 2 },
  { id: 'S06', path: '/student/records', title: '课时档案列表', maturity: 'live', roles: ['student'] },
  { id: 'S07', path: '/student/records/:id', alias: '/student/schedule/:id/feedback', title: '课时档案详情与反馈', maturity: 'live', roles: ['student'], depth: 2 },
  { id: 'S08', path: '/student/training-plans', title: '训练规划详情', maturity: 'live', roles: ['student'] },
  { id: 'S09', path: '/student/assessments', title: '身体评估历史', maturity: 'live', roles: ['student'] },
  { id: 'S10', path: '/student/reports', title: '阶段报告列表', maturity: 'live', roles: ['student'] },
  { id: 'S11', path: '/student/reports/:id', title: '阶段报告详情', maturity: 'live', roles: ['student'], depth: 2 },
  { id: 'S12', path: '/student/data', title: '个人训练数据', maturity: 'live', roles: ['student'] },
  { id: 'S13', path: '/student/membership', title: '会员权益', maturity: 'live', roles: ['student'] },
]

export const allPageDefinitions = [...commonPages, ...adminPages, ...trainerPages, ...studentPages]

if (allPageDefinitions.length !== 80) throw new Error(`Expected 80 page definitions, received ${allPageDefinitions.length}`)
