import { USER_ROLES, type UserRole } from '@/features/auth';

const COMPANY_ADMIN_MANAGED_ROLES: readonly UserRole[] = ['store_manager', 'trainer'];

export function getCreatableUserRoles(actorRole: UserRole | null): readonly UserRole[] {
  if (actorRole === 'company_admin') return COMPANY_ADMIN_MANAGED_ROLES;
  if (actorRole === 'super_admin') return ['super_admin'];
  return [];
}

export function getEditableUserRoles(
  actorRole: UserRole | null,
  targetRole: UserRole,
): readonly UserRole[] {
  if (actorRole === 'company_admin') {
    return COMPANY_ADMIN_MANAGED_ROLES.includes(targetRole) ? COMPANY_ADMIN_MANAGED_ROLES : [];
  }
  if (actorRole === 'super_admin') {
    return COMPANY_ADMIN_MANAGED_ROLES.includes(targetRole)
      ? COMPANY_ADMIN_MANAGED_ROLES
      : USER_ROLES.filter((role) => role === targetRole);
  }
  return [];
}

export function canEditUser(actorRole: UserRole | null, targetRole: UserRole): boolean {
  return getEditableUserRoles(actorRole, targetRole).length > 0;
}

export function canResetUserPassword(actorRole: UserRole | null, targetRole: UserRole): boolean {
  if (actorRole === 'super_admin') return true;
  return actorRole === 'company_admin' && COMPANY_ADMIN_MANAGED_ROLES.includes(targetRole);
}
