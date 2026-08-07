from django.utils import timezone

from core.constants import MemberCardType, MembershipStatus
from core.exceptions import ConflictError
from core.tenant_integrity import assert_same_company

from .models import MembershipTransaction


def apply_membership_balance_change(
    profile,
    *,
    delta,
    kind,
    idempotency_key,
    source_type='',
    source_id='',
    actor=None,
    metadata=None,
):
    """Apply one locked balance mutation and append an immutable ledger row."""
    related = {'profile': profile}
    if actor is not None and getattr(actor, 'company_id', None) is not None:
        related['actor'] = actor
    assert_same_company(profile.company_id, **related)
    existing = MembershipTransaction.objects.filter(
        idempotency_key=idempotency_key
    ).first()
    if existing is not None:
        if existing.profile_id != profile.id or existing.delta != delta:
            raise ConflictError(message='会员权益幂等键已用于其他交易。')
        return existing

    balance_before = profile.member_card_balance
    balance_after = balance_before + delta
    if balance_after < 0:
        raise ConflictError(message='会员权益余额不足。')
    profile.member_card_balance = balance_after
    profile.save(update_fields=['member_card_balance', 'updated_at'])
    return MembershipTransaction.objects.create(
        company_id=profile.company_id,
        profile=profile,
        kind=kind,
        delta=delta,
        balance_before=balance_before,
        balance_after=balance_after,
        idempotency_key=idempotency_key,
        source_type=source_type,
        source_id=str(source_id),
        actor=actor,
        metadata=metadata or {},
    )


def validate_member_card(student_profile):
    """Return whether a student's membership card can currently be used."""

    today = timezone.localdate()
    if (
        student_profile.member_card_start is None
        or student_profile.member_card_expire is None
    ):
        return False, '会员信息尚未完善'
    if not student_profile.member_card_active:
        return False, '会员卡已停用'
    if student_profile.member_card_start > today:
        return False, '会员卡尚未生效'
    if student_profile.member_card_expire < today:
        return False, '会员卡已过期'
    if (
        student_profile.member_card_type == MemberCardType.COUNT
        and student_profile.member_card_balance <= 0
    ):
        return False, '次卡剩余次数不足'
    if (
        student_profile.member_card_type == MemberCardType.STORED
        and student_profile.member_card_balance <= 0
    ):
        return False, '储值卡余额不足'
    return True, ''


def activate_member_card(student_profile):
    student_profile.member_card_active = True
    student_profile.save(update_fields=['member_card_active', 'updated_at'])
    return student_profile


def deactivate_member_card(student_profile):
    student_profile.member_card_active = False
    student_profile.save(update_fields=['member_card_active', 'updated_at'])
    return student_profile


def get_membership_status(student_profile):
    is_valid, reason = validate_member_card(student_profile)
    if is_valid:
        return MembershipStatus.ACTIVE, reason
    if not student_profile.member_card_active:
        return MembershipStatus.SUSPENDED, reason
    if (
        student_profile.member_card_start is None
        or student_profile.member_card_expire is None
    ):
        return MembershipStatus.SUSPENDED, reason
    if student_profile.member_card_start > timezone.localdate():
        return MembershipStatus.SUSPENDED, reason
    if student_profile.member_card_expire < timezone.localdate():
        return MembershipStatus.EXPIRED, reason
    return MembershipStatus.EXHAUSTED, reason


def get_student_eligibility(student_profile):
    status, reason = get_membership_status(student_profile)
    is_eligible = status == MembershipStatus.ACTIVE
    reason_code = {
        MembershipStatus.ACTIVE: 'ELIGIBLE',
        MembershipStatus.EXPIRED: 'MEMBERSHIP_EXPIRED',
        MembershipStatus.SUSPENDED: 'MEMBERSHIP_SUSPENDED',
        MembershipStatus.EXHAUSTED: 'MEMBERSHIP_EXHAUSTED',
    }[status]
    return {
        'is_eligible': is_eligible,
        'can_book': is_eligible,
        'can_check_in': is_eligible,
        'can_consume': is_eligible,
        'reason_code': reason_code,
        'reason': reason,
    }
