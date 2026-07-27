export interface MockSessionScope {
  userId: number;
  role: 'super_admin' | 'company_admin' | 'store_manager' | 'trainer' | 'student';
  companyId: number | null;
  storeId: number | null;
}

const scopes: Readonly<Record<number, MockSessionScope>> = {
  1: { userId: 1, role: 'super_admin', companyId: null, storeId: null },
  2: { userId: 2, role: 'trainer', companyId: 1, storeId: 1 },
  3: { userId: 3, role: 'student', companyId: 1, storeId: 1 },
  4: { userId: 4, role: 'company_admin', companyId: 1, storeId: null },
  5: { userId: 5, role: 'store_manager', companyId: 1, storeId: 1 },
};

export function getMockSessionScope(request: Request): MockSessionScope | null {
  const token = request.headers.get('Authorization')?.replace(/^Bearer\s+/i, '');
  if (token === 'mock-access-token' || token === 'mock-refreshed-access-token') {
    return scopes[2] ?? null;
  }
  const userId = Number(token?.split(':')[1]);
  return scopes[userId] ?? null;
}
