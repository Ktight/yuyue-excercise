from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction

from application.errors import NotFoundError, PermissionDenied, ValidationError
from application.media_references import replace_media_bindings
from apps.accounts.models import UserAccount
from apps.people.models import BodyAssessment, StudentProfile
from apps.training.models import MediaReference


def _validation(exc: DjangoValidationError) -> ValidationError:
    messages = exc.message_dict if hasattr(exc, "message_dict") else {"__all__": exc.messages}
    return ValidationError(details={"fields": {
        field: [{"code": "invalid", "message": message} for message in values]
        for field, values in messages.items()
    }})


def _actor(actor_account_id: int) -> UserAccount:
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    return actor


def _writable_student(actor: UserAccount, student_id: int) -> StudentProfile:
    student = StudentProfile.objects.select_for_update().select_related("company").filter(id=student_id).first()
    if student is None:
        raise NotFoundError(details={"resource": "student", "id": student_id})
    from django.utils import timezone

    today = timezone.localdate()
    if student.company.status != student.company.Status.ACTIVE or not (
        student.company.contract_starts_on <= today <= student.company.contract_ends_on
    ):
        from application.errors import ConflictError

        raise ConflictError(code="company_not_operational", message="公司未启用或合同不在有效期内。")
    allowed = (
        actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN
        and actor.company_id == student.company_id
    ) or (
        actor.platform_role == UserAccount.PlatformRole.TRAINER
        and actor.id == student.primary_trainer_id
        and actor.company_id == student.company_id
    )
    if not allowed:
        raise PermissionDenied()
    return student


@transaction.atomic
def create_assessment(*, actor_account_id: int, student_id: int, **values) -> BodyAssessment:
    actor = _actor(actor_account_id)
    student = _writable_student(actor, student_id)
    requested_photos = values.pop("photos", [])
    if any("://" in photo for photo in requested_photos):
        raise ValidationError(details={"field": "photos", "code": "external_url_not_allowed"})
    assessment = BodyAssessment(
        company_id=student.company_id,
        student=student,
        recorder=actor,
        photos=[],
        **values,
    )
    try:
        assessment.full_clean()
        assessment.save()
    except DjangoValidationError as exc:
        raise _validation(exc) from None
    assessment.photos = replace_media_bindings(
        actor_account_id=actor.id,
        company_id=student.company_id,
        purpose=MediaReference.Purpose.BODY_ASSESSMENT,
        object_id=assessment.id,
        references=requested_photos,
        max_count=9,
    )
    if assessment.photos:
        assessment.save(update_fields=["photos", "updated_at"])
    return assessment


@transaction.atomic
def update_assessment(*, actor_account_id: int, student_id: int, assessment_id: int, values: dict) -> BodyAssessment:
    actor = _actor(actor_account_id)
    _writable_student(actor, student_id)
    assessment = BodyAssessment.objects.select_for_update().filter(id=assessment_id, student_id=student_id).first()
    if assessment is None:
        raise NotFoundError(details={"resource": "assessment", "id": assessment_id})
    if actor.platform_role == UserAccount.PlatformRole.TRAINER and assessment.recorder_id != actor.id:
        raise PermissionDenied()
    requested_photos = values.pop("photos", None)
    if requested_photos is not None and any("://" in photo for photo in requested_photos):
        raise ValidationError(details={"field": "photos", "code": "external_url_not_allowed"})
    for field, value in values.items():
        setattr(assessment, field, value)
    try:
        assessment.full_clean()
        assessment.save()
    except DjangoValidationError as exc:
        raise _validation(exc) from None
    if requested_photos is not None:
        assessment.photos = replace_media_bindings(
            actor_account_id=actor.id,
            company_id=assessment.company_id,
            purpose=MediaReference.Purpose.BODY_ASSESSMENT,
            object_id=assessment.id,
            references=requested_photos,
            max_count=9,
        )
        assessment.save(update_fields=["photos", "updated_at"])
    return assessment
