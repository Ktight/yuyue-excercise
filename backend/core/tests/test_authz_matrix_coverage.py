"""Ensure the OpenAPI authz matrix stays complete for critical tenant writes."""

from pathlib import Path

import yaml

from core.authz_matrix_registry import (
    COVERED,
    CRITICAL_TENANT_WRITES,
    DEFERRED,
)


CONTRACT = Path(__file__).resolve().parents[3] / 'contracts' / 'openapi.yaml'


def _operation_ids():
    spec = yaml.safe_load(CONTRACT.read_text(encoding='utf-8'))
    operation_ids = set()
    for path_item in spec['paths'].values():
        for method, operation in path_item.items():
            if method.startswith('x-') or not isinstance(operation, dict):
                continue
            oid = operation.get('operationId')
            if oid:
                operation_ids.add(oid)
    return operation_ids, spec


def test_authz_registry_covers_all_critical_tenant_writes():
    missing = [
        op
        for op in CRITICAL_TENANT_WRITES
        if op not in COVERED and op not in DEFERRED
    ]
    assert missing == [], f'Untracked critical writes: {missing}'
    overlap = sorted(set(COVERED) & set(DEFERRED))
    assert overlap == [], f'Covered/deferred overlap: {overlap}'


def test_authz_registry_operation_ids_exist_in_openapi():
    operation_ids, _ = _operation_ids()
    assert len(operation_ids) == 106
    unknown = sorted(
        (set(COVERED) | set(DEFERRED) | set(CRITICAL_TENANT_WRITES))
        - operation_ids
    )
    assert unknown == [], f'Registry references unknown operationIds: {unknown}'


def test_openapi_has_expected_operation_count():
    operation_ids, _ = _operation_ids()
    assert len(operation_ids) == 106
