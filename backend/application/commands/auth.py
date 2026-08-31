from django.contrib.auth import authenticate, login as django_login
from django.contrib.auth import logout as django_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.http import HttpRequest

from application.dto import AuthenticatedIdentity
from application.errors import InvalidCredentials, PermissionDenied, ValidationError
from application.media_references import replace_media_bindings
from application.queries.auth import current_identity
from apps.accounts.models import UserAccount
from apps.training.models import MediaReference


def login_session(
    *, request: HttpRequest, login: str, password: str
) -> AuthenticatedIdentity:
    account = authenticate(
        request=request,
        username=login.strip(),
        password=password,
    )
    if account is None:
        raise InvalidCredentials()

    django_login(request, account)
    request.user = account
    return current_identity(request=request)


def logout_session(*, request: HttpRequest) -> None:
    django_logout(request)


def change_password(
    *, request: HttpRequest, current_password: str, new_password: str
) -> AuthenticatedIdentity:
    identity = current_identity(request=request)
    account = UserAccount.objects.get(id=identity.account_id)

    if not account.check_password(current_password):
        raise InvalidCredentials()

    try:
        validate_password(new_password, user=account)
    except DjangoValidationError as exc:
        raise ValidationError(
            details={
                "fields": {
                    "new_password": [
                        {"code": "invalid_password", "message": message}
                        for message in exc.messages
                    ]
                }
            }
        ) from None

    account.set_password(new_password)
    account.save(update_fields=["password", "updated_at"])
    request.user = account
    update_session_auth_hash(request, account)
    return current_identity(request=request)


@transaction.atomic
def change_v2_password(
    *, actor_account_id: int, current_password: str, new_password: str
) -> None:
    account = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if account is None or account.status != UserAccount.Status.ACTIVE:
        raise InvalidCredentials()
    if not account.check_password(current_password):
        raise InvalidCredentials()
    try:
        validate_password(new_password, user=account)
    except DjangoValidationError as exc:
        raise ValidationError(
            details={
                "fields": {
                    "new_password": [
                        {"code": "invalid_password", "message": message}
                        for message in exc.messages
                    ]
                }
            }
        ) from None
    account.set_password(new_password)
    account.save(update_fields=["password", "updated_at"])


@transaction.atomic
def update_v2_profile(*, actor_account_id: int, values: dict) -> UserAccount:
    account = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if account is None or account.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    avatar = values.pop("avatar", None)
    if "name" in values:
        account.name = values["name"].strip()
        account.full_clean(exclude=["password"])
        account.save(update_fields=["name", "updated_at"])
    if avatar is not None:
        avatar = avatar.strip()
        bound = replace_media_bindings(
            actor_account_id=account.id,
            company_id=(
                None
                if account.platform_role == UserAccount.PlatformRole.SUPER_ADMIN
                else account.company_id
            ),
            purpose=MediaReference.Purpose.AVATAR,
            object_id=account.id,
            references=[avatar] if avatar else [],
            max_count=1,
        )
        account.avatar = bound[0] if bound else ""
        account.save(update_fields=["avatar", "updated_at"])
    return account
