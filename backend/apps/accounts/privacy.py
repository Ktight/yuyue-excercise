"""Privacy pack export and account anonymization (BE-SEC-03 drills)."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from core.constants import AccountStatus

from .models import SecurityAuditEvent, User, VerificationChallenge
from .services import record_security_event, revoke_user_sessions


ANON_NAME = '已注销用户'
ANON_PHONE_PREFIX = 'x'


def anonymized_phone_for(user_id: int) -> str:
    """Return a unique, non-PII phone placeholder within CharField(20)."""
    return f'{ANON_PHONE_PREFIX}{user_id:019d}'[:20]


def build_user_privacy_pack(user: User) -> dict:
    """Assemble a DSAR-style export without secrets (codes/passwords/tokens)."""
    from apps.attendance.models import Attendance
    from apps.courses.models import CourseBooking
    from apps.feedback.models import StudentFeedback
    from apps.members.models import BodyAssessment, MembershipTransaction, StudentProfile
    from apps.training.models import ClassRecord

    profile = StudentProfile.objects.filter(user=user).select_related(
        'home_store',
        'primary_trainer',
    ).first()
    profile_data = None
    assessments = []
    membership_tx = []
    if profile is not None:
        profile_data = {
            'id': profile.id,
            'company_id': profile.company_id,
            'home_store_id': profile.home_store_id,
            'primary_trainer_id': profile.primary_trainer_id,
            'gender': profile.gender,
            'emergency_contact': profile.emergency_contact,
            'member_card_type': profile.member_card_type,
            'member_card_balance': profile.member_card_balance,
            'member_card_active': profile.member_card_active,
            'health_notes': profile.health_notes,
            'injury_history': profile.injury_history,
            'contraindications': profile.contraindications,
            'training_goal': profile.training_goal,
            'preferred_style': profile.preferred_style,
        }
        assessments = list(
            BodyAssessment.objects.filter(student=profile)
            .order_by('id')
            .values(
                'id',
                'assess_date',
                'height',
                'weight',
                'notes',
                'created_at',
            )
        )
        membership_tx = list(
            MembershipTransaction.objects.filter(profile=profile)
            .order_by('id')
            .values(
                'id',
                'kind',
                'delta',
                'balance_before',
                'balance_after',
                'idempotency_key',
                'source_type',
                'source_id',
                'created_at',
            )
        )

    bookings = list(
        CourseBooking.objects.filter(student=user)
        .order_by('id')
        .values('id', 'schedule_id', 'status', 'created_at')
    )
    attendance = list(
        Attendance.objects.filter(student=user)
        .order_by('id')
        .values(
            'id',
            'schedule_id',
            'status',
            'check_in_time',
            'confirmed_at',
            'created_at',
        )
    )
    class_records = list(
        ClassRecord.objects.filter(student=user)
        .order_by('id')
        .values(
            'id',
            'schedule_id',
            'trainer_id',
            'class_date',
            'theme',
            'status',
            'created_at',
        )
    )
    feedback = list(
        StudentFeedback.objects.filter(student=user)
        .order_by('id')
        .values(
            'id',
            'class_record_id',
            'feeling',
            'improvement_note',
            'comment',
            'created_at',
        )
    )

    return {
        'exported_at': timezone.now().isoformat(),
        'user': {
            'id': user.id,
            'phone': user.phone,
            'name': user.name,
            'role': user.role,
            'company_id': user.company_id,
            'store_id': user.store_id,
            'account_status': user.account_status,
            'is_active': user.is_active,
            'consent_version': user.consent_version,
            'consented_at': (
                user.consented_at.isoformat() if user.consented_at else None
            ),
            'created_at': user.created_at.isoformat(),
        },
        'student_profile': profile_data,
        'body_assessments': assessments,
        'membership_transactions': membership_tx,
        'bookings': bookings,
        'attendance': attendance,
        'class_records': class_records,
        'feedback': feedback,
        'verification_challenges_count': VerificationChallenge.objects.filter(
            phone=user.phone
        ).count(),
        'notes': [
            'Secrets (passwords, SMS codes, JWT) are never exported.',
            'MembershipTransaction rows are retained as financial evidence.',
        ],
    }


@transaction.atomic
def anonymize_user_account(
    user: User,
    *,
    actor: User | None = None,
    request=None,
    dry_run: bool = False,
) -> dict:
    """
    Deactivate a user and scrub PII while retaining ledger/audit evidence.

    Returns a summary dict. When dry_run=True, no writes occur.
    """
    from apps.members.models import MembershipTransaction, StudentProfile

    profile = StudentProfile.objects.filter(user=user).first()
    ledger_count = 0
    if profile is not None:
        ledger_count = MembershipTransaction.objects.filter(
            profile=profile
        ).count()

    summary = {
        'user_id': user.id,
        'dry_run': dry_run,
        'previous_phone': user.phone,
        'previous_name': user.name,
        'anonymized_phone': anonymized_phone_for(user.id),
        'membership_transactions_retained': ledger_count,
        'had_student_profile': profile is not None,
    }
    if dry_run:
        return summary

    User.objects.filter(pk=user.pk).update(
        phone=anonymized_phone_for(user.id),
        name=ANON_NAME,
        avatar=None,
        is_active=False,
        account_status=AccountStatus.DISABLED,
    )
    if profile is not None:
        StudentProfile.objects.filter(pk=profile.pk).update(
            emergency_contact='',
            health_notes='',
            injury_history='',
            contraindications='',
            training_goal='',
            preferred_style='',
        )
    VerificationChallenge.objects.filter(phone=summary['previous_phone']).delete()
    revoke_user_sessions(user)
    user.refresh_from_db()

    if actor is not None:
        record_security_event(
            'user_anonymized',
            request=request or type('R', (), {'request_id': ''})(),
            actor=actor,
            target=user,
            outcome='success',
            metadata={
                'membership_transactions_retained': ledger_count,
                'previous_phone_redacted': True,
            },
        )
    else:
        SecurityAuditEvent.objects.create(
            event_type='user_anonymized',
            actor=None,
            company_id=user.company_id,
            target_type='User',
            target_id=str(user.pk),
            outcome='success',
            request_id='',
            metadata={
                'membership_transactions_retained': ledger_count,
                'previous_phone_redacted': True,
                'source': 'management_command',
            },
        )
    summary['session_version'] = user.session_version
    summary['account_status'] = user.account_status
    return summary
