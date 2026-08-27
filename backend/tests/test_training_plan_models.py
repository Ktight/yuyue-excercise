import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import ProtectedError

from apps.people.models import Member
from apps.training.models import TrainingPlan
from apps.training.selectors import (
    lock_training_plans_by_ids,
    training_plan_for_member,
)


pytestmark = pytest.mark.django_db


def _single_column_unique_constraint_name(column_name: str) -> str:
    with connection.cursor() as cursor:
        constraints = connection.introspection.get_constraints(
            cursor,
            TrainingPlan._meta.db_table,
        )

    matches = [
        name
        for name, details in constraints.items()
        if details["unique"] and details["columns"] == [column_name]
    ]
    assert len(matches) == 1
    return matches[0]


def _assert_column_is_not_nullable(column_name: str) -> None:
    with connection.cursor() as cursor:
        columns = connection.introspection.get_table_description(
            cursor,
            TrainingPlan._meta.db_table,
        )

    matching_columns = [column for column in columns if column.name == column_name]
    assert len(matching_columns) == 1
    assert matching_columns[0].null_ok is False


def _assert_expected_integrity_error(
    error: IntegrityError,
    *,
    sqlstate: str,
    column_name: str,
    constraint_name: str | None = None,
) -> None:
    database_error = error.__cause__
    assert database_error is not None

    if connection.vendor == "postgresql":
        assert getattr(database_error, "sqlstate", None) == sqlstate
        diagnostics = getattr(database_error, "diag", None)
        assert diagnostics is not None
        assert diagnostics.table_name == TrainingPlan._meta.db_table
        if constraint_name is not None:
            assert diagnostics.constraint_name == constraint_name
        else:
            assert diagnostics.column_name == column_name
        return

    if connection.vendor == "sqlite":
        expected_message = (
            f"UNIQUE constraint failed: {TrainingPlan._meta.db_table}.{column_name}"
            if constraint_name is not None
            else f"NOT NULL constraint failed: "
            f"{TrainingPlan._meta.db_table}.{column_name}"
        )
        assert str(database_error) == expected_message
        return

    pytest.fail(f"unsupported database vendor: {connection.vendor}")


def test_training_plan_persists_the_members_current_plan() -> None:
    member = Member.objects.create(name="甲会员")
    plan = TrainingPlan.objects.create(member=member, content="每周三次基础训练")

    plan.refresh_from_db()
    assert plan.member == member
    assert plan.content == "每周三次基础训练"
    assert plan.created_at is not None
    assert plan.updated_at is not None
    assert member.training_plan == plan


def test_training_plan_content_is_required_by_model_validation() -> None:
    member = Member.objects.create(name="甲会员")
    plan = TrainingPlan(member=member, content="")

    with pytest.raises(ValidationError) as exc_info:
        plan.full_clean()

    assert "content" in exc_info.value.message_dict


def test_database_rejects_null_training_plan_content() -> None:
    member = Member.objects.create(name="甲会员")
    _assert_column_is_not_nullable("content")

    with pytest.raises(IntegrityError) as exc_info:
        with transaction.atomic():
            TrainingPlan.objects.create(member=member, content=None)

    _assert_expected_integrity_error(
        exc_info.value,
        sqlstate="23502",
        column_name="content",
    )


def test_database_rejects_a_second_plan_for_the_same_member() -> None:
    member = Member.objects.create(name="甲会员")
    TrainingPlan.objects.create(member=member, content="第一份规划")
    constraint_name = _single_column_unique_constraint_name("member_id")

    with pytest.raises(IntegrityError) as exc_info:
        with transaction.atomic():
            TrainingPlan.objects.create(member=member, content="第二份规划")

    _assert_expected_integrity_error(
        exc_info.value,
        sqlstate="23505",
        column_name="member_id",
        constraint_name=constraint_name,
    )

    assert TrainingPlan.objects.filter(member=member).count() == 1


def test_training_plan_protects_its_member_from_deletion() -> None:
    member = Member.objects.create(name="甲会员")
    TrainingPlan.objects.create(member=member, content="保留中的规划")

    with pytest.raises(ProtectedError):
        member.delete()


def test_training_plan_timestamps_are_created_and_updated() -> None:
    member = Member.objects.create(name="甲会员")
    plan = TrainingPlan.objects.create(member=member, content="初始规划")
    original_created_at = plan.created_at
    original_updated_at = plan.updated_at

    plan.content = "更新后的规划"
    plan.save(update_fields=["content", "updated_at"])
    plan.refresh_from_db()

    assert plan.created_at == original_created_at
    assert plan.updated_at >= original_updated_at


def test_training_plan_selectors_read_by_member_and_lock_sorted_ids() -> None:
    first_member = Member.objects.create(name="甲会员")
    second_member = Member.objects.create(name="乙会员")
    first = TrainingPlan.objects.create(member=first_member, content="甲规划")
    second = TrainingPlan.objects.create(member=second_member, content="乙规划")

    assert training_plan_for_member(member_id=first_member.id) == first
    assert training_plan_for_member(member_id=999_999) is None

    with transaction.atomic():
        locked = lock_training_plans_by_ids(
            plan_ids=[second.id, first.id, second.id]
        )

    assert isinstance(locked, list)
    assert [plan.id for plan in locked] == [first.id, second.id]
