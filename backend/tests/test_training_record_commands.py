from datetime import timedelta

import pytest
from django.db import IntegrityError
from django.utils import timezone

import application.commands.training as training_commands
from application.commands.training import create_training_record, update_training_record
from application.errors import ConflictError, PermissionDenied, ValidationError
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def fixed_roles():
    for code in (Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER):
        Role.objects.get_or_create(code=code)


def account(mobile, *roles, status=UserAccount.Status.ACTIVE):
    result = UserAccount.objects.create_user(
        mobile=mobile,
        password="Training-record-password-42",
        status=status,
    )
    for code in roles:
        AccountRole.objects.create(account=result, role=Role.objects.get(code=code))
    return result


def course_parts(prefix=1, *, starts_at=None, coach_status=Coach.Status.ACTIVE):
    coach_account = account(f"139390{prefix:05d}", Role.Code.COACH)
    coach = Coach.objects.create(
        account=coach_account,
        name=f"教练-{prefix}",
        status=coach_status,
    )
    member = Member.objects.create(name=f"会员-{prefix}", current_coach=coach)
    venue = Venue.objects.create(name=f"场馆-{prefix}", address="地址", status="active")
    starts = starts_at or (timezone.now() - timedelta(hours=1))
    course = Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=starts,
        ends_at=starts + timedelta(hours=1),
    )
    return coach_account, coach, member, venue, course


def content(**overrides):
    values = {
        "action_teaching": " 动作教学 ",
        "exercise_rationale": " 运动思路 ",
        "diet_guidance": " 饮食指导 ",
        "completion_notes": " 完成情况 ",
        "follow_up_advice": " 后续建议 ",
    }
    values.update(overrides)
    return values


def test_course_coach_can_create_record_at_exact_start_with_trimmed_content():
    exact_now = timezone.now()
    actor, _, _, _, course = course_parts(1, starts_at=exact_now)

    record = create_training_record(
        actor_account_id=actor.id,
        course_id=course.id,
        clock=lambda: exact_now,
        **content(),
    )

    record.refresh_from_db()
    assert record.course_id == course.id
    assert record.action_teaching == "动作教学"
    assert record.exercise_rationale == "运动思路"
    assert record.diet_guidance == "饮食指导"
    assert record.completion_notes == "完成情况"
    assert record.follow_up_advice == "后续建议"


def test_course_coach_can_create_one_record_for_each_course_participant():
    actor, coach, primary, _, course = course_parts(101)
    secondary = Member.objects.create(name="会员-102", current_coach=coach)
    course.participants.add(primary, secondary)

    primary_record = create_training_record(
        actor_account_id=actor.id,
        course_id=course.id,
        member_id=primary.id,
        **content(action_teaching="主会员动作"),
    )
    secondary_record = create_training_record(
        actor_account_id=actor.id,
        course_id=course.id,
        member_id=secondary.id,
        **content(action_teaching="第二会员动作"),
    )

    assert primary_record.member_id == primary.id
    assert secondary_record.member_id == secondary.id
    assert TrainingRecord.objects.filter(course=course).count() == 2

    with pytest.raises(ConflictError) as duplicate:
        create_training_record(
            actor_account_id=actor.id,
            course_id=course.id,
            member_id=primary.id,
            **content(),
        )
    assert duplicate.value.code == "training_record_already_exists"


def test_future_course_is_rejected_at_the_exact_boundary_without_a_write():
    starts_at = timezone.now() + timedelta(hours=1)
    actor, _, _, _, course = course_parts(2, starts_at=starts_at)

    with pytest.raises(ConflictError) as caught:
        create_training_record(
            actor_account_id=actor.id,
            course_id=course.id,
            clock=lambda: starts_at - timedelta(microseconds=1),
            **content(),
        )

    assert caught.value.code == "course_not_started"
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_cancelled_course_is_rejected_without_a_write():
    actor, _, _, _, course = course_parts(3)
    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = timezone.now()
    course.cancelled_by = account("13939900003", Role.Code.OWNER)
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by"])

    with pytest.raises(ConflictError) as caught:
        create_training_record(
            actor_account_id=actor.id,
            course_id=course.id,
            **content(),
        )

    assert caught.value.code == "course_cancelled"
    assert not TrainingRecord.objects.filter(course=course).exists()


@pytest.mark.parametrize("actor_kind", ["owner", "member", "other_coach", "owner_coach_other"])
def test_non_course_coach_cannot_create_record(actor_kind):
    _, _, member, _, course = course_parts(10)
    if actor_kind == "owner":
        actor = account("13939900010", Role.Code.OWNER)
    elif actor_kind == "member":
        actor = account("13939900011", Role.Code.MEMBER)
        member.account = actor
        member.save(update_fields=["account"])
    else:
        roles = (Role.Code.COACH,) if actor_kind == "other_coach" else (Role.Code.OWNER, Role.Code.COACH)
        actor = account("13939900012" if actor_kind == "other_coach" else "13939900013", *roles)
        Coach.objects.create(account=actor, name="其他教练")

    with pytest.raises(PermissionDenied) as caught:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())

    assert caught.value.code == "permission_denied"
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_disabled_account_and_disabled_coach_have_stable_errors():
    actor, coach, _, _, course = course_parts(20)
    actor.status = UserAccount.Status.DISABLED
    actor.save(update_fields=["status"])
    with pytest.raises(PermissionDenied) as inactive_account:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())
    assert inactive_account.value.code == "permission_denied"

    actor.status = UserAccount.Status.ACTIVE
    actor.save(update_fields=["status"])
    coach.status = Coach.Status.DISABLED
    coach.save(update_fields=["status"])
    with pytest.raises(ConflictError) as inactive_profile:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())
    assert inactive_profile.value.code == "profile_inactive"
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_existing_record_returns_stable_conflict():
    actor, _, _, _, course = course_parts(21)
    existing = TrainingRecord.objects.create(course=course, action_teaching="已有")

    with pytest.raises(ConflictError) as caught:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())

    assert caught.value.code == "training_record_already_exists"
    assert TrainingRecord.objects.get(course=course) == existing


def test_original_course_coach_can_patch_finished_record_after_member_reassignment():
    actor, _, member, _, course = course_parts(30)
    record = TrainingRecord.objects.create(
        course=course,
        action_teaching="原动作",
        completion_notes="原完成情况",
    )
    other = Coach.objects.create(name="新教练")
    member.current_coach = other
    member.save(update_fields=["current_coach"])

    result = update_training_record(
        actor_account_id=actor.id,
        record_id=record.id,
        completion_notes="  新完成情况  ",
    )

    result.refresh_from_db()
    assert result.action_teaching == "原动作"
    assert result.completion_notes == "新完成情况"


def test_failed_patch_does_not_partially_write():
    actor, _, _, _, course = course_parts(31)
    record = TrainingRecord.objects.create(
        course=course,
        action_teaching="保留动作",
        completion_notes="保留完成情况",
    )

    with pytest.raises(ValidationError) as caught:
        update_training_record(
            actor_account_id=actor.id,
            record_id=record.id,
            action_teaching="   ",
            completion_notes="不应保存",
        )

    assert caught.value.code == "invalid_training_record_content"
    record.refresh_from_db()
    assert record.action_teaching == "保留动作"
    assert record.completion_notes == "保留完成情况"


def test_real_course_unique_conflict_is_converted_to_stable_error(monkeypatch):
    actor, _, _, _, course = course_parts(40)
    existing = TrainingRecord.objects.create(course=course, action_teaching="已有")
    monkeypatch.setattr(training_commands, "training_record_for_course", lambda **_: None)

    with pytest.raises(ConflictError) as caught:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())

    assert caught.value.code == "training_record_already_exists"
    assert list(TrainingRecord.objects.filter(course=course)) == [existing]


def test_unknown_integrity_error_propagates_and_rolls_back(monkeypatch):
    actor, _, _, _, course = course_parts(41)
    unknown = IntegrityError("unknown database constraint")

    def fail_create(**_):
        raise unknown

    monkeypatch.setattr(TrainingRecord.objects, "create", fail_create)
    with pytest.raises(IntegrityError) as caught:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())

    assert caught.value is unknown
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_other_unique_constraint_is_not_misclassified(monkeypatch):
    actor, _, _, _, course = course_parts(48)

    def fail_create(**_):
        if training_commands.connection.vendor == "sqlite":
            raise IntegrityError(
                "UNIQUE constraint failed: "
                "training_trainingrecord.course_id, training_trainingrecord.id"
            )

        class Diagnostics:
            table_name = "training_trainingrecord"
            constraint_name = "training_trainingrecord_other_key"

        class DatabaseCause(Exception):
            sqlstate = "23505"
            diag = Diagnostics()

        raise IntegrityError("other unique constraint") from DatabaseCause()

    monkeypatch.setattr(TrainingRecord.objects, "create", fail_create)
    with pytest.raises(IntegrityError) as caught:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())

    if training_commands.connection.vendor == "sqlite":
        assert str(caught.value) == (
            "UNIQUE constraint failed: "
            "training_trainingrecord.course_id, training_trainingrecord.id"
        )
    else:
        assert caught.value.__cause__.diag.constraint_name == (
            "training_trainingrecord_other_key"
        )
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_create_locks_account_course_coach_member_then_samples_clock(monkeypatch):
    now = timezone.now()
    actor, _, _, _, course = course_parts(42, starts_at=now)
    calls = []

    for name in ("locked_accounts", "locked_courses", "locked_coaches", "locked_members"):
        original = getattr(training_commands, name)
        def observed(*, _name=name, _original=original, **kwargs):
            calls.append(_name)
            return _original(**kwargs)
        monkeypatch.setattr(training_commands, name, observed)

    create_training_record(
        actor_account_id=actor.id,
        course_id=course.id,
        clock=lambda: (calls.append("clock"), now)[1],
        **content(),
    )
    assert calls == [
        "locked_accounts",
        "locked_courses",
        "locked_coaches",
        "locked_members",
        "clock",
    ]


def test_update_locks_account_course_coach_record_in_fixed_order(monkeypatch):
    actor, _, _, _, course = course_parts(43)
    record = TrainingRecord.objects.create(course=course, action_teaching="已有")
    calls = []
    for name in ("locked_accounts", "locked_courses", "locked_coaches", "locked_training_records"):
        original = getattr(training_commands, name)
        def observed(*, _name=name, _original=original, **kwargs):
            calls.append(_name)
            return _original(**kwargs)
        monkeypatch.setattr(training_commands, name, observed)

    update_training_record(actor_account_id=actor.id, record_id=record.id, action_teaching="更新")
    assert calls == ["locked_accounts", "locked_courses", "locked_coaches", "locked_training_records"]


def test_account_disabled_in_locked_snapshot_is_rejected(monkeypatch):
    actor, _, _, _, course = course_parts(44)
    original = training_commands.locked_accounts

    def disable_after_lock(**kwargs):
        accounts = original(**kwargs)
        UserAccount.objects.filter(id=actor.id).update(status=UserAccount.Status.DISABLED)
        accounts[0].refresh_from_db()
        return accounts

    monkeypatch.setattr(training_commands, "locked_accounts", disable_after_lock)
    with pytest.raises(PermissionDenied) as caught:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())
    assert caught.value.code == "permission_denied"
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_coach_disabled_in_locked_snapshot_is_rejected(monkeypatch):
    actor, coach, _, _, course = course_parts(45)
    original = training_commands.locked_coaches

    def disable_after_lock(**kwargs):
        coaches = original(**kwargs)
        Coach.objects.filter(id=coach.id).update(status=Coach.Status.DISABLED)
        coaches[0].refresh_from_db()
        return coaches

    monkeypatch.setattr(training_commands, "locked_coaches", disable_after_lock)
    with pytest.raises(ConflictError) as caught:
        create_training_record(actor_account_id=actor.id, course_id=course.id, **content())
    assert caught.value.code == "profile_inactive"
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_naive_clock_and_non_string_content_are_rejected_without_writes():
    actor, _, _, _, course = course_parts(46)
    with pytest.raises(ValidationError) as naive:
        create_training_record(
            actor_account_id=actor.id,
            course_id=course.id,
            clock=lambda: timezone.now().replace(tzinfo=None),
            **content(),
        )
    assert naive.value.code == "invalid_training_record_time"

    with pytest.raises(ValidationError) as invalid_content:
        create_training_record(
            actor_account_id=actor.id,
            course_id=course.id,
            **content(action_teaching=123),
        )
    assert invalid_content.value.code == "invalid_training_record_content"
    assert not TrainingRecord.objects.filter(course=course).exists()


def test_owner_coach_can_write_own_course_but_cancelled_patch_rolls_back():
    now = timezone.now()
    actor = account("13939900047", Role.Code.OWNER, Role.Code.COACH)
    coach = Coach.objects.create(account=actor, name="老板教练")
    member = Member.objects.create(name="会员-47", current_coach=coach)
    venue = Venue.objects.create(name="场馆-47", address="地址", status="active")
    course = Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=now - timedelta(hours=2), ends_at=now - timedelta(hours=1),
    )
    record = create_training_record(
        actor_account_id=actor.id, course_id=course.id, **content()
    )
    course.schedule_status = Course.ScheduleStatus.CANCELLED
    course.cancelled_at = now
    course.cancelled_by = actor
    course.save(update_fields=["schedule_status", "cancelled_at", "cancelled_by"])

    with pytest.raises(ConflictError) as caught:
        update_training_record(
            actor_account_id=actor.id,
            record_id=record.id,
            action_teaching="不应保存",
        )
    assert caught.value.code == "course_cancelled"
    record.refresh_from_db()
    assert record.action_teaching == "动作教学"
