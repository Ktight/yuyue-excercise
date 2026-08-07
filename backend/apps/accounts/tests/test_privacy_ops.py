"""BE-SEC-03 privacy export / anonymize drill coverage."""

from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.accounts.models import SecurityAuditEvent, VerificationChallenge
from apps.accounts.privacy import (
    ANON_NAME,
    anonymize_user_account,
    anonymized_phone_for,
    build_user_privacy_pack,
)
from apps.members.models import MembershipTransaction
from core.constants import AccountStatus, VerificationPurpose


pytestmark = pytest.mark.django_db


def _ledger(profile, *, delta=-1, key='privacy-tx-1'):
    before = profile.member_card_balance
    after = before + delta
    return MembershipTransaction.objects.create(
        company=profile.company,
        profile=profile,
        kind='manual_adjustment',
        delta=delta,
        balance_before=before,
        balance_after=after,
        idempotency_key=key,
        source_type='test',
        source_id='1',
        actor=None,
        metadata={},
    )


def test_privacy_pack_includes_profile_and_excludes_secrets(
    student_user,
    company_admin_user,
):
    profile = student_user.student_profile
    profile.health_notes = 'sensitive-health'
    profile.emergency_contact = '13999999999'
    profile.save(update_fields=['health_notes', 'emergency_contact'])
    _ledger(profile)
    VerificationChallenge.objects.create(
        phone=student_user.phone,
        purpose=VerificationPurpose.STUDENT_REGISTRATION,
        code_digest='deadbeef',
        expires_at=timezone.now() + timedelta(minutes=5),
    )

    pack = build_user_privacy_pack(student_user)
    blob = str(pack)

    assert pack['user']['id'] == student_user.id
    assert pack['student_profile']['health_notes'] == 'sensitive-health'
    assert pack['membership_transactions']
    assert pack['verification_challenges_count'] == 1
    assert 'deadbeef' not in blob
    assert 'code_digest' not in blob

    call_command(
        'export_user_privacy_pack',
        user_id=student_user.id,
        actor_id=company_admin_user.id,
    )
    assert SecurityAuditEvent.objects.filter(
        event_type='user_privacy_export',
        target_id=str(student_user.id),
    ).exists()


def test_anonymize_scrubs_pii_keeps_ledger_and_bumps_session(
    student_user,
    company_admin_user,
):
    profile = student_user.student_profile
    profile.health_notes = 'keep-secret'
    profile.injury_history = 'old-injury'
    profile.emergency_contact = '13988888888'
    profile.member_card_balance = 7
    profile.save(
        update_fields=[
            'health_notes',
            'injury_history',
            'emergency_contact',
            'member_card_balance',
        ]
    )
    tx = _ledger(profile, delta=-1, key='privacy-tx-anon')
    old_phone = student_user.phone
    old_session = student_user.session_version
    VerificationChallenge.objects.create(
        phone=old_phone,
        purpose=VerificationPurpose.STUDENT_REGISTRATION,
        code_digest='abcdef',
        expires_at=timezone.now() + timedelta(minutes=5),
    )

    dry = anonymize_user_account(student_user, dry_run=True)
    assert dry['dry_run'] is True
    student_user.refresh_from_db()
    assert student_user.phone == old_phone

    summary = anonymize_user_account(
        student_user,
        actor=company_admin_user,
        dry_run=False,
    )
    student_user.refresh_from_db()
    profile.refresh_from_db()
    tx.refresh_from_db()

    assert summary['membership_transactions_retained'] == 1
    assert student_user.phone == anonymized_phone_for(student_user.id)
    assert student_user.name == ANON_NAME
    assert student_user.is_active is False
    assert student_user.account_status == AccountStatus.DISABLED
    assert student_user.session_version == old_session + 1
    assert profile.health_notes == ''
    assert profile.injury_history == ''
    assert profile.emergency_contact == ''
    assert tx.balance_after == 6
    assert not VerificationChallenge.objects.filter(phone=old_phone).exists()
    assert SecurityAuditEvent.objects.filter(
        event_type='user_anonymized',
        target_id=str(student_user.id),
    ).exists()


def test_anonymize_command_requires_confirm(student_user):
    from django.core.management.base import CommandError

    with pytest.raises(CommandError):
        call_command('anonymize_user_account', user_id=student_user.id)
    call_command(
        'anonymize_user_account',
        user_id=student_user.id,
        dry_run=True,
    )
    student_user.refresh_from_db()
    assert student_user.is_active is True
