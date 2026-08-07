"""Tenant integrity helper tests."""

import pytest

from core.tenant_integrity import TenantIntegrityError, assert_same_company


class _Obj:
    def __init__(self, company_id):
        self.company_id = company_id


def test_assert_same_company_accepts_aligned_objects():
    assert_same_company(
        1,
        schedule=_Obj(1),
        student=_Obj(1),
        trainer=_Obj(1),
    )


def test_assert_same_company_resolves_room_via_store():
    class Store:
        company_id = 7

    class Room:
        company_id = None
        store = Store()

    assert_same_company(7, room=Room())
