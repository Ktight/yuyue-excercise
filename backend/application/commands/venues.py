from django.db import transaction

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.pre_course_guard import require_unfinished_course_selector
from apps.accounts.models import Role, UserAccount
from apps.accounts.policies import account_is_active
from apps.accounts.selectors import locked_accounts, locked_roles
from apps.venues.models import Venue
from apps.venues.rules import is_supported_venue_status
from apps.venues.selectors import locked_venues


def _locked_actor(actor_account_id: int) -> UserAccount:
    accounts = locked_accounts(account_ids=[actor_account_id])
    if not accounts:
        raise PermissionDenied()
    return accounts[0]


def _require_owner(actor: UserAccount) -> None:
    if not account_is_active(status=actor.status):
        raise PermissionDenied()
    if Role.Code.OWNER not in actor.roles.values_list("code", flat=True):
        raise PermissionDenied()


def _locked_venue(venue_id: int) -> Venue:
    venues = locked_venues(venue_ids=[venue_id])
    if not venues:
        raise NotFoundError(details={"resource": "venue", "id": venue_id})
    return venues[0]


def _required_text(*, field: str, value: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValidationError(details={"field": field, "code": "required"})
    return normalized


@transaction.atomic
def create_venue(
    *,
    actor_account_id: int,
    name: str,
    address: str,
    image: str = "",
    location_info: str = "",
    contact: str = "",
) -> Venue:
    actor = _locked_actor(actor_account_id)
    locked_roles(codes=[Role.Code.OWNER])
    _require_owner(actor)
    return Venue.objects.create(
        name=_required_text(field="name", value=name),
        image=image,
        address=_required_text(field="address", value=address),
        location_info=location_info,
        contact=contact,
        status=Venue.Status.ACTIVE,
    )


@transaction.atomic
def update_venue(
    *,
    actor_account_id: int,
    venue_id: int,
    name: str | None = None,
    image: str | None = None,
    address: str | None = None,
    location_info: str | None = None,
    contact: str | None = None,
) -> Venue:
    actor = _locked_actor(actor_account_id)
    locked_roles(codes=[Role.Code.OWNER])
    _require_owner(actor)
    venue = _locked_venue(venue_id)
    values = {
        "name": name,
        "image": image,
        "address": address,
        "location_info": location_info,
        "contact": contact,
    }
    changed: list[str] = []
    for field, value in values.items():
        if value is None:
            continue
        if field in {"name", "address"}:
            value = _required_text(field=field, value=value)
        setattr(venue, field, value)
        changed.append(field)
    if changed:
        venue.save(update_fields=[*changed, "updated_at"])
    return venue


@transaction.atomic
def set_venue_status(
    *, actor_account_id: int, venue_id: int, status: str
) -> Venue:
    actor = _locked_actor(actor_account_id)
    locked_roles(codes=[Role.Code.OWNER])
    _require_owner(actor)
    venue = _locked_venue(venue_id)
    if not is_supported_venue_status(status):
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})
    if venue.status == status:
        raise ConflictError(
            code="venue_status_unchanged",
            message="场馆已经是请求的状态。",
        )
    if status == Venue.Status.DISABLED:
        require_unfinished_course_selector(
            operation="disable_venue",
            target_type="venue",
            target_id=venue.id,
        )
    venue.status = status
    venue.save(update_fields=["status", "updated_at"])
    return venue
