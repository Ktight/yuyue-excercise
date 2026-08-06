"""Security-sensitive account services."""

from django.db import models
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from .models import SecurityAuditEvent, User


def issue_refresh_token(user):
    """Issue a token pair bound to the user's current session generation."""
    refresh = RefreshToken.for_user(user)
    refresh['session_version'] = user.session_version
    return refresh


def record_security_event(
    event_type,
    *,
    request,
    actor,
    target,
    outcome='success',
    metadata=None,
):
    """Persist a secret-free audit event for a sensitive account action."""
    return SecurityAuditEvent.objects.create(
        event_type=event_type,
        actor=actor,
        company_id=actor.company_id,
        target_type=target.__class__.__name__,
        target_id=str(target.pk),
        outcome=outcome,
        request_id=getattr(request, 'request_id', ''),
        metadata=metadata or {},
    )


def revoke_user_refresh_tokens(user):
    """Blacklist every refresh token currently issued to a user."""
    outstanding_tokens = OutstandingToken.objects.filter(user=user)
    for token in outstanding_tokens.iterator():
        BlacklistedToken.objects.get_or_create(token=token)


def revoke_user_sessions(user):
    """Invalidate refresh tokens and every already-issued access token."""
    revoke_user_refresh_tokens(user)
    User.objects.filter(pk=user.pk).update(
        session_version=models.F('session_version') + 1
    )
    user.refresh_from_db(fields=['session_version'])
