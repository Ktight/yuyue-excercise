import pytest
from datetime import timedelta
from django.utils import timezone

from application.commands.venues import create_venue, set_venue_status, update_venue
from application.errors import ConflictError, PermissionDenied, ValidationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def account_with_roles(*, mobile: str, roles: tuple[str, ...]) -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile,
        password="old-password",
    )
    for code in roles:
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def test_owner_coach_union_creates_and_updates_venue() -> None:
    actor = account_with_roles(
        mobile="13800000700",
        roles=(Role.Code.OWNER, Role.Code.COACH),
    )

    venue = create_venue(
        actor_account_id=actor.id,
        name="  东馆  ",
        address="  中山路 1 号  ",
        location_info="二楼",
        contact="010-12345678",
    )
    updated = update_venue(
        actor_account_id=actor.id,
        venue_id=venue.id,
        name="西馆",
        contact="010-87654321",
    )

    assert venue.status == Venue.Status.ACTIVE
    assert updated.name == "西馆"
    assert updated.address == "中山路 1 号"
    assert updated.location_info == "二楼"
    assert updated.contact == "010-87654321"


def test_non_owner_cannot_write_and_failure_leaves_no_venue() -> None:
    coach = account_with_roles(mobile="13800000701", roles=(Role.Code.COACH,))

    with pytest.raises(PermissionDenied):
        create_venue(
            actor_account_id=coach.id,
            name="未授权场馆",
            address="测试地址",
        )

    assert Venue.objects.count() == 0


def test_required_fields_and_status_validation_are_stable() -> None:
    owner = account_with_roles(mobile="13800000702", roles=(Role.Code.OWNER,))

    with pytest.raises(ValidationError) as required:
        create_venue(actor_account_id=owner.id, name=" ", address="测试地址")

    venue = create_venue(
        actor_account_id=owner.id,
        name="北馆",
        address="测试地址",
    )
    with pytest.raises(ValidationError) as invalid_status:
        set_venue_status(
            actor_account_id=owner.id,
            venue_id=venue.id,
            status="unknown",
        )
    with pytest.raises(ConflictError) as unchanged:
        set_venue_status(
            actor_account_id=owner.id,
            venue_id=venue.id,
            status=Venue.Status.ACTIVE,
        )

    assert required.value.details == {"field": "name", "code": "required"}
    assert invalid_status.value.details == {
        "field": "status",
        "code": "invalid_choice",
    }
    assert unchanged.value.code == "venue_status_unchanged"


def test_disable_and_reenable_without_unfinished_course() -> None:
    owner = account_with_roles(mobile="13800000703", roles=(Role.Code.OWNER,))
    venue = Venue.objects.create(
        name="南馆",
        address="测试地址",
        status=Venue.Status.ACTIVE,
    )

    set_venue_status(
        actor_account_id=owner.id,
        venue_id=venue.id,
        status=Venue.Status.DISABLED,
    )
    set_venue_status(
        actor_account_id=owner.id,
        venue_id=venue.id,
        status=Venue.Status.ACTIVE,
    )

    venue.refresh_from_db()
    assert venue.status == Venue.Status.ACTIVE


def test_unfinished_course_blocks_venue_disable_and_rolls_back() -> None:
    owner = account_with_roles(mobile="13800000704", roles=(Role.Code.OWNER,))
    venue = Venue.objects.create(
        name="课程场馆",
        address="测试地址",
        status=Venue.Status.ACTIVE,
    )

    coach = Coach.objects.create(name="教练")
    member = Member.objects.create(name="会员", current_coach=coach)
    starts_at = timezone.now() + timedelta(hours=1)
    Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=1),
    )

    with pytest.raises(ConflictError) as raised:
        set_venue_status(
            actor_account_id=owner.id,
            venue_id=venue.id,
            status=Venue.Status.DISABLED,
        )

    venue.refresh_from_db()
    assert venue.status == Venue.Status.ACTIVE
    assert raised.value.code == "unfinished_course_exists"
    assert raised.value.details == {
        "operation": "disable_venue",
        "target_type": "venue",
        "target_id": venue.id,
    }


@pytest.mark.parametrize("course_kind", ["finished", "cancelled"])
def test_finished_and_cancelled_courses_do_not_block_venue_disable(course_kind) -> None:
    owner = account_with_roles(mobile=f"1380000071{len(course_kind)}", roles=(Role.Code.OWNER,))
    venue = Venue.objects.create(name="历史馆", address="地址", status="active")
    coach = Coach.objects.create(name="教练")
    member = Member.objects.create(name="会员", current_coach=coach)
    starts_at = timezone.now() - timedelta(hours=2)
    values = {}
    if course_kind == "cancelled":
        values = {
            "schedule_status": Course.ScheduleStatus.CANCELLED,
            "cancelled_at": timezone.now(),
            "cancelled_by": owner,
        }
    Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=starts_at, ends_at=starts_at + timedelta(hours=1), **values,
    )

    assert set_venue_status(
        actor_account_id=owner.id,
        venue_id=venue.id,
        status=Venue.Status.DISABLED,
    ).status == Venue.Status.DISABLED
