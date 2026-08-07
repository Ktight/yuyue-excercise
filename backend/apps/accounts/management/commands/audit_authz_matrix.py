"""Audit OpenAPI operations against Django routes and authz negative coverage."""

import json
from pathlib import Path

import yaml
from django.core.management.base import BaseCommand, CommandError
from django.urls import get_resolver

from core.authz_matrix_registry import (
    COVERED,
    CRITICAL_TENANT_WRITES,
    DEFERRED,
)


ROOT = Path(__file__).resolve().parents[5]
CONTRACT = ROOT / 'contracts' / 'openapi.yaml'


class Command(BaseCommand):
    help = 'Build the authz coverage matrix for all contract operations.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            default='',
            help='Optional JSON output path.',
        )
        parser.add_argument(
            '--fail-on-gaps',
            action='store_true',
            help='Exit non-zero when critical tenant writes lack coverage/deferral.',
        )

    def handle(self, *args, **options):
        spec = yaml.safe_load(CONTRACT.read_text(encoding='utf-8'))
        resolver = get_resolver()
        route_names = {
            pattern.name
            for pattern in resolver.url_patterns
            if getattr(pattern, 'name', None)
        }

        rows = []
        for path, path_item in spec.get('paths', {}).items():
            for method, operation in path_item.items():
                if method.startswith('x-') or not isinstance(operation, dict):
                    continue
                operation_id = operation.get('operationId', '')
                security = operation.get('security', spec.get('security', []))
                coverage = 'untracked'
                evidence = ''
                if operation_id in COVERED:
                    coverage = 'covered'
                    evidence = COVERED[operation_id]
                elif operation_id in DEFERRED:
                    coverage = 'deferred'
                    evidence = DEFERRED[operation_id]
                rows.append(
                    {
                        'operation_id': operation_id,
                        'method': method.upper(),
                        'path': path,
                        'secured': bool(security),
                        'django_route_hint': self._route_hint(path),
                        'route_name_registered': any(
                            hint in route_names
                            for hint in self._route_name_candidates(operation_id)
                        ),
                        'coverage': coverage,
                        'evidence': evidence,
                        'critical_tenant_write': (
                            operation_id in CRITICAL_TENANT_WRITES
                        ),
                    }
                )

        critical_rows = [
            row for row in rows if row['critical_tenant_write']
        ]
        gaps = [
            row['operation_id']
            for row in critical_rows
            if row['coverage'] == 'untracked'
        ]
        overlap = sorted(set(COVERED) & set(DEFERRED))
        report = {
            'contract_version': spec['info']['version'],
            'operations_total': len(rows),
            'operations_secured_in_contract': sum(
                1 for row in rows if row['secured']
            ),
            'operations_unsecured_in_contract': sum(
                1 for row in rows if not row['secured']
            ),
            'critical_tenant_writes_total': len(CRITICAL_TENANT_WRITES),
            'critical_tenant_writes_covered': sum(
                1 for row in critical_rows if row['coverage'] == 'covered'
            ),
            'critical_tenant_writes_deferred': sum(
                1 for row in critical_rows if row['coverage'] == 'deferred'
            ),
            'critical_tenant_write_gaps': gaps,
            'covered_deferred_overlap': overlap,
            'rows': rows,
        }
        self.stdout.write(
            json.dumps(
                {
                    'operations_total': report['operations_total'],
                    'critical_tenant_writes_total': (
                        report['critical_tenant_writes_total']
                    ),
                    'critical_tenant_writes_covered': (
                        report['critical_tenant_writes_covered']
                    ),
                    'critical_tenant_writes_deferred': (
                        report['critical_tenant_writes_deferred']
                    ),
                    'critical_tenant_write_gaps': gaps,
                },
                ensure_ascii=False,
            )
        )

        output = options.get('output')
        if output:
            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, ensure_ascii=False, indent=2),
                encoding='utf-8',
            )
            self.stdout.write(f'Wrote matrix to {output_path}')

        if overlap:
            raise CommandError(
                'Authz registry has operations both covered and deferred: '
                + ', '.join(overlap)
            )
        if options['fail_on_gaps'] and gaps:
            raise CommandError(
                'Critical tenant writes missing coverage/deferral: '
                + ', '.join(gaps)
            )

    @staticmethod
    def _route_hint(path):
        return path.replace('/api/', '').strip('/').replace('/', '-')

    @staticmethod
    def _route_name_candidates(operation_id):
        if not operation_id:
            return []
        snake = ''.join(
            ['_' + char.lower() if char.isupper() else char for char in operation_id]
        ).lstrip('_')
        return [operation_id, snake, snake.replace('_', '-')]
