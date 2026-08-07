"""In-process RED metrics for HTTP requests (Prometheus text exposition)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict


_LOCK = threading.Lock()
_REQUESTS = defaultdict(int)  # (method, path, status_class) -> count
_ERRORS = defaultdict(int)  # (method, path) -> count
_DURATION_SUM_MS = defaultdict(float)
_DURATION_COUNT = defaultdict(int)
_DURATION_BUCKETS = (5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000)
# (method, route, le) -> cumulative count where duration_ms <= le
_DURATION_LE = defaultdict(int)
_STARTED_AT = time.time()


def _normalize_path(path: str) -> str:
    if not path.startswith('/api/'):
        return path
    parts = path.rstrip('/').split('/')
    normalized = []
    for part in parts:
        if part.isdigit():
            normalized.append(':id')
        else:
            normalized.append(part)
    result = '/'.join(normalized)
    if path.endswith('/') and not result.endswith('/'):
        result += '/'
    return result or '/'


def _status_class(status_code: int) -> str:
    return f'{status_code // 100}xx'


def observe_request(*, method: str, path: str, status_code: int, duration_ms: float):
    """Record one completed HTTP request."""
    route = _normalize_path(path)
    method = method.upper()
    status_class = _status_class(status_code)
    with _LOCK:
        _REQUESTS[(method, route, status_class)] += 1
        _DURATION_SUM_MS[(method, route)] += duration_ms
        _DURATION_COUNT[(method, route)] += 1
        for bound in _DURATION_BUCKETS:
            if duration_ms <= bound:
                _DURATION_LE[(method, route, str(bound))] += 1
        _DURATION_LE[(method, route, '+Inf')] += 1
        if status_code >= 500:
            _ERRORS[(method, route)] += 1


def reset_metrics():
    """Clear in-process metrics (tests only)."""
    with _LOCK:
        _REQUESTS.clear()
        _ERRORS.clear()
        _DURATION_SUM_MS.clear()
        _DURATION_COUNT.clear()
        _DURATION_LE.clear()


def render_prometheus_text() -> str:
    """Return Prometheus text exposition for scrape endpoints."""
    lines = [
        '# HELP http_requests_total Total HTTP requests by method, route and status class.',
        '# TYPE http_requests_total counter',
    ]
    with _LOCK:
        for (method, route, status_class), count in sorted(_REQUESTS.items()):
            lines.append(
                'http_requests_total{'
                f'method="{method}",route="{route}",status_class="{status_class}"'
                f'}} {count}'
            )

        lines.extend(
            [
                '# HELP http_request_errors_total Total HTTP 5xx responses.',
                '# TYPE http_request_errors_total counter',
            ]
        )
        for (method, route), count in sorted(_ERRORS.items()):
            lines.append(
                'http_request_errors_total{'
                f'method="{method}",route="{route}"'
                f'}} {count}'
            )

        lines.extend(
            [
                '# HELP http_request_duration_ms HTTP request duration in milliseconds.',
                '# TYPE http_request_duration_ms histogram',
            ]
        )
        for (method, route), total in sorted(_DURATION_SUM_MS.items()):
            count = _DURATION_COUNT[(method, route)]
            for bound in _DURATION_BUCKETS:
                lines.append(
                    'http_request_duration_ms_bucket{'
                    f'method="{method}",route="{route}",le="{bound}"'
                    f'}} {_DURATION_LE[(method, route, str(bound))]}'
                )
            lines.append(
                'http_request_duration_ms_bucket{'
                f'method="{method}",route="{route}",le="+Inf"'
                f'}} {_DURATION_LE[(method, route, "+Inf")]}'
            )
            lines.append(
                'http_request_duration_ms_sum{'
                f'method="{method}",route="{route}"'
                f'}} {round(total, 3)}'
            )
            lines.append(
                'http_request_duration_ms_count{'
                f'method="{method}",route="{route}"'
                f'}} {count}'
            )

        uptime = max(time.time() - _STARTED_AT, 0)
        lines.extend(
            [
                '# HELP process_uptime_seconds Process uptime in seconds.',
                '# TYPE process_uptime_seconds gauge',
                f'process_uptime_seconds {round(uptime, 3)}',
            ]
        )
    return '\n'.join(lines) + '\n'


def snapshot() -> dict:
    """Return a JSON-friendly RED snapshot for operators."""
    with _LOCK:
        requests = [
            {
                'method': method,
                'route': route,
                'status_class': status_class,
                'count': count,
            }
            for (method, route, status_class), count in sorted(_REQUESTS.items())
        ]
        errors = [
            {'method': method, 'route': route, 'count': count}
            for (method, route), count in sorted(_ERRORS.items())
        ]
        durations = []
        for (method, route), total in sorted(_DURATION_SUM_MS.items()):
            count = _DURATION_COUNT[(method, route)]
            durations.append(
                {
                    'method': method,
                    'route': route,
                    'count': count,
                    'sum_ms': round(total, 3),
                    'avg_ms': round(total / count, 3) if count else 0,
                }
            )
    return {
        'requests': requests,
        'errors': errors,
        'durations': durations,
        'uptime_seconds': round(max(time.time() - _STARTED_AT, 0), 3),
    }
