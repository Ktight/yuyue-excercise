from core.constants import AccountStatus


def active_account_rule(user):
    """Reject JWTs for disabled and non-login-ready accounts."""

    return bool(
        user
        and user.is_active
        and user.account_status == AccountStatus.ACTIVE
    )
