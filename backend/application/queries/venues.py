from dataclasses import dataclass

from django.utils import timezone

from application.errors import NotFoundError, PermissionDenied
from apps.accounts.models import Role, UserAccount
from apps.accounts.policies import account_is_active
from apps.people.models import Coach, Member
from apps.people.selectors import coach_for_account, member_for_account
from apps.scheduling.selectors import courses_for_scope
from apps.venues.models import Venue


@dataclass(frozen=True, slots=True)
class VenueView:
    id: int
    name: str
    image: str
    address: str
    location_info: str
    contact: str
    status: str


def _view(venue: Venue) -> VenueView:
    return VenueView(
        id=venue.id,
        name=venue.name,
        image=venue.image,
        address=venue.address,
        location_info=venue.location_info,
        contact=venue.contact,
        status=venue.status,
    )


def _actor_roles(actor_account_id: int) -> set[str]:
    try:
        actor = UserAccount.objects.get(id=actor_account_id)
    except UserAccount.DoesNotExist:
        raise PermissionDenied() from None
    if not account_is_active(status=actor.status):
        raise PermissionDenied()
    return set(actor.roles.values_list("code", flat=True))


def list_venues(*, actor_account_id: int) -> tuple[VenueView, ...]:
    roles = _actor_roles(actor_account_id)
    if Role.Code.OWNER in roles:
        return tuple(_view(venue) for venue in Venue.objects.order_by("id"))
    if Role.Code.COACH in roles or Role.Code.MEMBER in roles:
        coach = coach_for_account(account_id=actor_account_id)
        member = member_for_account(account_id=actor_account_id)
        visible_courses = courses_for_scope(
            role_codes=roles,
            coach_id=coach.id if coach else None,
            member_id=member.id if member else None,
            coach_is_active=bool(coach and coach.status == Coach.Status.ACTIVE),
            member_is_active=bool(member and member.status == Member.Status.ACTIVE),
            now=timezone.now(),
        )
        venue_ids = visible_courses.order_by().values("venue_id")
        return tuple(
            _view(venue)
            for venue in Venue.objects.filter(id__in=venue_ids).order_by("id")
        )
    raise PermissionDenied()


def get_venue(*, actor_account_id: int, venue_id: int) -> VenueView:
    visible = {venue.id: venue for venue in list_venues(actor_account_id=actor_account_id)}
    try:
        return visible[venue_id]
    except KeyError:
        raise NotFoundError(details={"resource": "venue", "id": venue_id}) from None
