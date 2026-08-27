from application.errors import PermissionDenied
from apps.accounts.models import Role, UserAccount
from apps.people.models import MemberRegistrationApplication


def list_member_registration_applications(*, actor_account_id: int):
    try:
        actor = UserAccount.objects.get(id=actor_account_id)
    except UserAccount.DoesNotExist:
        raise PermissionDenied() from None
    if actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    if not actor.roles.filter(code=Role.Code.OWNER).exists():
        raise PermissionDenied()
    return tuple(
        MemberRegistrationApplication.objects.select_related(
            "reviewed_by", "created_member"
        ).order_by("-created_at", "-id")
    )
