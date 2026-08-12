from collections.abc import Collection

from django.db.models import QuerySet

from apps.venues.models import Venue


def locked_venues(*, venue_ids: Collection[int]) -> tuple[Venue, ...]:
    """Lock venues in canonical ID order; caller owns the transaction."""
    return tuple(
        Venue.objects.select_for_update()
        .filter(id__in=sorted(set(venue_ids)))
        .order_by("id")
    )


def get_venue(*, venue_id: int) -> Venue:
    return Venue.objects.get(pk=venue_id)


def list_venues(*, status: str | None = None) -> QuerySet[Venue]:
    venues = Venue.objects.all()
    if status is not None:
        venues = venues.filter(status=status)
    return venues
