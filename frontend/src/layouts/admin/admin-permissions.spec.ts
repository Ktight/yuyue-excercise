import { describe, expect, it } from 'vitest';
import { hasAdminCapability } from './admin-permissions';

describe('admin capabilities', () => {
  it('keeps platform governance separate from tenant operations', () => {
    expect(hasAdminCapability('super_admin', 'companies')).toBe(true);
    expect(hasAdminCapability('super_admin', 'schedules')).toBe(false);
  });

  it('limits company administrators to their company workspace', () => {
    expect(hasAdminCapability('company_admin', 'company-profile')).toBe(true);
    expect(hasAdminCapability('company_admin', 'companies')).toBe(false);
    expect(hasAdminCapability('company_admin', 'stores')).toBe(true);
  });

  it('gives store managers store operations without organization governance', () => {
    expect(hasAdminCapability('store_manager', 'store-profile')).toBe(true);
    expect(hasAdminCapability('store_manager', 'students')).toBe(true);
    expect(hasAdminCapability('store_manager', 'platform-users')).toBe(false);
  });

  it('does not expose admin capabilities to trainers or students', () => {
    expect(hasAdminCapability('trainer', 'stores')).toBe(false);
    expect(hasAdminCapability('student', 'students')).toBe(false);
  });
});
