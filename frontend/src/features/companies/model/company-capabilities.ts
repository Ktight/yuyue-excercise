import type { UserRole } from '@/features/auth';

export function canEditCompany(role: UserRole | null): boolean {
  return role === 'super_admin' || role === 'company_admin';
}

export function canDeleteCompany(role: UserRole | null): boolean {
  return role === 'super_admin';
}
