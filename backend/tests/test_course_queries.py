from datetime import timedelta

import pytest
from django.utils import timezone

from application.errors import NotFoundError, PermissionDenied
from application.queries.scheduling import (
    get_course,
    get_venue_availability,
    list_courses,
    list_venue_courses,
)
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def _actor(mobile, role):
    account = UserAccount.objects.create_user(mobile=mobile)
    role_obj, _ = Role.objects.get_or_create(code=role)
    AccountRole.objects.create(account=account, role=role_obj)
    return account


def test_role_scopes_details_status_and_owner_venue_queries() -> None:
    now = timezone.now()
    owner = _actor("13800003300", Role.Code.OWNER)
    coach_account = _actor("13800003301", Role.Code.COACH)
    member_account = _actor("13800003302", Role.Code.MEMBER)
    other = _actor("13800003303", Role.Code.COACH)
    coach = Coach.objects.create(name="教练", account=coach_account)
    other_coach = Coach.objects.create(name="他人", account=other)
    member = Member.objects.create(name="会员", account=member_account, current_coach=coach)
    other_member = Member.objects.create(name="他会员", current_coach=other_coach)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    own = Course.objects.create(coach=coach, member=member, venue=venue,
                                starts_at=now + timedelta(hours=1), ends_at=now + timedelta(hours=2))
    hidden = Course.objects.create(coach=other_coach, member=other_member, venue=venue,
                                   starts_at=now + timedelta(hours=3), ends_at=now + timedelta(hours=4))

    assert {item.id for item in list_courses(actor_account_id=owner.id, now=now)} == {own.id, hidden.id}
    assert [item.id for item in list_courses(actor_account_id=coach_account.id, now=now)] == [own.id]
    assert [item.id for item in list_courses(actor_account_id=member_account.id, now=now)] == [own.id]
    assert get_course(actor_account_id=member_account.id, course_id=own.id, now=now).display_status == "scheduled"
    with pytest.raises(NotFoundError):
        get_course(actor_account_id=member_account.id, course_id=hidden.id, now=now)

    venue_items = list_venue_courses(actor_account_id=owner.id, venue_id=venue.id, now=now)
    assert {item.id for item in venue_items} == {own.id, hidden.id}
    availability = get_venue_availability(actor_account_id=owner.id, venue_id=venue.id,
                                          starts_at=own.ends_at, ends_at=own.ends_at + timedelta(hours=1))
    assert availability.is_available is True
    with pytest.raises(PermissionDenied):
        list_venue_courses(actor_account_id=coach_account.id, venue_id=venue.id, now=now)


def test_disabled_profiles_keep_only_history_and_disabled_account_is_denied() -> None:
    now = timezone.now()
    coach_account = _actor("13800003310", Role.Code.COACH)
    member_account = _actor("13800003311", Role.Code.MEMBER)
    coach = Coach.objects.create(name="教练", account=coach_account, status=Coach.Status.DISABLED)
    member = Member.objects.create(name="会员", account=member_account, current_coach=coach, status=Member.Status.DISABLED)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    old = Course.objects.create(coach=coach, member=member, venue=venue,
                                starts_at=now - timedelta(hours=2), ends_at=now - timedelta(hours=1))
    Course.objects.create(coach=coach, member=member, venue=venue,
                          starts_at=now + timedelta(hours=1), ends_at=now + timedelta(hours=2))
    assert [item.id for item in list_courses(actor_account_id=coach_account.id, now=now)] == [old.id]
    assert [item.id for item in list_courses(actor_account_id=member_account.id, now=now)] == [old.id]
    coach_account.status = UserAccount.Status.DISABLED
    coach_account.save(update_fields=["status"])
    with pytest.raises(PermissionDenied):
        list_courses(actor_account_id=coach_account.id, now=now)


def test_query_dto_uses_explicit_now_at_exact_boundaries_and_cancelled_wins() -> None:
    base = timezone.now()
    owner = _actor("13800003320", Role.Code.OWNER)
    coach = Coach.objects.create(name="教练")
    member = Member.objects.create(name="会员", current_coach=coach)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=base + timedelta(hours=1), ends_at=base + timedelta(hours=2))
    assert get_course(actor_account_id=owner.id, course_id=course.id, now=base).display_status == "scheduled"
    assert get_course(actor_account_id=owner.id, course_id=course.id, now=course.starts_at).display_status == "in_progress"
    assert get_course(actor_account_id=owner.id, course_id=course.id, now=course.ends_at).display_status == "finished"
    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = base
    course.cancelled_by = owner
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by"])
    assert list_courses(actor_account_id=owner.id, now=course.starts_at)[0].display_status == "cancelled"


def test_owner_coach_query_scope_is_union_via_owner_branch() -> None:
    now = timezone.now()
    actor = _actor("13800003330", Role.Code.OWNER)
    coach_role, _ = Role.objects.get_or_create(code=Role.Code.COACH)
    AccountRole.objects.create(account=actor, role=coach_role)
    actor_coach = Coach.objects.create(name="本人教练", account=actor)
    other_coach = Coach.objects.create(name="其他教练")
    member1 = Member.objects.create(name="会员1", current_coach=actor_coach)
    member2 = Member.objects.create(name="会员2", current_coach=other_coach)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    own = Course.objects.create(coach=actor_coach, member=member1, venue=venue,
                                starts_at=now + timedelta(hours=1), ends_at=now + timedelta(hours=2))
    other = Course.objects.create(coach=other_coach, member=member2, venue=venue,
                                  starts_at=now + timedelta(hours=3), ends_at=now + timedelta(hours=4))
    assert {item.id for item in list_courses(actor_account_id=actor.id, now=now)} == {own.id, other.id}
