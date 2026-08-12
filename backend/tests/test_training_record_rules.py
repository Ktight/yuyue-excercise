from datetime import datetime, timedelta, timezone

import pytest

from apps.training.policies import (
    can_create_training_record,
    can_maintain_training_record,
    can_view_training_record,
)
from apps.training.rules import normalize_training_record_content


UTC = timezone.utc
NOW = datetime(2026, 8, 11, 8, tzinfo=UTC)


@pytest.mark.parametrize(
    "teaching_values",
    [
        {"action_teaching": "  深蹲  "},
        {"exercise_rationale": "  保持躯干稳定  "},
        {"diet_guidance": "  补充蛋白质  "},
    ],
)
def test_content_normalization_trims_all_fields_and_accepts_each_teaching_field(
    teaching_values,
) -> None:
    content = normalize_training_record_content(
        action_teaching=teaching_values.get("action_teaching", " \t"),
        exercise_rationale=teaching_values.get("exercise_rationale", "\n "),
        diet_guidance=teaching_values.get("diet_guidance", "  "),
        completion_notes="  已掌握  ",
        follow_up_advice="  下次复习  ",
    )

    assert content.action_teaching == teaching_values.get("action_teaching", "").strip()
    assert content.exercise_rationale == teaching_values.get("exercise_rationale", "").strip()
    assert content.diet_guidance == teaching_values.get("diet_guidance", "").strip()
    assert content.completion_notes == "已掌握"
    assert content.follow_up_advice == "下次复习"


def test_completion_or_follow_up_alone_does_not_make_record_content_valid() -> None:
    with pytest.raises(ValueError, match="teaching content"):
        normalize_training_record_content(
            action_teaching=" \t",
            exercise_rationale="\n",
            diet_guidance="　",
            completion_notes="已完成",
            follow_up_advice="继续练习",
        )


@pytest.mark.parametrize(
    ("role_codes", "is_course_coach", "is_course_member", "expected"),
    [
        ({"owner"}, False, False, True),
        ({"coach"}, True, False, True),
        ({"coach"}, False, False, False),
        ({"member"}, False, True, True),
        ({"member"}, False, False, False),
    ],
)
def test_active_profile_record_view_scope_follows_course_relationship(
    role_codes, is_course_coach, is_course_member, expected
) -> None:
    assert can_view_training_record(
        role_codes=role_codes,
        account_is_active=True,
        is_course_coach=is_course_coach,
        is_course_member=is_course_member,
        coach_is_active=True,
        member_is_active=True,
        course_is_historical=False,
    ) is expected


@pytest.mark.parametrize("role", ["coach", "member"])
def test_disabled_profile_can_only_view_finished_or_cancelled_history(role) -> None:
    relation = {
        "is_course_coach": role == "coach",
        "is_course_member": role == "member",
    }
    active_flags = {
        "coach_is_active": role != "coach",
        "member_is_active": role != "member",
    }

    assert not can_view_training_record(
        role_codes={role}, account_is_active=True, course_is_historical=False, **relation, **active_flags
    )
    assert can_view_training_record(
        role_codes={role}, account_is_active=True, course_is_historical=True, **relation, **active_flags
    )


def test_disabled_account_cannot_view_even_through_owner_scope() -> None:
    assert not can_view_training_record(
        role_codes={"owner"},
        account_is_active=False,
        is_course_coach=False,
        is_course_member=False,
        coach_is_active=False,
        member_is_active=False,
        course_is_historical=True,
    )


def test_owner_plus_coach_can_only_write_through_complete_coach_branch() -> None:
    common = {
        "role_codes": {"owner", "coach"},
        "account_is_active": True,
        "has_bound_coach": True,
        "coach_is_active": True,
        "course_is_cancelled": False,
    }
    assert can_maintain_training_record(is_course_coach=True, **common)
    assert not can_maintain_training_record(is_course_coach=False, **common)


@pytest.mark.parametrize(
    "override",
    [
        {"role_codes": {"owner"}},
        {"role_codes": {"member"}},
        {"account_is_active": False},
        {"has_bound_coach": False},
        {"coach_is_active": False},
        {"is_course_coach": False},
        {"course_is_cancelled": True},
    ],
)
def test_record_and_media_maintenance_requires_every_coach_condition(override) -> None:
    values = {
        "role_codes": {"coach"},
        "account_is_active": True,
        "has_bound_coach": True,
        "coach_is_active": True,
        "is_course_coach": True,
        "course_is_cancelled": False,
    }
    values.update(override)
    assert not can_maintain_training_record(**values)


def test_creation_starts_at_exact_boundary_and_finished_records_remain_maintainable() -> None:
    common = {
        "role_codes": {"coach"},
        "account_is_active": True,
        "has_bound_coach": True,
        "coach_is_active": True,
        "is_course_coach": True,
        "course_is_cancelled": False,
    }
    assert not can_create_training_record(
        starts_at=NOW + timedelta(microseconds=1), now=NOW, **common
    )
    assert can_create_training_record(starts_at=NOW, now=NOW, **common)
    assert can_maintain_training_record(**common)


@pytest.mark.parametrize("naive_field", ["starts_at", "now"])
def test_creation_rejects_naive_time_inputs(naive_field) -> None:
    values = {"starts_at": NOW, "now": NOW}
    values[naive_field] = values[naive_field].replace(tzinfo=None)
    assert not can_create_training_record(
        role_codes={"coach"},
        account_is_active=True,
        has_bound_coach=True,
        coach_is_active=True,
        is_course_coach=True,
        course_is_cancelled=False,
        **values,
    )
