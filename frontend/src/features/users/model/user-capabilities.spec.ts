import { describe, expect, it } from 'vitest';
import {
  canResetUserPassword,
  getCreatableUserRoles,
  getEditableUserRoles,
} from './user-capabilities';

describe('user capabilities', () => {
  it('matches company administrator backend restrictions', () => {
    expect(getCreatableUserRoles('company_admin')).toEqual(['store_manager', 'trainer']);
    expect(getEditableUserRoles('company_admin', 'trainer')).toEqual(['store_manager', 'trainer']);
    expect(getEditableUserRoles('company_admin', 'student')).toEqual([]);
    expect(canResetUserPassword('company_admin', 'trainer')).toBe(true);
    expect(canResetUserPassword('company_admin', 'company_admin')).toBe(false);
  });

  it('prevents unsupported tenant-user creation by a company-less super administrator', () => {
    expect(getCreatableUserRoles('super_admin')).toEqual(['super_admin']);
    expect(getEditableUserRoles('super_admin', 'student')).toEqual(['student']);
    expect(getEditableUserRoles('super_admin', 'trainer')).toEqual(['store_manager', 'trainer']);
    expect(canResetUserPassword('super_admin', 'student')).toBe(true);
  });
});
