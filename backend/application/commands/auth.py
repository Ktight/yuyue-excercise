from django.contrib.auth import authenticate, login as django_login
from django.contrib.auth import logout as django_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpRequest

from application.dto import AuthenticatedIdentity
from application.errors import InvalidCredentials, ValidationError
from application.queries.auth import current_identity
from apps.accounts.models import UserAccount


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
