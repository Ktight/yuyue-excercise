from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.accounts.selectors import locked_accounts, locked_roles
from apps.people.models import Member, MemberRegistrationApplication


@transaction.atomic
def submit_member_registration(*, name: str, mobile: str, password: str):
    normalized_name = name.strip()
    normalized_mobile = mobile.strip()
    candidate = UserAccount(mobile=normalized_mobile)
    try:
        validate_password(password, user=candidate)
    except DjangoValidationError as error:
        raise ValidationError(
            code="invalid_password",
            details={"fields": {"password": list(error.messages)}},
        ) from None

    if UserAccount.objects.filter(mobile=normalized_mobile).exists():
        raise ConflictError(
            code="account_already_exists",
            message="该手机号已经注册。",
        )
    if MemberRegistrationApplication.objects.filter(
        mobile=normalized_mobile,
        status=MemberRegistrationApplication.Status.PENDING,
    ).exists():
        raise ConflictError(
            code="registration_already_pending",
            message="该手机号已有待审核申请。",
        )
    try:
        with transaction.atomic():
            return MemberRegistrationApplication.objects.create(
                name=normalized_name,
                mobile=normalized_mobile,
                password_hash=make_password(password),
            )
    except IntegrityError:
        if MemberRegistrationApplication.objects.filter(
            mobile=normalized_mobile,
            status=MemberRegistrationApplication.Status.PENDING,
        ).exists():
            raise ConflictError(
                code="registration_already_pending",
                message="该手机号已有待审核申请。",
            ) from None
        raise


def _owner(*, actor_account_id: int) -> tuple[UserAccount, Role]:
    accounts = locked_accounts(account_ids=[actor_account_id])
    roles = locked_roles(codes=[Role.Code.OWNER, Role.Code.MEMBER])
    if not accounts or accounts[0].status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    actor = accounts[0]
    if Role.Code.OWNER not in set(actor.roles.values_list("code", flat=True)):
        raise PermissionDenied()
    role_by_code = {role.code: role for role in roles}
    return actor, role_by_code[Role.Code.MEMBER]


def _locked_application(*, application_id: int) -> MemberRegistrationApplication:
    try:
        return MemberRegistrationApplication.objects.select_for_update().get(
            id=application_id
        )
    except MemberRegistrationApplication.DoesNotExist:
        raise NotFoundError(
            details={"resource": "member_registration_application", "id": application_id}
        ) from None


def _pending(application: MemberRegistrationApplication) -> None:
    if application.status != MemberRegistrationApplication.Status.PENDING:
        raise ConflictError(
            code="registration_already_reviewed",
            message="该注册申请已经审核。",
        )


@transaction.atomic
def approve_member_registration(*, actor_account_id: int, application_id: int):
    actor, member_role = _owner(actor_account_id=actor_account_id)
    application = _locked_application(application_id=application_id)
    _pending(application)
    if UserAccount.objects.filter(mobile=application.mobile).exists():
        raise ConflictError(
            code="account_already_exists",
            message="该手机号已经注册。",
        )

    account = UserAccount.objects.create(
        mobile=application.mobile,
        password=application.password_hash,
        status=UserAccount.Status.ACTIVE,
    )
    AccountRole.objects.create(account=account, role=member_role)
    member = Member.objects.create(
        account=account,
        name=application.name,
        contact=application.mobile,
    )
    application.status = MemberRegistrationApplication.Status.APPROVED
    application.reviewed_by = actor
    application.reviewed_at = timezone.now()
    application.created_member = member
    application.password_hash = ""
    application.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "created_member",
            "password_hash",
            "updated_at",
        ]
    )
    return application


@transaction.atomic
def reject_member_registration(*, actor_account_id: int, application_id: int):
    actor, _ = _owner(actor_account_id=actor_account_id)
    application = _locked_application(application_id=application_id)
    _pending(application)
    application.status = MemberRegistrationApplication.Status.REJECTED
    application.reviewed_by = actor
    application.reviewed_at = timezone.now()
    application.password_hash = ""
    application.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "password_hash",
            "updated_at",
        ]
    )
    return application
