"""HTTP Idempotency-Key helpers for retryable write endpoints."""

import hashlib
import json

from django.core.cache import cache
from django.utils.encoding import force_str
from rest_framework import serializers
from rest_framework.response import Response

from core.exceptions import ConflictError


DEFAULT_TTL_SECONDS = 24 * 60 * 60
LOCK_TTL_SECONDS = 30
MAX_KEY_LENGTH = 128


def _request_fingerprint(request):
    payload = getattr(request, 'data', {}) or {}
    encoded = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def _cache_key(request, idempotency_key):
    user_id = getattr(request.user, 'pk', 'anonymous')
    return (
        f'idempotency:{user_id}:{request.method}:'
        f'{request.path}:{idempotency_key}'
    )


def extract_idempotency_key(request):
    raw = request.META.get('HTTP_IDEMPOTENCY_KEY', '')
    key = force_str(raw).strip()
    if not key:
        return ''
    if len(key) > MAX_KEY_LENGTH:
        raise serializers.ValidationError(
            {'Idempotency-Key': [f'长度不能超过 {MAX_KEY_LENGTH}。']}
        )
    return key


def run_idempotent(request, handler, *, ttl_seconds=DEFAULT_TTL_SECONDS):
    """Execute handler once per Idempotency-Key and replay successful responses.

    Missing header falls through to the handler. Successful responses (2xx) are
    cached; non-success responses are not cached so clients can retry.
    """
    idempotency_key = extract_idempotency_key(request)
    if not idempotency_key:
        return handler()

    cache_key = _cache_key(request, idempotency_key)
    fingerprint = _request_fingerprint(request)
    cached = cache.get(cache_key)
    if cached is not None:
        if cached.get('fingerprint') != fingerprint:
            raise ConflictError(
                message='Idempotency-Key 已用于不同的请求内容。',
                code='IDEMPOTENCY_KEY_REUSED',
            )
        return Response(cached['payload'], status=cached['status'])

    lock_key = f'{cache_key}:lock'
    if not cache.add(lock_key, '1', timeout=LOCK_TTL_SECONDS):
        raise ConflictError(
            message='相同 Idempotency-Key 的请求正在处理中。',
            code='IDEMPOTENCY_IN_PROGRESS',
        )
    try:
        # Re-check after acquiring the lock to avoid duplicate work.
        cached = cache.get(cache_key)
        if cached is not None:
            if cached.get('fingerprint') != fingerprint:
                raise ConflictError(
                    message='Idempotency-Key 已用于不同的请求内容。',
                    code='IDEMPOTENCY_KEY_REUSED',
                )
            return Response(cached['payload'], status=cached['status'])

        response = handler()
        if 200 <= response.status_code < 300:
            cache.set(
                cache_key,
                {
                    'fingerprint': fingerprint,
                    'status': response.status_code,
                    'payload': response.data,
                },
                timeout=ttl_seconds,
            )
        return response
    finally:
        cache.delete(lock_key)
