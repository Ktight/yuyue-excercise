"""Tenant alignment helpers for write-path hardening."""

from core.exceptions import ContractAPIException


class TenantIntegrityError(ContractAPIException):
    status_code = 400
    error_code = 'TENANT_MISMATCH'
    default_detail = '关联资源不属于同一公司。'


def company_id_of(obj):
    if obj is None:
        return None
    if isinstance(obj, int):
        return obj
    company_id = getattr(obj, 'company_id', None)
    if company_id is not None:
        return company_id
    store = getattr(obj, 'store', None)
    if store is not None:
        return getattr(store, 'company_id', None)
    return None


def assert_same_company(expected_company_id, **related):
    """Raise TenantIntegrityError when any related object belongs elsewhere."""
    if expected_company_id is None:
        raise TenantIntegrityError(
            message='缺少公司上下文。',
            errors={'company': ['缺少公司上下文。']},
        )
    mismatches = {}
    for field, obj in related.items():
        if obj is None:
            continue
        actual = company_id_of(obj)
        if actual is None:
            mismatches[field] = ['关联对象缺少公司归属。']
        elif int(actual) != int(expected_company_id):
            mismatches[field] = ['关联资源必须属于同一公司。']
    if mismatches:
        raise TenantIntegrityError(
            message='关联资源不属于同一公司。',
            errors=mismatches,
        )
