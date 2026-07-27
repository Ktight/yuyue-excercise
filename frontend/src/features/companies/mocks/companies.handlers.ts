import { http, HttpResponse } from 'msw';
import type { components } from '@/generated/api-types';
import { getMockSessionScope } from '@/shared/mocks/mock-session';
import { MOCK_COMPANIES } from './companies.fixtures';
type Create = components['schemas']['CompanyCreateRequest'];
type Update = components['schemas']['CompanyUpdateRequest'];
const missing = () =>
  HttpResponse.json(
    { code: 'NOT_FOUND', message: '公司不存在', errors: {}, request_id: 'req_mock' },
    { status: 404 },
  );
const forbidden = () =>
  HttpResponse.json(
    { code: 'FORBIDDEN', message: '无权访问该公司', errors: {}, request_id: 'req_mock' },
    { status: 403 },
  );
export const companiesHandlers = [
  http.get('/api/companies/', ({ request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin'].includes(scope.role)) return forbidden();
    const url = new URL(request.url);
    const search = url.searchParams.get('search')?.toLowerCase() ?? '';
    const status = url.searchParams.get('status');
    let items = MOCK_COMPANIES.filter((v) => !search || v.name.toLowerCase().includes(search));
    if (scope.role === 'company_admin') {
      items = items.filter((company) => company.id === scope.companyId);
    }
    if (status) items = items.filter((v) => v.status === status);
    return HttpResponse.json({
      code: 'OK',
      message: '',
      data: { items, page: 1, page_size: 20, total: items.length },
    });
  }),
  http.get('/api/companies/:id/', ({ params, request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin'].includes(scope.role)) return forbidden();
    const item = MOCK_COMPANIES.find((v) => v.id === Number(params.id));
    if (scope.role === 'company_admin' && item?.id !== scope.companyId) return missing();
    return item ? HttpResponse.json({ code: 'OK', message: '', data: item }) : missing();
  }),
  http.post('/api/companies/', async ({ request }) => {
    if (getMockSessionScope(request)?.role !== 'super_admin') return forbidden();
    const body = (await request.json()) as Create;
    const item = {
      id: Math.max(...MOCK_COMPANIES.map((v) => v.id)) + 1,
      ...body,
      status: body.status ?? 'active',
      created_at: new Date().toISOString(),
    };
    MOCK_COMPANIES.push(item);
    return HttpResponse.json({ code: 'OK', message: '', data: item }, { status: 201 });
  }),
  http.patch('/api/companies/:id/', async ({ params, request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin'].includes(scope.role)) return forbidden();
    const item = MOCK_COMPANIES.find((v) => v.id === Number(params.id));
    if (!item) return missing();
    if (scope.role === 'company_admin' && item.id !== scope.companyId) return missing();
    Object.assign(item, (await request.json()) as Update);
    return HttpResponse.json({ code: 'OK', message: '', data: item });
  }),
  http.delete('/api/companies/:id/', ({ params, request }) => {
    if (getMockSessionScope(request)?.role !== 'super_admin') return forbidden();
    const index = MOCK_COMPANIES.findIndex((v) => v.id === Number(params.id));
    if (index < 0) return missing();
    MOCK_COMPANIES.splice(index, 1);
    return new HttpResponse(null, { status: 204 });
  }),
];
