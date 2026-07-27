import { describe, expect, it } from 'vitest';
import { getMockSessionScope } from './mock-session';

function requestFor(token?: string) {
  return new Request('http://localhost/api/test', {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
}

describe('getMockSessionScope', () => {
  it('resolves company and store boundaries from role tokens', () => {
    expect(getMockSessionScope(requestFor('mock-access-token:4'))).toMatchObject({
      role: 'company_admin',
      companyId: 1,
      storeId: null,
    });
    expect(getMockSessionScope(requestFor('mock-access-token:5'))).toMatchObject({
      role: 'store_manager',
      companyId: 1,
      storeId: 1,
    });
  });

  it('rejects unknown and missing tokens', () => {
    expect(getMockSessionScope(requestFor('invalid-token'))).toBeNull();
    expect(getMockSessionScope(requestFor())).toBeNull();
  });
});
