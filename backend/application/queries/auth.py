from django.contrib.auth import get_user
from django.http import HttpRequest

from application.dto import AuthenticatedIdentity
from application.errors import AuthenticationRequired
from apps.accounts.models import UserAccount
from apps.accounts.policies import account_is_active
from apps.accounts.selectors import account_with_identity, role_codes_for_account


def identity_for_account(*, account_id: int) -> AuthenticatedIdentity:
    account = account_with_identity(account_id=account_id)
    if account is None or not account_is_active(status=account.status):
        raise AuthenticationRequired()

    try:
        coach_profile_id = account.coach_profile.id
    except UserAccount.coach_profile.RelatedObjectDoesNotExist:
        coach_profile_id = None

    try:
        member_profile_id = account.member_profile.id
    except UserAccount.member_profile.RelatedObjectDoesNotExist:
        member_profile_id = None

    return AuthenticatedIdentity(
        account_id=account.id,
        login=account.mobile,
        roles=role_codes_for_account(account=account),
        coach_profile_id=coach_profile_id,
        member_profile_id=member_profile_id,
    )


def current_identity(*, request: HttpRequest) -> AuthenticatedIdentity:
    account = get_user(request)
    if not account.is_authenticated:
        raise AuthenticationRequired()
    return identity_for_account(account_id=account.id)

