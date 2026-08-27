import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.recorder import MigrationRecorder

from apps.venues.models import Venue
from apps.venues.selectors import get_venue, list_venues


pytestmark = pytest.mark.django_db


def test_venue_persists_its_profile_and_timestamps() -> None:
    venue = Venue.objects.create(
        name="静安馆",
        address="上海市静安区测试路 1 号",
        location_info="地铁 2 号线 1 号口",
        contact="021-12345678",
        status=Venue.Status.ACTIVE,
    )

    venue.refresh_from_db()

    assert venue.name == "静安馆"
    assert venue.address == "上海市静安区测试路 1 号"
    assert venue.location_info == "地铁 2 号线 1 号口"
    assert venue.contact == "021-12345678"
    assert venue.status == Venue.Status.ACTIVE
    assert venue.created_at is not None
    assert venue.updated_at is not None


def test_venue_optional_profile_fields_default_to_blank() -> None:
    venue = Venue.objects.create(
        name="徐汇馆",
        address="上海市徐汇区测试路 2 号",
        status=Venue.Status.ACTIVE,
    )

    assert venue.location_info == ""
    assert venue.contact == ""


def test_venue_names_are_not_unique() -> None:
    Venue.objects.create(
        name="共享名称",
        address="地址一",
        status=Venue.Status.ACTIVE,
    )

    duplicate_name = Venue.objects.create(
        name="共享名称",
        address="地址二",
        status=Venue.Status.DISABLED,
    )

    assert duplicate_name.pk is not None


@pytest.mark.parametrize("status", ["unknown", ""])
def test_venue_status_constraint_rejects_unsupported_values(status: str) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        Venue.objects.create(name="非法状态馆", address="测试地址", status=status)


def test_venue_schema_matches_the_frozen_data_model() -> None:
    assert Venue.Status.values == ["active", "disabled"]
    assert Venue._meta.get_field("name").max_length == 200
    assert Venue._meta.get_field("name").unique is False
    assert Venue._meta.get_field("address").max_length == 500
    assert Venue._meta.get_field("location_info").max_length == 500
    assert Venue._meta.get_field("contact").max_length == 100
    assert {constraint.name for constraint in Venue._meta.constraints} == {
        "venues_venue_status_valid"
    }
    assert {index.name for index in Venue._meta.indexes} == {
        "venues_venue_status_idx"
    }


def test_venue_initial_migration_is_applied_to_the_isolated_test_database() -> None:
    applied = MigrationRecorder(connection).applied_migrations()

    assert ("venues", "0001_initial") in applied
    assert Venue._meta.db_table in connection.introspection.table_names()


def test_venue_selectors_get_and_filter_venue_owned_data() -> None:
    active = Venue.objects.create(
        name="正常馆",
        address="地址一",
        status=Venue.Status.ACTIVE,
    )
    Venue.objects.create(
        name="停用馆",
        address="地址二",
        status=Venue.Status.DISABLED,
    )

    selected = get_venue(venue_id=active.pk)
    active_ids = set(
        list_venues(status=Venue.Status.ACTIVE).values_list("id", flat=True)
    )

    assert selected == active
    assert active_ids == {active.pk}
