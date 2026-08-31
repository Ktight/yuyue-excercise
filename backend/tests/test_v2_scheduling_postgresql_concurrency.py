"""PostgreSQL-only acceptance tests; SQLite cannot prove these guarantees."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import close_old_connections, connection

from application.commands.v2_scheduling import create_booking
from application.errors import ConflictError
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, StudentProfile
from apps.scheduling.models import Booking, CourseSchedule
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="需要 PostgreSQL 行锁语义"),
]


def _run_concurrently(functions):
    barrier = Barrier(len(functions))

    def execute(function):
        close_old_connections()
        barrier.wait(timeout=10)
        try:
            return ("ok", function())
        except ConflictError as exc:
            return (exc.code, None)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=len(functions)) as pool:
        return list(pool.map(execute, functions))


def test_capacity_one_allows_exactly_one_concurrent_booking():
    company, store, _, _, first_account, first, _, schedule = v2_fixture(capacity=1, balance=1)
    second_account = UserAccount.objects.create_user(
        mobile="13819000001", password="Strong-test-password-42",
        platform_role=UserAccount.PlatformRole.STUDENT, company=company, primary_store=store,
    )
    second = StudentProfile.objects.create(company=company, account=second_account, home_store=store)
    MembershipEntitlement.objects.create(
        company=company, student=second, kind=MembershipEntitlement.Kind.COUNT,
        starts_on=schedule.starts_at.date(), expires_on=schedule.starts_at.date() + timedelta(days=30), balance=1,
    )

    results = _run_concurrently([
        lambda: create_booking(actor_account_id=first_account.id, schedule_id=schedule.id, student_id=first.id),
        lambda: create_booking(actor_account_id=second_account.id, schedule_id=schedule.id, student_id=second.id),
    ])

    assert sorted(code for code, _ in results) == ["ok", "schedule_full"]
    assert Booking.objects.filter(schedule=schedule, status=Booking.Status.BOOKED).count() == 1


def test_one_count_balance_cannot_be_held_by_two_concurrent_schedules():
    _, _, _, _, student_account, student, _, first_schedule = v2_fixture(capacity=2, balance=1)
    second_schedule = CourseSchedule.objects.create(
        company=first_schedule.company, store=first_schedule.store, room=first_schedule.room,
        course_template=first_schedule.course_template,
        course_name_snapshot=first_schedule.course_name_snapshot,
        category_snapshot=first_schedule.category_snapshot,
        trainer=first_schedule.trainer,
        starts_at=first_schedule.ends_at + timedelta(hours=1),
        ends_at=first_schedule.ends_at + timedelta(hours=2), capacity=2,
        count_cost_snapshot=1, stored_value_cost_snapshot=1,
        status=CourseSchedule.Status.PUBLISHED,
    )

    results = _run_concurrently([
        lambda: create_booking(actor_account_id=student_account.id, schedule_id=first_schedule.id, student_id=student.id),
        lambda: create_booking(actor_account_id=student_account.id, schedule_id=second_schedule.id, student_id=student.id),
    ])

    assert sorted(code for code, _ in results) == ["membership_balance_insufficient", "ok"]
    assert Booking.objects.filter(student=student, status=Booking.Status.BOOKED).count() == 1
