"""V2 authentication reads kept outside HTTP serializers."""

from apps.accounts.models import UserAccount


def account_for_login(mobile: str) -> UserAccount | None:
    return UserAccount.objects.filter(mobile=mobile).first()
