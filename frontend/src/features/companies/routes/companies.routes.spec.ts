import { describe, expect, it } from 'vitest';
import { companiesRoutes } from './companies.routes';

describe('companies routes', () => {
  it('reserves the cross-company list for super administrators', () => {
    const listRoute = companiesRoutes.find((route) => route.path === '/admin/companies');

    expect(listRoute?.meta?.roles).toEqual(['super_admin']);
    expect(listRoute?.meta?.roles).not.toContain('company_admin');
  });

  it('allows company administrators to open a scoped company detail', () => {
    const detailRoute = companiesRoutes.find((route) => route.path === '/admin/companies/:id');

    expect(detailRoute?.meta?.roles).toContain('company_admin');
  });
});
