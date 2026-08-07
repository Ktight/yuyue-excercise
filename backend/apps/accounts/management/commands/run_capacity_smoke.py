"""In-process capacity smoke: measure hot-path latency without external load tools."""

from __future__ import annotations

import json
import statistics
import time
from datetime import timedelta
from pathlib import Path

from django.core.cache import cache
from django.core.management.base import BaseCommand
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.companies.models import Company, Store
from core.constants import UserRole


def _percentile(sorted_values, pct):
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    rank = (pct / 100) * (len(sorted_values) - 1)
    low = int(rank)
    high = min(low + 1, len(sorted_values) - 1)
    weight = rank - low
    return float(sorted_values[low] * (1 - weight) + sorted_values[high] * weight)


class Command(BaseCommand):
    help = (
        'Run a local capacity smoke against hot read endpoints and emit '
        'P50/P95/P99 latency stats.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--iterations', type=int, default=30)
        parser.add_argument(
            '--output',
            default='',
            help='Optional JSON output path for measured results.',
        )

    def handle(self, *args, **options):
        iterations = max(int(options['iterations']), 5)
        cache.clear()
        client = APIClient()
        today = timezone.localdate()
        stamp = timezone.now().strftime('%H%M%S%f')
        company = Company.objects.create(
            name=f'Capacity Smoke {stamp}',
            contact_person='Capacity',
            contact_phone=f'139{stamp[-8:]}',
            contract_start=today,
            contract_end=today + timedelta(days=365),
        )
        store = Store.objects.create(
            company=company,
            name='Capacity Store',
            address='Capacity Road',
            phone='021-88000000',
            business_hours='08:00-22:00',
        )
        password = 'CapacityPass123!'
        admin = User.objects.create_user(
            phone=f'139{stamp[-8:]}',
            password=password,
            name='Capacity Admin',
            role=UserRole.COMPANY_ADMIN,
            company=company,
            store=store,
        )

        def measure(action, loop_count=iterations):
            samples = []
            errors = 0
            for _ in range(loop_count):
                started = time.perf_counter()
                response = action()
                elapsed_ms = (time.perf_counter() - started) * 1000
                samples.append(elapsed_ms)
                if response.status_code >= 400:
                    errors += 1
            ordered = sorted(samples)
            return {
                'iterations': loop_count,
                'error_count': errors,
                'error_rate': round(errors / loop_count, 4),
                'p50_ms': round(_percentile(ordered, 50), 3),
                'p95_ms': round(_percentile(ordered, 95), 3),
                'p99_ms': round(_percentile(ordered, 99), 3),
                'avg_ms': round(statistics.fmean(samples), 3),
                'max_ms': round(max(samples), 3),
            }

        login_users = []
        base = int(stamp[-8:])
        for index in range(iterations):
            phone = f'158{(base + index) % 100_000_000:08d}'
            user = User.objects.create_user(
                phone=phone,
                password=password,
                name=f'Capacity Login {index}',
                role=UserRole.COMPANY_ADMIN,
                company=company,
                store=store,
            )
            login_users.append(user)

        login_index = {'value': 0}

        def login_once():
            fresh = APIClient()
            user = login_users[login_index['value'] % len(login_users)]
            login_index['value'] += 1
            return fresh.post(
                '/api/auth/login/',
                {'phone': user.phone, 'password': password},
                format='json',
            )

        results = {
            'auth_login': measure(login_once),
        }

        client.force_authenticate(admin)
        results['list_schedules'] = measure(lambda: client.get('/api/schedules/'))
        results['list_bookings'] = measure(lambda: client.get('/api/bookings/'))
        results['auth_me'] = measure(lambda: client.get('/api/auth/me/'))

        report = {
            'measured_at': timezone.now().isoformat(),
            'engine': 'django_test_client',
            'iterations': iterations,
            'scenarios': results,
        }
        self.stdout.write(json.dumps(report, ensure_ascii=False, indent=2))

        output = options.get('output') or ''
        if output:
            path = Path(output)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(report, ensure_ascii=False, indent=2),
                encoding='utf-8',
            )
            self.stdout.write(self.style.SUCCESS(f'Wrote {path}'))
