"""Registration entry and reviewer-scoped application reads."""

from datetime import date

from application.errors import ConflictError, NotFoundError, PermissionDenied
from apps.accounts.models import UserAccount
from apps.people.models import StudentRegistrationApplication
from apps.venues.models import Company, Store


def registration_application_queryset():
    return StudentRegistrationApplication.objects.select_related(
        "company", "home_store", "reviewed_by", "created_student",
    )


def visible_registration_applications(actor: UserAccount):
    queryset = registration_application_queryset()
    if actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(
            company_id=actor.company_id,
            home_store_id=actor.primary_store_id,
        )
    raise PermissionDenied()


def operational_registration_entry(*, registration_slug: str, today: date):
    company = Company.objects.filter(registration_slug=registration_slug).first()
    if company is None:
        raise NotFoundError()
    if company.status != Company.Status.ACTIVE or not (
        company.contract_starts_on <= today <= company.contract_ends_on
    ):
        raise ConflictError(
            code="company_not_operational",
            message="注册入口当前不可用。",
        )
    stores = Store.objects.filter(
        company=company,
        status=Store.Status.ACTIVE,
    ).order_by("name", "id")
    return company, stores
