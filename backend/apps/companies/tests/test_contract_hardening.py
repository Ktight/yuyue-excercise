from datetime import timedelta

import pytest
from django.utils import timezone

from apps.companies.models import Company


pytestmark = pytest.mark.django_db


def test_contract_only_allows_patch_for_company_updates(
    api_client,
    company_admin_user,
    test_company,
):
    api_client.force_authenticate(company_admin_user)

    response = api_client.put(
        f'/api/companies/{test_company.id}/',
        {'name': 'Unexpected replacement'},
        format='json',
    )

    assert response.status_code == 405


def test_store_cannot_be_transferred_to_another_company(
    api_client,
    company_admin_user,
    test_store,
):
    today = timezone.localdate()
    another_company = Company.objects.create(
        name='Store Transfer Target',
        contact_person='Target Admin',
        contact_phone='13960000000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    api_client.force_authenticate(company_admin_user)

    response = api_client.patch(
        f'/api/stores/{test_store.id}/',
        {'company': another_company.id},
        format='json',
    )

    assert response.status_code == 400
    test_store.refresh_from_db()
    assert test_store.company_id != another_company.id


def test_company_contract_dates_must_be_ordered(
    api_client,
    superadmin_user,
    test_company,
):
    api_client.force_authenticate(superadmin_user)

    response = api_client.patch(
        f'/api/companies/{test_company.id}/',
        {
            'contract_start': '2027-01-01',
            'contract_end': '2026-01-01',
        },
        format='json',
    )

    assert response.status_code == 400
    assert 'contract_end' in response.data['errors']
