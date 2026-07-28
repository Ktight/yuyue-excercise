import type { UserRole } from '@/generated/enums';

export type AdminCapability =
  | 'platform-users'
  | 'companies'
  | 'company-profile'
  | 'stores'
  | 'store-profile'
  | 'students'
  | 'course-templates'
  | 'schedules'
  | 'bookings'
  | 'attendance'
  | 'class-templates'
  | 'class-records'
  | 'training-plans'
  | 'reports'
  | 'analytics'
  | 'reminders';

const ADMIN_CAPABILITIES: Readonly<
  Record<
    Extract<UserRole, 'super_admin' | 'company_admin' | 'store_manager'>,
    readonly AdminCapability[]
  >
> = {
  super_admin: ['platform-users', 'companies', 'stores', 'analytics', 'reminders'],
  company_admin: [
    'company-profile',
    'platform-users',
    'stores',
    'course-templates',
    'schedules',
    'bookings',
    'attendance',
    'class-templates',
    'class-records',
    'training-plans',
    'reports',
    'analytics',
    'reminders',
  ],
  store_manager: [
    'store-profile',
    'students',
    'course-templates',
    'schedules',
    'bookings',
    'attendance',
    'class-templates',
    'class-records',
    'training-plans',
    'reports',
    'analytics',
    'reminders',
  ],
};

export function hasAdminCapability(
  role: UserRole | null | undefined,
  capability: AdminCapability,
): boolean {
  if (role !== 'super_admin' && role !== 'company_admin' && role !== 'store_manager') return false;
  return ADMIN_CAPABILITIES[role].includes(capability);
}
