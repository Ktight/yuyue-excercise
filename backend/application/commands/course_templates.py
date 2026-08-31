from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.media_references import replace_media_bindings
from apps.accounts.models import UserAccount
from apps.scheduling.models import CourseTemplate
from apps.training.models import MediaReference
from apps.venues.models import Company


def _validation(exc: DjangoValidationError) -> ValidationError:
    return ValidationError(details={"fields": {
        field: [{"code": "invalid", "message": message} for message in messages]
        for field, messages in exc.message_dict.items()
    }})


@transaction.atomic
def create_course_template(
    *, actor_account_id: int, company_id: int | None, name: str, category: str,
    default_duration_minutes: int, default_capacity: int, difficulty: str,
    description: str, cover: str, count_cost: int, stored_value_cost: int, status: str,
) -> CourseTemplate:
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        target_company_id = company_id
    elif actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        if company_id not in (None, actor.company_id):
            raise PermissionDenied()
        target_company_id = actor.company_id
    else:
        raise PermissionDenied()
    company = Company.objects.select_for_update().filter(id=target_company_id).first()
    if company is None:
        raise NotFoundError(details={"resource": "company", "id": target_company_id})
    requested_cover = cover.strip()
    if "://" in requested_cover:
        raise ValidationError(details={"field": "cover", "code": "external_url_not_allowed"})
    template = CourseTemplate(
        company=company, name=name.strip(), category=category,
        default_duration_minutes=default_duration_minutes,
        default_capacity=default_capacity, difficulty=difficulty,
        description=description.strip(), cover="", count_cost=count_cost,
        stored_value_cost=stored_value_cost, status=status,
    )
    try:
        template.full_clean()
        template.save()
    except DjangoValidationError as exc:
        raise _validation(exc) from None
    except IntegrityError:
        raise ConflictError(code="course_template_name_conflict", message="该公司已存在同名课程模板。") from None
    bound = replace_media_bindings(
        actor_account_id=actor.id,
        company_id=company.id,
        purpose=MediaReference.Purpose.COURSE_TEMPLATE_COVER,
        object_id=template.id,
        references=[requested_cover] if requested_cover else [],
        max_count=1,
    )
    template.cover = bound[0] if bound else ""
    if template.cover:
        template.save(update_fields=["cover", "updated_at"])
    return template


def _writer(actor: UserAccount, template: CourseTemplate) -> None:
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN and actor.company_id == template.company_id:
        return
    raise PermissionDenied()


@transaction.atomic
def update_course_template(*, actor_account_id: int, template_id: int, values: dict) -> CourseTemplate:
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    template = CourseTemplate.objects.select_for_update().filter(id=template_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE or template is None:
        raise PermissionDenied()
    _writer(actor, template)
    requested_cover = values.pop("cover", None)
    if requested_cover is not None and "://" in requested_cover:
        raise ValidationError(details={"field": "cover", "code": "external_url_not_allowed"})
    for field, value in values.items():
        setattr(template, field, value.strip() if isinstance(value, str) else value)
    try:
        template.full_clean()
        template.save()
    except DjangoValidationError as exc:
        raise _validation(exc) from None
    except IntegrityError:
        raise ConflictError(code="course_template_name_conflict", message="该公司已存在同名课程模板。") from None
    if requested_cover is not None:
        requested_cover = requested_cover.strip()
        bound = replace_media_bindings(
            actor_account_id=actor.id,
            company_id=template.company_id,
            purpose=MediaReference.Purpose.COURSE_TEMPLATE_COVER,
            object_id=template.id,
            references=[requested_cover] if requested_cover else [],
            max_count=1,
        )
        template.cover = bound[0] if bound else ""
        template.save(update_fields=["cover", "updated_at"])
    return template


@transaction.atomic
def delete_course_template(*, actor_account_id: int, template_id: int) -> None:
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    template = CourseTemplate.objects.select_for_update().filter(id=template_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE or template is None:
        raise PermissionDenied()
    _writer(actor, template)
    if template.status != CourseTemplate.Status.DISABLED:
        raise ConflictError(code="course_template_must_be_disabled", message="删除课程模板前必须先停用。")
    try:
        replace_media_bindings(
            actor_account_id=actor.id,
            company_id=template.company_id,
            purpose=MediaReference.Purpose.COURSE_TEMPLATE_COVER,
            object_id=template.id,
            references=[],
            max_count=1,
        )
        template.delete()
    except ProtectedError:
        raise ConflictError(code="course_template_has_history", message="课程模板已有场次历史，只能停用。") from None
