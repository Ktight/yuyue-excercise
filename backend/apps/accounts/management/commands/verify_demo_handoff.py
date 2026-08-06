"""Verify the deterministic backend handoff topology without exposing tokens."""

import json

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.companies.models import Company, Store
from core.constants import UserRole


class Command(BaseCommand):
    help = 'Verify five-role, two-tenant and two-store demo handoff data.'

    role_accounts = {
        UserRole.SUPER_ADMIN: '13910000000',
        UserRole.COMPANY_ADMIN: '13910000001',
        UserRole.STORE_MANAGER: '13910000002',
        UserRole.TRAINER: '13910000003',
        UserRole.STUDENT: '13910000004',
    }
    password = 'DemoPass123!'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                'verify_demo_handoff is restricted to DEBUG environments.'
            )

        login_results = []
        for expected_role, phone in self.role_accounts.items():
            response = APIClient().post(
                '/api/auth/login/',
                {'phone': phone, 'password': self.password},
                format='json',
            )
            actual_role = (
                response.data.get('data', {}).get('user', {}).get('role')
                if isinstance(response.data, dict)
                else None
            )
            if response.status_code != 200 or actual_role != expected_role:
                raise CommandError(
                    f'Login verification failed for role {expected_role}.'
                )
            login_results.append(
                {
                    'role': expected_role,
                    'phone': phone,
                    'status_code': response.status_code,
                    'request_id': response.headers.get('X-Request-ID'),
                }
            )

        company_a = Company.objects.get(name='瑜悦演示公司')
        company_b = Company.objects.get(name='Demo Company B')
        company_admin = User.objects.get(phone='13910000001')
        client = APIClient()
        client.force_authenticate(company_admin)
        response = client.get('/api/stores/')
        visible_store_ids = {
            item['id'] for item in response.data['data']['items']
        }
        expected_store_ids = set(
            Store.objects.filter(company=company_a)
            .values_list('id', flat=True)
        )
        if response.status_code != 200 or visible_store_ids != expected_store_ids:
            raise CommandError('Company A store isolation verification failed.')

        evidence = {
            'status': 'BACKEND_HANDOFF_DATA_VERIFIED',
            'companies': Company.objects.count(),
            'company_a_stores': Store.objects.filter(company=company_a).count(),
            'company_b_stores': Store.objects.filter(company=company_b).count(),
            'company_a_admin_visible_store_ids': sorted(visible_store_ids),
            'company_b_store_ids': list(
                Store.objects.filter(company=company_b)
                .order_by('id')
                .values_list('id', flat=True)
            ),
            'cross_tenant_store_overlap': bool(
                visible_store_ids
                & set(
                    Store.objects.filter(company=company_b)
                    .values_list('id', flat=True)
                )
            ),
            'login_results': login_results,
        }
        self.stdout.write(json.dumps(evidence, ensure_ascii=False, indent=2))
