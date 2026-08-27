import pytest
from datetime import timedelta
from django.utils import timezone

from application.errors import NotFoundError, PermissionDenied
from application.queries.venues import get_venue, list_venues
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def account_with_roles(
    *, mobile: str, roles: tuple[str, ...], active: bool = True
) -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile,
        password="old-password",
    )
    if not active:
        account.status = UserAccount.Status.DISABLED
        account.save(update_fields=["status", "updated_at"])
    for code in roles:
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def venues() -> tuple[Venue, Venue]:
    return (
        Venue.objects.create(
            name="正常场馆",
            address="地址一",
            status=Venue.Status.ACTIVE,
        ),
        Venue.objects.create(
            name="停用场馆",
            address="地址二",
            status=Venue.Status.DISABLED,
        ),
    )


def test_owner_and_owner_coach_see_all_venues_and_details() -> None:
    owner = account_with_roles(mobile="13800000710", roles=(Role.Code.OWNER,))
    owner_coach = account_with_roles(
        mobile="13800000711",
        roles=(Role.Code.OWNER, Role.Code.COACH),
    )
    first, second = venues()

    owner_views = list_venues(actor_account_id=owner.id)
    union_views = list_venues(actor_account_id=owner_coach.id)
    detail = get_venue(actor_account_id=owner.id, venue_id=second.id)

    assert [view.id for view in owner_views] == [first.id, second.id]
    assert [view.id for view in union_views] == [first.id, second.id]
    assert detail.status == Venue.Status.DISABLED
    assert detail.name == "停用场馆"


@pytest.mark.parametrize("role", [Role.Code.COACH, Role.Code.MEMBER])
def test_course_derived_roles_have_empty_scope_without_visible_courses(role: str) -> None:
    actor = account_with_roles(mobile=f"1380000072{len(role)}", roles=(role,))
    venue, _ = venues()

    assert list_venues(actor_account_id=actor.id) == ()
    with pytest.raises(NotFoundError):
        get_venue(actor_account_id=actor.id, venue_id=venue.id)


@pytest.mark.parametrize("role", [Role.Code.COACH, Role.Code.MEMBER])
def test_course_derived_roles_only_see_venues_from_their_visible_courses(role: str) -> None:
    actor = account_with_roles(mobile=f"1380000073{len(role)}", roles=(role,))
    other = account_with_roles(mobile=f"1380000075{len(role)}", roles=(role,))
    coach = Coach.objects.create(
        account=actor if role == Role.Code.COACH else None,
        name="本人教练",
    )
    member = Member.objects.create(
        account=actor if role == Role.Code.MEMBER else None,
        current_coach=coach,
        name="本人会员",
    )
    other_coach = Coach.objects.create(
        account=other if role == Role.Code.COACH else None,
        name="他人教练",
    )
    other_member = Member.objects.create(
        account=other if role == Role.Code.MEMBER else None,
        current_coach=other_coach,
        name="他人会员",
    )
    visible = Venue.objects.create(name="可见馆", address="地址", status="active")
    hidden = Venue.objects.create(name="隐藏馆", address="地址", status="active")
    starts_at = timezone.now() + timedelta(hours=1)
    Course.objects.create(
        coach=coach, member=member, venue=visible,
        starts_at=starts_at, ends_at=starts_at + timedelta(hours=1),
    )
    Course.objects.create(
        coach=other_coach, member=other_member, venue=hidden,
        starts_at=starts_at + timedelta(hours=2),
        ends_at=starts_at + timedelta(hours=3),
    )

    assert [view.id for view in list_venues(actor_account_id=actor.id)] == [visible.id]
    assert get_venue(actor_account_id=actor.id, venue_id=visible.id).id == visible.id
    with pytest.raises(NotFoundError):
        get_venue(actor_account_id=actor.id, venue_id=hidden.id)


@pytest.mark.parametrize("role", [Role.Code.COACH, Role.Code.MEMBER])
def test_disabled_profiles_keep_only_historical_course_venue_visibility(role: str) -> None:
    actor = account_with_roles(mobile=f"1380000076{len(role)}", roles=(role,))
    coach = Coach.objects.create(
        account=actor if role == Role.Code.COACH else None,
        name="停用教练",
        status=Coach.Status.DISABLED if role == Role.Code.COACH else Coach.Status.ACTIVE,
    )
    member = Member.objects.create(
        account=actor if role == Role.Code.MEMBER else None,
        current_coach=coach,
        name="停用会员",
        status=Member.Status.DISABLED if role == Role.Code.MEMBER else Member.Status.ACTIVE,
    )
    historical = Venue.objects.create(name="历史馆", address="地址", status="disabled")
    current = Venue.objects.create(name="当前馆", address="地址", status="active")
    now = timezone.now()
    Course.objects.create(
        coach=coach, member=member, venue=historical,
        starts_at=now - timedelta(hours=2), ends_at=now - timedelta(hours=1),
    )
    Course.objects.create(
        coach=coach, member=member, venue=current,
        starts_at=now + timedelta(hours=1), ends_at=now + timedelta(hours=2),
    )

    assert [view.id for view in list_venues(actor_account_id=actor.id)] == [historical.id]


def test_disabled_actor_is_denied() -> None:
    actor = account_with_roles(
        mobile="13800000740",
        roles=(Role.Code.OWNER,),
        active=False,
    )

    with pytest.raises(PermissionDenied):
        list_venues(actor_account_id=actor.id)
