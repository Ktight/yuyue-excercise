"""Unit tests for HTTP Idempotency-Key helpers."""

import pytest
from django.core.cache import cache
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.accounts.models import User
from core.constants import UserRole
from core.exceptions import ConflictError
from core.idempotency import run_idempotent


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clear_cache():
    cache.clear()
    yield
    cache.clear()


def test_missing_idempotency_key_passes_through(student_user):
    factory = APIRequestFactory()
    request = factory.post('/api/bookings/', {}, format='json')
    force_authenticate(request, user=student_user)
    request.user = student_user
    request.data = {}

    calls = {'count': 0}

    def handler():
        calls['count'] += 1
        return Response({'code': 'OK', 'data': {'n': calls['count']}}, status=201)

    first = run_idempotent(request, handler)
    second = run_idempotent(request, handler)

    assert first.status_code == 201
    assert second.data['data']['n'] == 2
    assert calls['count'] == 2


def test_idempotency_replays_and_detects_fingerprint_mismatch(student_user):
    factory = APIRequestFactory()
    request = factory.post('/api/bookings/', {}, format='json')
    force_authenticate(request, user=student_user)
    request.user = student_user
    request.META['HTTP_IDEMPOTENCY_KEY'] = 'unit-key-1'
    request.data = {}

    calls = {'count': 0}

    def handler():
        calls['count'] += 1
        return Response({'code': 'OK', 'data': {'n': 1}}, status=201)

    first = run_idempotent(request, handler)
    second = run_idempotent(request, handler)
    assert first.data == second.data
    assert calls['count'] == 1

    request.data = {'student_id': student_user.id}
    with pytest.raises(ConflictError) as exc:
        run_idempotent(request, handler)
    assert exc.value.error_code == 'IDEMPOTENCY_KEY_REUSED'
