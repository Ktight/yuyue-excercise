"""Organization visibility queries for V2 HTTP use cases."""

from django.db.models import Prefetch

from application.errors import PermissionDenied
from apps.accounts.models import UserAccount
from apps.venues.models import Company, Room, Store


def visible_companies(actor: UserAccount):
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return Company.objects.all()
    if actor.platform_role in {
        UserAccount.PlatformRole.COMPANY_ADMIN,
        UserAccount.PlatformRole.STORE_MANAGER,
    }:
        return Company.objects.filter(id=actor.company_id)
    raise PermissionDenied()


def visible_stores(actor: UserAccount):
    stores = Store.objects.select_related("company").prefetch_related(Prefetch(
        "rooms", queryset=Room.objects.order_by("id"), to_attr="ordered_rooms",
    ))
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return stores
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return stores.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return stores.filter(id=actor.primary_store_id)
    if actor.platform_role in {
        UserAccount.PlatformRole.TRAINER,
        UserAccount.PlatformRole.STUDENT,
    }:
        return stores.filter(company_id=actor.company_id, status=Store.Status.ACTIVE)
    raise PermissionDenied()


def visible_rooms(actor: UserAccount):
    rooms = Room.objects.select_related("store", "store__company")
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return rooms
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return rooms.filter(store__company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return rooms.filter(store_id=actor.primary_store_id)
    if actor.platform_role in {
        UserAccount.PlatformRole.TRAINER,
        UserAccount.PlatformRole.STUDENT,
    }:
        return rooms.filter(store__company_id=actor.company_id, status=Room.Status.ACTIVE)
    raise PermissionDenied()
