from datetime import datetime, timedelta, timezone

import pytest
from django.db import transaction

from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.scheduling.selectors import (
    course_for_scope,
    courses_for_scope,
    courses_for_venue,
    has_scheduled_overlap,
    has_unfinished_course,
    locked_coaches,
    locked_courses,
    locked_members,
    locked_venues,
    venue_is_available,
)
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db
UTC = timezone.utc
NOW = datetime(2026, 8, 10, 8, tzinfo=UTC)


def _resources(suffix: str = "") -> tuple[Coach, Member, Venue]:
    coach = Coach.objects.create(name=f"教练{suffix}")
    member = Member.objects.create(name=f"会员{suffix}", current_coach=coach)
    venue = Venue.objects.create(name=f"场馆{suffix}", address="测试地址", status="active")
    return coach, member, venue


def _course(
    *,
    coach: Coach,
    member: Member,
    venue: Venue,
    starts_at: datetime,
    duration: timedelta = timedelta(hours=1),
    cancelled: bool = False,
) -> Course:
    values = {
        "coach": coach,
        "member": member,
        "venue": venue,
        "starts_at": starts_at,
        "ends_at": starts_at + duration,
    }
    if cancelled:
        from apps.accounts.models import UserAccount

        actor = UserAccount.objects.create_user(mobile=f"139{Course.objects.count():08d}")
        values.update(
            schedule_status=Course.ScheduleStatus.CANCELLED,
            cancelled_at=NOW,
            cancelled_by=actor,
        )
    return Course.objects.create(**values)


def test_lock_selectors_deduplicate_and_return_each_type_in_id_order() -> None:
    first_coach, first_member, first_venue = _resources("甲")
    second_coach, second_member, second_venue = _resources("乙")
    first_course = _course(
        coach=first_coach, member=first_member, venue=first_venue, starts_at=NOW
    )
    second_course = _course(
        coach=second_coach, member=second_member, venue=second_venue, starts_at=NOW
    )

    with transaction.atomic():
        assert [item.id for item in locked_courses(course_ids=[second_course.id, first_course.id, second_course.id])] == [first_course.id, second_course.id]
        assert [item.id for item in locked_coaches(coach_ids=[second_coach.id, first_coach.id, second_coach.id])] == [first_coach.id, second_coach.id]
        assert [item.id for item in locked_members(member_ids=[second_member.id, first_member.id, second_member.id])] == [first_member.id, second_member.id]
        assert [item.id for item in locked_venues(venue_ids=[second_venue.id, first_venue.id, second_venue.id])] == [first_venue.id, second_venue.id]


def test_overlap_uses_any_resource_half_open_intervals_and_excludes_self() -> None:
    coach, member, venue = _resources("甲")
    other_coach, other_member, other_venue = _resources("乙")
    course = _course(coach=coach, member=member, venue=venue, starts_at=NOW)

    assert has_scheduled_overlap(starts_at=NOW + timedelta(minutes=30), ends_at=NOW + timedelta(hours=2), coach_id=coach.id)
    assert has_scheduled_overlap(starts_at=NOW + timedelta(minutes=30), ends_at=NOW + timedelta(hours=2), member_id=member.id)
    assert has_scheduled_overlap(starts_at=NOW + timedelta(minutes=30), ends_at=NOW + timedelta(hours=2), venue_id=venue.id)
    assert not has_scheduled_overlap(starts_at=NOW + timedelta(hours=1), ends_at=NOW + timedelta(hours=2), coach_id=coach.id)
    assert not has_scheduled_overlap(starts_at=NOW - timedelta(hours=1), ends_at=NOW, member_id=member.id)
    assert not has_scheduled_overlap(
        starts_at=NOW + timedelta(minutes=30),
        ends_at=NOW + timedelta(hours=2),
        coach_id=coach.id,
        exclude_course_id=course.id,
    )
    assert not has_scheduled_overlap(
        starts_at=NOW + timedelta(minutes=30),
        ends_at=NOW + timedelta(hours=2),
        coach_id=other_coach.id,
        member_id=other_member.id,
        venue_id=other_venue.id,
    )


@pytest.mark.parametrize("matching_resource", ["coach", "member", "venue"])
def test_overlap_matches_when_exactly_one_of_three_resources_matches(
    matching_resource,
) -> None:
    coach, member, venue = _resources("课程")
    other_coach, other_member, other_venue = _resources("请求")
    _course(coach=coach, member=member, venue=venue, starts_at=NOW)
    resource_ids = {
        "coach_id": other_coach.id,
        "member_id": other_member.id,
        "venue_id": other_venue.id,
    }
    resource_ids[f"{matching_resource}_id"] = {
        "coach": coach.id,
        "member": member.id,
        "venue": venue.id,
    }[matching_resource]

    assert has_scheduled_overlap(
        starts_at=NOW + timedelta(minutes=30),
        ends_at=NOW + timedelta(hours=2),
        **resource_ids,
    )


def test_cancelled_courses_do_not_occupy_resources_or_block_availability() -> None:
    coach, member, venue = _resources("取消")
    _course(coach=coach, member=member, venue=venue, starts_at=NOW, cancelled=True)

    assert not has_scheduled_overlap(
        starts_at=NOW, ends_at=NOW + timedelta(hours=1),
        coach_id=coach.id, member_id=member.id, venue_id=venue.id,
    )
    assert venue_is_available(
        venue_id=venue.id, starts_at=NOW, ends_at=NOW + timedelta(hours=1)
    )
    assert not has_unfinished_course(
        now=NOW, coach_id=coach.id, member_id=member.id, venue_id=venue.id
    )


def test_unfinished_selector_includes_in_progress_and_future_but_not_finished() -> None:
    coach, member, venue = _resources("守卫")
    _course(coach=coach, member=member, venue=venue, starts_at=NOW - timedelta(minutes=30))
    assert has_unfinished_course(now=NOW, member_id=member.id)

    Course.objects.all().delete()
    _course(coach=coach, member=member, venue=venue, starts_at=NOW - timedelta(hours=1))
    assert not has_unfinished_course(now=NOW, member_id=member.id)


def test_course_scope_is_shared_by_list_and_detail_with_stable_ordering() -> None:
    coach, member, venue = _resources("本人")
    other_coach, other_member, other_venue = _resources("他人")
    earlier = _course(coach=coach, member=member, venue=venue, starts_at=NOW - timedelta(hours=2))
    later = _course(coach=coach, member=member, venue=venue, starts_at=NOW + timedelta(hours=2))
    hidden = _course(coach=other_coach, member=other_member, venue=other_venue, starts_at=NOW)

    scoped = courses_for_scope(
        role_codes={"coach"}, coach_id=coach.id, member_id=None,
        coach_is_active=True, member_is_active=False, now=NOW,
    )
    assert list(scoped.values_list("id", flat=True)) == [later.id, earlier.id]
    assert course_for_scope(
        course_id=earlier.id, role_codes={"coach"}, coach_id=coach.id,
        member_id=None, coach_is_active=True, member_is_active=False, now=NOW,
    ) == earlier
    assert course_for_scope(
        course_id=hidden.id, role_codes={"coach"}, coach_id=coach.id,
        member_id=None, coach_is_active=True, member_is_active=False, now=NOW,
    ) is None


def test_active_member_scope_lists_own_courses_and_hides_other_details() -> None:
    coach, member, venue = _resources("本人会员")
    other_coach, other_member, other_venue = _resources("其他会员")
    own = _course(coach=coach, member=member, venue=venue, starts_at=NOW)
    hidden = _course(
        coach=other_coach,
        member=other_member,
        venue=other_venue,
        starts_at=NOW + timedelta(hours=1),
    )

    scoped = courses_for_scope(
        role_codes={"member"},
        coach_id=None,
        member_id=member.id,
        coach_is_active=False,
        member_is_active=True,
        now=NOW,
    )
    assert list(scoped.values_list("id", flat=True)) == [own.id]
    assert course_for_scope(
        course_id=own.id,
        role_codes={"member"},
        coach_id=None,
        member_id=member.id,
        coach_is_active=False,
        member_is_active=True,
        now=NOW,
    ) == own
    assert course_for_scope(
        course_id=hidden.id,
        role_codes={"member"},
        coach_id=None,
        member_id=member.id,
        coach_is_active=False,
        member_is_active=True,
        now=NOW,
    ) is None


@pytest.mark.parametrize(("role", "profile_kind"), [("coach", "coach"), ("member", "member")])
def test_disabled_profiles_only_keep_finished_and_cancelled_history(role, profile_kind) -> None:
    coach, member, venue = _resources(role)
    finished = _course(coach=coach, member=member, venue=venue, starts_at=NOW - timedelta(hours=2))
    in_progress = _course(coach=coach, member=member, venue=venue, starts_at=NOW - timedelta(minutes=30))
    future = _course(coach=coach, member=member, venue=venue, starts_at=NOW + timedelta(hours=2))
    cancelled = _course(coach=coach, member=member, venue=venue, starts_at=NOW + timedelta(hours=4), cancelled=True)

    ids = set(courses_for_scope(
        role_codes={role},
        coach_id=coach.id if profile_kind == "coach" else None,
        member_id=member.id if profile_kind == "member" else None,
        coach_is_active=False,
        member_is_active=False,
        now=NOW,
    ).values_list("id", flat=True))
    assert ids == {finished.id, cancelled.id}
    assert in_progress.id not in ids
    assert future.id not in ids


def test_owner_union_sees_all_and_venue_courses_have_stable_order() -> None:
    coach, member, venue = _resources("全部")
    first = _course(coach=coach, member=member, venue=venue, starts_at=NOW)
    second = _course(coach=coach, member=member, venue=venue, starts_at=NOW)

    assert list(courses_for_scope(
        role_codes={"owner", "coach"}, coach_id=None, member_id=None,
        coach_is_active=False, member_is_active=False, now=NOW,
    ).values_list("id", flat=True)) == [second.id, first.id]
    assert list(courses_for_venue(venue_id=venue.id).values_list("id", flat=True)) == [second.id, first.id]
