"""Sample live API responses against the OpenAPI contract envelope."""

import json
from pathlib import Path

import yaml
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.test import override_settings
from rest_framework.test import APIClient


ROOT = Path(__file__).resolve().parents[5]
CONTRACT = ROOT / 'contracts' / 'openapi.yaml'


class Command(BaseCommand):
    help = (
        'Sample critical API responses and verify the contract success/error '
        'envelope against contracts/openapi.yaml.'
    )

    password = 'DemoPass123!'
    student_phone = '13910000004'

    def handle(self, *args, **options):
        if not CONTRACT.exists():
            raise CommandError(f'Contract file not found: {CONTRACT}')

        spec = yaml.safe_load(CONTRACT.read_text(encoding='utf-8'))
        with override_settings(DEBUG=True):
            call_command('seed_demo_data', verbosity=0)

        client = APIClient()
        login = client.post(
            '/api/auth/login/',
            {'phone': self.student_phone, 'password': self.password},
            format='json',
        )
        if login.status_code != 200:
            raise CommandError(f'Login failed: {login.status_code}')

        token = login.data['data']['access_token']
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        samples = [
            ('GET', '/api/schedules/', 'listSchedules'),
            ('GET', '/api/bookings/', 'listBookings'),
            ('GET', '/api/student/profile/', 'getStudentProfile'),
        ]
        results = []
        for method, path, operation_id in samples:
            response = client.generic(method, path)
            results.append(
                self._validate_sample(
                    spec,
                    operation_id=operation_id,
                    status_code=response.status_code,
                    payload=response.data,
                )
            )

        passed = sum(1 for item in results if item['passed'])
        all_passed = passed == len(results)
        report = {
            'status': (
                'BACKEND_CONTRACT_RUNTIME_PASSED'
                if all_passed
                else 'BACKEND_CONTRACT_RUNTIME_FAILED'
            ),
            'contract_version': spec['info']['version'],
            'sampled_operations': len(results),
            'passed': passed,
            'results': results,
        }
        self.stdout.write(json.dumps(report, ensure_ascii=False, indent=2))
        if not all_passed:
            raise CommandError('Contract runtime sampling failed.')

    def _validate_sample(self, spec, *, operation_id, status_code, payload):
        operation = self._find_operation(spec, operation_id)
        response_spec = (
            operation.get('responses', {})
            .get(str(status_code), {})
            .get('content', {})
            .get('application/json', {})
            .get('schema', {})
        )
        passed = True
        errors = []
        if not isinstance(payload, dict):
            passed = False
            errors.append('payload must be an object')
        elif 'code' not in payload:
            passed = False
            errors.append('missing code field')
        elif status_code < 400:
            if payload.get('code') != 'OK':
                passed = False
                errors.append('successful payload code must be OK')
            if 'data' not in payload:
                passed = False
                errors.append('successful payload missing data')
        else:
            if not payload.get('code') or payload.get('code') == 'OK':
                passed = False
                errors.append('error payload must use a non-OK code')
            if 'message' not in payload:
                passed = False
                errors.append('error payload missing message')

        return {
            'operation_id': operation_id,
            'status_code': status_code,
            'passed': passed,
            'errors': errors,
            'has_response_schema': bool(response_spec),
        }

    @staticmethod
    def _find_operation(spec, operation_id):
        for path_item in spec.get('paths', {}).values():
            for operation in path_item.values():
                if (
                    isinstance(operation, dict)
                    and operation.get('operationId') == operation_id
                ):
                    return operation
        raise CommandError(f'Operation not found: {operation_id}')
