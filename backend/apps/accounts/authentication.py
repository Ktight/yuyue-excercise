from core.constants import AccountStatus
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication


def active_account_rule(user):
    """Reject JWTs for disabled and non-login-ready accounts."""

    return bool(
        user
        and user.is_active
        and user.account_status == AccountStatus.ACTIVE
    )


class SessionVersionJWTAuthentication(JWTAuthentication):
    """Reject access tokens issued before a security-sensitive account change."""

    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        token_version = validated_token.get('session_version', 0)
        if token_version != user.session_version:
            raise AuthenticationFailed('会话已失效，请重新登录。')
        return user
