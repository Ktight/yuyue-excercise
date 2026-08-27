from django.db import transaction

from .models import AccountRole, Role, UserAccount


class OwnerAlreadyInitialized(Exception):
    """Raised when the deployment-only bootstrap has already been consumed."""


@transaction.atomic
def create_initial_owner(*, mobile: str, password: str) -> UserAccount:
    """Create the deployment-time owner while serializing on the fixed role row."""

    owner_role = Role.objects.select_for_update().get(code=Role.Code.OWNER)
    if AccountRole.objects.filter(role=owner_role).exists():
        raise OwnerAlreadyInitialized

    account = UserAccount.objects.create_user(
        mobile=mobile,
        password=password,
        status=UserAccount.Status.ACTIVE,
    )
    AccountRole.objects.create(account=account, role=owner_role)
    return account
