import { describe, expect, it } from 'vitest';
import { canDeleteCompany, canEditCompany } from './company-capabilities';

describe('company capabilities', () => {
  it('lets company admins edit their scoped company without deleting it', () => {
    expect(canEditCompany('company_admin')).toBe(true);
    expect(canDeleteCompany('company_admin')).toBe(false);
  });

  it('keeps permanent company deletion platform-only', () => {
    expect(canEditCompany('super_admin')).toBe(true);
    expect(canDeleteCompany('super_admin')).toBe(true);
    expect(canEditCompany('store_manager')).toBe(false);
    expect(canDeleteCompany('store_manager')).toBe(false);
  });
});
