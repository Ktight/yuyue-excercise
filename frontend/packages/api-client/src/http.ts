export interface ApiErrorBody {
  code: string;
  message: string;
  details: Record<string, unknown>;
  request_id: string;
}

export class ApiError extends Error {
  constructor(public status: number, public body: ApiErrorBody) {
    super(body.message);
  }
}

const SAFE_METHODS = new Set(['GET', 'HEAD', 'OPTIONS']);
export const AUTHENTICATION_REQUIRED_EVENT = 'newyoga:authentication-required';

function cookie(name: string): string | undefined {
  return document.cookie
    .split(';')
    .map((part) => part.trim())
    .find((part) => part.startsWith(`${name}=`))
    ?.slice(name.length + 1);
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method ?? 'GET').toUpperCase();
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  if (!SAFE_METHODS.has(method)) {
    const token = cookie('csrftoken');
    if (token) headers.set('X-CSRFToken', decodeURIComponent(token));
  }

  const response = await fetch(path, { ...init, method, headers, credentials: 'include' });
  if (response.status === 204) return undefined as T;
  const payload = await response.json().catch(() => undefined);
  if (!response.ok) {
    if (response.status === 401 && path !== '/api/v1/auth/session' && typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent(AUTHENTICATION_REQUIRED_EVENT));
    }
    const fallback: ApiErrorBody = {
      code: 'request_failed',
      message: '请求失败，请稍后重试',
      details: {},
      request_id: response.headers.get('X-Request-ID') ?? '',
    };
    throw new ApiError(response.status, payload?.error ?? fallback);
  }
  return payload as T;
}

export async function prepareCsrf(): Promise<void> {
  await apiRequest('/api/v1/auth/session').catch((error) => {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
  });
}
