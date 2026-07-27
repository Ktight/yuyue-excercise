import { http, HttpResponse } from 'msw';
import type { components } from '@/generated/api-types';
import { getMockSessionScope } from '@/shared/mocks/mock-session';
import { MOCK_STORES } from './stores.fixtures';
type Create = components['schemas']['StoreCreateRequest'];
type Update = components['schemas']['StoreUpdateRequest'];
const missing = () =>
  HttpResponse.json(
    { code: 'NOT_FOUND', message: '门店不存在', errors: {}, request_id: 'req_mock' },
    { status: 404 },
  );
const forbidden = () =>
  HttpResponse.json(
    { code: 'FORBIDDEN', message: '无权访问该门店', errors: {}, request_id: 'req_mock' },
    { status: 403 },
  );
export const storesHandlers = [
  http.get('/api/stores/', ({ request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin', 'store_manager'].includes(scope.role)) {
      return forbidden();
    }
    const url = new URL(request.url);
    const company = Number(url.searchParams.get('company_id')) || undefined;
    const search = url.searchParams.get('search')?.toLowerCase() ?? '';
    const status = url.searchParams.get('status');
    let items = MOCK_STORES.filter(
      (v) =>
        (!company || v.company === company) &&
        (!search || v.name.toLowerCase().includes(search)) &&
        (!status || v.status === status),
    );
    if (scope.role === 'company_admin') {
      items = items.filter((store) => store.company === scope.companyId);
    }
    if (scope.role === 'store_manager') {
      items = items.filter((store) => store.id === scope.storeId);
    }
    return HttpResponse.json({
      code: 'OK',
      message: '',
      data: { items, page: 1, page_size: 20, total: items.length },
    });
  }),
  http.get('/api/stores/:id/', ({ params, request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin', 'store_manager'].includes(scope.role)) {
      return forbidden();
    }
    const item = MOCK_STORES.find((v) => v.id === Number(params.id));
    if (scope.role === 'company_admin' && item?.company !== scope.companyId) return missing();
    if (scope.role === 'store_manager' && item?.id !== scope.storeId) return missing();
    return item ? HttpResponse.json({ code: 'OK', message: '', data: item }) : missing();
  }),
  http.post('/api/stores/', async ({ request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin'].includes(scope.role)) return forbidden();
    const body = (await request.json()) as Create;
    const companyId =
      scope.role === 'company_admin'
        ? scope.companyId
        : ((body as Create & { company?: number }).company ?? 1);
    if (companyId === null) return forbidden();
    const item = {
      id: Math.max(...MOCK_STORES.map((v) => v.id)) + 1,
      company: companyId,
      ...body,
      status: body.status ?? 'active',
      created_at: new Date().toISOString(),
      rooms: [],
    };
    MOCK_STORES.push(item);
    return HttpResponse.json({ code: 'OK', message: '', data: item }, { status: 201 });
  }),
  http.patch('/api/stores/:id/', async ({ params, request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin'].includes(scope.role)) return forbidden();
    const item = MOCK_STORES.find((v) => v.id === Number(params.id));
    if (!item) return missing();
    if (scope.role === 'company_admin' && item.company !== scope.companyId) return missing();
    Object.assign(item, (await request.json()) as Update);
    return HttpResponse.json({ code: 'OK', message: '', data: item });
  }),
  http.delete('/api/stores/:id/', ({ params, request }) => {
    const scope = getMockSessionScope(request);
    if (!scope || !['super_admin', 'company_admin'].includes(scope.role)) return forbidden();
    const index = MOCK_STORES.findIndex((v) => v.id === Number(params.id));
    if (index < 0) return missing();
    if (scope.role === 'company_admin' && MOCK_STORES[index]?.company !== scope.companyId) {
      return missing();
    }
    MOCK_STORES.splice(index, 1);
    return new HttpResponse(null, { status: 204 });
  }),
];
