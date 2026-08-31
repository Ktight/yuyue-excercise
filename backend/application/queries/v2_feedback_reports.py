"""Feedback and stage-report visibility queries."""

from django.db.models import Q

from application.errors import PermissionDenied
from apps.accounts.models import UserAccount
from apps.feedback.models import StageReport, StudentFeedback


def feedback_queryset():
    return StudentFeedback.objects.select_related(
        "student__account", "student__home_store", "student__primary_trainer",
        "class_record__trainer", "class_record__schedule",
    )


def visible_feedback(actor: UserAccount):
    queryset = feedback_queryset()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(student__home_store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(
            Q(class_record__trainer_id=actor.id)
            | Q(student__primary_trainer_id=actor.id),
        ).distinct()
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(student__account_id=actor.id)
    raise PermissionDenied()


def report_queryset():
    return StageReport.objects.select_related(
        "student__account", "student__home_store", "student__primary_trainer",
        "generated_by",
    )


def visible_reports(actor: UserAccount):
    queryset = report_queryset()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(student__home_store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(student__primary_trainer_id=actor.id).filter(
            Q(status=StageReport.Status.PUBLISHED) | Q(generated_by_id=actor.id),
        )
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(
            student__account_id=actor.id,
            status=StageReport.Status.PUBLISHED,
        )
    raise PermissionDenied()
