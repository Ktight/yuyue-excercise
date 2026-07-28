"""Security-sensitive account services."""

from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)


def revoke_user_refresh_tokens(user):
    """Blacklist every refresh token currently issued to a user."""
    outstanding_tokens = OutstandingToken.objects.filter(user=user)
    for token in outstanding_tokens.iterator():
        BlacklistedToken.objects.get_or_create(token=token)
