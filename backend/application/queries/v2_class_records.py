"""V2 class-record, class-template and media read scopes."""

from django.db.models import Q

from application.errors import PermissionDenied
from apps.accounts.models import UserAccount
from apps.training.models import ClassMedia, ClassRecord, ClassTemplate


def class_record_queryset():
    return ClassRecord.objects.select_related(
        "attendance", "schedule", "student__account", "trainer", "store", "plan",
        "source_template",
    ).prefetch_related("media")


def visible_class_records(actor: UserAccount):
    queryset = class_record_queryset()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(
            Q(trainer_id=actor.id) | Q(student__primary_trainer_id=actor.id),
        ).distinct()
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(
            student__account_id=actor.id,
            status=ClassRecord.Status.COMPLETED,
        )
    raise PermissionDenied()


def visible_class_templates(actor: UserAccount):
    queryset = ClassTemplate.objects.select_related("creator", "course_template")
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(scope=ClassTemplate.Scope.COMPANY_SHARED)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(
            Q(scope=ClassTemplate.Scope.PERSONAL, creator_id=actor.id)
            | Q(
                scope=ClassTemplate.Scope.COMPANY_SHARED,
                status=ClassTemplate.Status.ACTIVE,
            )
        )
    raise PermissionDenied()


def available_class_media(record: ClassRecord):
    return ClassMedia.objects.filter(
        class_record=record,
        storage_state=ClassMedia.StorageState.AVAILABLE,
    ).order_by("sort_order", "id")
