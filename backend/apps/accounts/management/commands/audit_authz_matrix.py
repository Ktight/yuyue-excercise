"""Audit OpenAPI operations against Django URL routes and security marks."""

import json
from pathlib import Path

import yaml
from django.core.management.base import BaseCommand
from django.urls import get_resolver


ROOT = Path(__file__).resolve().parents[5]
CONTRACT = ROOT / 'contracts' / 'openapi.yaml'


class Command(BaseCommand):
    help = 'Build a coarse authz coverage matrix for contract operations.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            default='',
            help='Optional JSON output path.',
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
                    }
                )

        secured = sum(1 for row in rows if row['secured'])
        report = {
            'contract_version': spec['info']['version'],
            'operations_total': len(rows),
            'operations_secured_in_contract': secured,
            'operations_unsecured_in_contract': len(rows) - secured,
            'rows': rows,
        }
        self.stdout.write(
            json.dumps(
                {
                    'operations_total': report['operations_total'],
                    'operations_secured_in_contract': (
                        report['operations_secured_in_contract']
                    ),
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
