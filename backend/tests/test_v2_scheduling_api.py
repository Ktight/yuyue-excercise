from datetime import datetime, timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from application.commands.v2_scheduling import create_booking
from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement, StudentProfile
from apps.scheduling.models import (
    Attendance, AttendanceCorrection, Booking, BookingStatusChange,
    CourseSchedule, CourseScheduleStatusChange,
)
from apps.venues.models import Room, Store
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _client(account: UserAccount) -> APIClient:
    client = APIClient()
    access = client.post("/api/token/", {"mobile": account.mobile, "password": PASSWORD}, format="json").json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client


def test_recurring_schedule_api_creates_sixteen_independent_published_schedules():
    _, store, admin, trainer, _, _, _, existing = v2_fixture(capacity=4)
    today = timezone.localdate()
    start_date = today + timedelta(days=(7 - today.weekday()) % 7 + 7)
    response = _client(admin).post(
        "/api/schedules/",
        {
            "course_template_id": existing.course_template_id,
            "store_id": store.id,
            "room_id": existing.room_id,
            "trainer_id": trainer.id,
            "capacity": 4,
            "publish": True,
            "mode": "recurring",
            "recurrence": {
                "start_date": str(start_date), "weekdays": [2, 4], "weeks": 8,
                "start_time": "10:00", "end_time": "11:00", "booking_deadline_minutes": 120,
            },
        },
        format="json",
    )
    repeated = _client(admin).post(
        "/api/schedules/",
        {
            "course_template_id": existing.course_template_id, "store_id": store.id,
            "room_id": existing.room_id, "trainer_id": trainer.id, "capacity": 4,
            "publish": True, "mode": "recurring",
            "recurrence": {
                "start_date": str(start_date), "weekdays": [2, 4], "weeks": 8,
                "start_time": "10:00", "end_time": "11:00", "booking_deadline_minutes": 120,
            },
        }, format="json",
    )

    assert response.status_code == 201
    assert response.json()["created_count"] == 16
    results = response.json()["results"]
    assert len({item["id"] for item in results}) == 16
    assert {item["mode"] for item in results} == {"recurring"}
    assert len({item["recurring_batch_key"] for item in results}) == 1
    assert {datetime.fromisoformat(item["starts_at"]).isoweekday() for item in results} == {2, 4}
    assert repeated.status_code == 409
    assert CourseSchedule.objects.filter(creation_mode=CourseSchedule.CreationMode.RECURRING).count() == 16
    assert CourseScheduleStatusChange.objects.filter(kind=CourseScheduleStatusChange.Kind.PUBLISH).count() == 16


def test_trainer_proxy_booking_is_limited_to_responsible_students_and_is_audited():
    _, _, _, trainer, _, student, _, schedule = v2_fixture()
    client = _client(trainer)
    forbidden = client.post("/api/bookings/", {"schedule_id": schedule.id, "student_id": student.id}, format="json")
    student.primary_trainer = trainer
    student.save(update_fields=["primary_trainer"])
    created = client.post("/api/bookings/", {"schedule_id": schedule.id, "student_id": student.id}, format="json")
    roster = client.get("/api/bookings/", {"schedule_id": schedule.id})

    assert forbidden.status_code == 403
    assert created.status_code == 201
    assert roster.json()["results"] == [created.json()]
    booking = Booking.objects.get(id=created.json()["id"])
    assert booking.booked_by_id == trainer.id
    assert list(booking.status_changes.values_list("kind", flat=True)) == [BookingStatusChange.Kind.CREATE]


def test_batch_attendance_is_all_or_nothing_and_correction_restores_entitlement():
    company, store, _, trainer, first_account, first, first_entitlement, schedule = v2_fixture(capacity=3, balance=2)
    second_account = UserAccount.objects.create_user(
        mobile="13810000009", password=PASSWORD, name="第二学员",
        platform_role=UserAccount.PlatformRole.STUDENT, company=company, primary_store=store,
    )
    second = StudentProfile.objects.create(company=company, account=second_account, home_store=store)
    MembershipEntitlement.objects.create(
        company=company, student=second, kind=MembershipEntitlement.Kind.COUNT,
        starts_on=timezone.localdate(), expires_on=timezone.localdate() + timedelta(days=30), balance=2,
    )
    first_booking = create_booking(actor_account_id=first_account.id, schedule_id=schedule.id, student_id=first.id)
    second_booking = create_booking(actor_account_id=second_account.id, schedule_id=schedule.id, student_id=second.id)
    now = timezone.now()
    schedule.starts_at = now - timedelta(minutes=15)
    schedule.ends_at = now + timedelta(minutes=45)
    schedule.save(update_fields=["starts_at", "ends_at"])
    client = _client(trainer)

    rejected = client.post(
        f"/api/schedules/{schedule.id}/attendance/batch/",
        {"entries": [{"booking_id": first_booking.id, "status": "present"}, {"booking_id": 999999, "status": "present"}]},
        format="json",
    )
    assert rejected.status_code == 400
    assert Attendance.objects.count() == 0

    accepted = client.post(
        f"/api/schedules/{schedule.id}/attendance/batch/",
        {"entries": [{"booking_id": first_booking.id, "status": "present"}, {"booking_id": second_booking.id, "status": "late"}]},
        format="json",
    )
    assert accepted.status_code == 200
    assert {item["status"] for item in accepted.json()["results"]} == {"present", "late"}

    first_attendance = Attendance.objects.get(booking=first_booking)
    corrected = client.post(
        f"/api/attendance/{first_attendance.id}/correct/",
        {"status": "leave", "reason": "学员补交请假证明"}, format="json",
    )
    first_entitlement.refresh_from_db()
    first_booking.refresh_from_db()
    assert corrected.status_code == 200
    assert corrected.json()["status"] == "leave"
    assert first_entitlement.balance == 2
    assert first_booking.hold_status == Booking.HoldStatus.RELEASED
    assert AttendanceCorrection.objects.filter(attendance=first_attendance, reason="学员补交请假证明").exists()


def test_attendance_list_and_stats_obey_trainer_schedule_scope():
    _, _, _, trainer, student_account, student, _, schedule = v2_fixture()
    booking = create_booking(actor_account_id=student_account.id, schedule_id=schedule.id, student_id=student.id)
    now = timezone.now()
    schedule.starts_at = now - timedelta(hours=2)
    schedule.ends_at = now - timedelta(hours=1)
    schedule.status = CourseSchedule.Status.COMPLETED
    schedule.completed_at = now - timedelta(hours=1)
    schedule.save(update_fields=["starts_at", "ends_at", "status", "completed_at"])
    Attendance.objects.create(
        booking=booking, company=schedule.company, schedule=schedule, student=student,
        status=Attendance.Status.LATE, checked_in_at=now - timedelta(hours=2), operated_by=trainer,
        deduction_type=Booking.HoldType.COUNT, deduction_value=1, deducted_at=now - timedelta(hours=2),
    )

    listed = _client(trainer).get("/api/attendance/", {"schedule_id": schedule.id})
    stats = _client(trainer).get("/api/attendance/stats/", {"schedule_id": schedule.id})

    assert listed.status_code == 200
    assert listed.json()["results"][0]["status"] == "late"
    assert stats.status_code == 200
    assert stats.json()["students"][0] | {
        "student_id": str(student.id), "attendance_rate": 100.0,
        "late_count": 1, "leave_count": 0, "consecutive_attendance": 1,
    } == stats.json()["students"][0]
    assert stats.json()["schedules"][0]["attendance_rate"] == 100.0


def test_attendance_stats_query_count_does_not_grow_with_schedule_count():
    company, _, _, trainer, student_account, student, _, schedule = v2_fixture()
    booking = Booking.objects.create(
        company=company, schedule=schedule, student=student,
        booked_by=student_account,
    )
    now = timezone.now()
    schedule.starts_at = now - timedelta(hours=2)
    schedule.ends_at = now - timedelta(hours=1)
    schedule.status = CourseSchedule.Status.COMPLETED
    schedule.completed_at = now - timedelta(hours=1)
    schedule.save(update_fields=["starts_at", "ends_at", "status", "completed_at"])
    Attendance.objects.create(
        booking=booking, company=company, schedule=schedule, student=student,
        status=Attendance.Status.PRESENT, checked_in_at=now - timedelta(hours=2),
        operated_by=trainer,
    )
    client = _client(trainer)

    with CaptureQueriesContext(connection) as baseline:
        response = client.get("/api/attendance/stats/")
    assert response.status_code == 200

    for offset in range(1, 6):
        extra_schedule = CourseSchedule.objects.create(
            company=company,
            store=schedule.store,
            room=schedule.room,
            course_template=schedule.course_template,
            course_name_snapshot=schedule.course_name_snapshot,
            category_snapshot=schedule.category_snapshot,
            trainer=trainer,
            starts_at=schedule.starts_at - timedelta(days=offset),
            ends_at=schedule.ends_at - timedelta(days=offset),
            capacity=schedule.capacity,
            status=CourseSchedule.Status.COMPLETED,
            completed_at=schedule.completed_at - timedelta(days=offset),
        )
        extra_booking = Booking.objects.create(
            company=company, schedule=extra_schedule, student=student,
            booked_by=student_account,
        )
        Attendance.objects.create(
            booking=extra_booking, company=company, schedule=extra_schedule,
            student=student, status=Attendance.Status.PRESENT,
            checked_in_at=extra_schedule.starts_at, operated_by=trainer,
        )

    with CaptureQueriesContext(connection) as expanded:
        response = client.get("/api/attendance/stats/")
    assert response.status_code == 200
    assert len(response.json()["schedules"]) == 6
    assert len(expanded) == len(baseline)


def test_booking_rejects_membership_expired_on_the_schedule_date():
    _, _, _, _, account, _, entitlement, schedule = v2_fixture()
    entitlement.expires_on = timezone.localdate()
    entitlement.save(update_fields=["expires_on", "updated_at"])
    schedule.starts_at += timedelta(days=1)
    schedule.ends_at += timedelta(days=1)
    schedule.save(update_fields=["starts_at", "ends_at", "updated_at"])

    response = _client(account).post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "membership_not_valid"


def test_booking_rejects_a_full_schedule():
    company, store, _, _, account, _, _, schedule = v2_fixture(capacity=2)
    for index in range(2):
        other_account = UserAccount.objects.create_user(
            mobile=f"1381000001{index}",
            password=PASSWORD,
            name=f"占满容量的学员{index}",
            platform_role=UserAccount.PlatformRole.STUDENT,
            company=company,
            primary_store=store,
        )
        other_student = StudentProfile.objects.create(
            company=company, account=other_account, home_store=store
        )
        MembershipEntitlement.objects.create(
            company=company,
            student=other_student,
            kind=MembershipEntitlement.Kind.COUNT,
            starts_on=timezone.localdate(),
            expires_on=timezone.localdate() + timedelta(days=30),
            balance=2,
        )
        create_booking(
            actor_account_id=other_account.id,
            schedule_id=schedule.id,
            student_id=other_student.id,
        )

    response = _client(account).post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "schedule_full"


def test_booking_rejects_duplicate_submission_without_a_second_hold():
    _, _, _, _, account, _, _, schedule = v2_fixture(balance=2)
    client = _client(account)

    created = client.post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json"
    )
    repeated = client.post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json"
    )

    assert created.status_code == 201
    assert repeated.status_code == 409
    assert repeated.json()["error"]["code"] == "booking_already_exists"
    assert Booking.objects.filter(schedule=schedule).count() == 1


def test_booking_rejects_an_overlapping_student_schedule():
    company, store, _, trainer, account, student, _, first = v2_fixture(balance=2)
    create_booking(
        actor_account_id=account.id,
        schedule_id=first.id,
        student_id=student.id,
    )
    second = CourseSchedule.objects.create(
        company=company,
        store=store,
        room=first.room,
        course_template=first.course_template,
        course_name_snapshot=first.course_name_snapshot,
        category_snapshot=first.category_snapshot,
        trainer=trainer,
        starts_at=first.starts_at + timedelta(minutes=15),
        ends_at=first.ends_at + timedelta(minutes=15),
        capacity=first.capacity,
        count_cost_snapshot=first.count_cost_snapshot,
        stored_value_cost_snapshot=first.stored_value_cost_snapshot,
        status=CourseSchedule.Status.PUBLISHED,
    )

    response = _client(account).post(
        "/api/bookings/", {"schedule_id": second.id}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "student_time_conflict"


def test_booking_rejects_exhausted_count_membership():
    _, _, _, _, account, _, _, schedule = v2_fixture(balance=0)

    response = _client(account).post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "membership_balance_insufficient"


def test_cross_store_student_journey_is_attributed_to_the_delivery_store():
    company, home_store, admin, trainer, account, student, _, first = v2_fixture(
        capacity=2, balance=3
    )
    delivery_store = Store.objects.create(
        company=company, name="跨店上课门店", address="地址"
    )
    delivery_room = Room.objects.create(
        store=delivery_store, name="跨店教室", capacity=2
    )
    schedule = CourseSchedule.objects.create(
        company=company,
        store=delivery_store,
        room=delivery_room,
        course_template=first.course_template,
        course_name_snapshot=first.course_name_snapshot,
        category_snapshot=first.category_snapshot,
        trainer=trainer,
        starts_at=first.starts_at + timedelta(days=1),
        ends_at=first.ends_at + timedelta(days=1),
        capacity=2,
        count_cost_snapshot=1,
        status=CourseSchedule.Status.PUBLISHED,
    )
    student_http = _client(account)

    booked = student_http.post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json"
    )
    now = timezone.now()
    schedule.starts_at = now + timedelta(minutes=5)
    schedule.ends_at = now + timedelta(minutes=65)
    schedule.save(update_fields=["starts_at", "ends_at", "updated_at"])
    checked_in = student_http.post(
        f"/api/bookings/{booked.json()['id']}/check-in/", {}, format="json"
    )
    schedule.starts_at = now - timedelta(minutes=5)
    schedule.ends_at = now + timedelta(minutes=55)
    schedule.save(update_fields=["starts_at", "ends_at", "updated_at"])
    record = _client(trainer).post(
        "/api/class-records/",
        {
            "attendance_id": checked_in.json()["id"],
            "theme": "跨店训练",
            "pose_sequence": {"warmup": [], "main": [], "cooldown": []},
            "completion_rating": 4,
            "status": "completed",
        },
        format="json",
    )
    schedule.status = CourseSchedule.Status.COMPLETED
    schedule.completed_at = timezone.now()
    schedule.save(update_fields=["status", "completed_at", "updated_at"])
    stats = _client(admin).get(
        "/api/attendance/stats/", {"schedule_id": schedule.id}
    )

    assert home_store.id == student.home_store_id
    assert delivery_store.id != student.home_store_id
    assert booked.status_code == 201
    assert checked_in.status_code == 200
    assert record.status_code == 201
    assert record.json()["student_id"] == str(student.id)
    assert record.json()["schedule_id"] == str(schedule.id)
    assert stats.status_code == 200
    assert stats.json()["schedules"] == [
        {
            "schedule_id": str(schedule.id),
            "course_name": first.course_name_snapshot,
            "booked_count": 1,
            "attended_count": 1,
            "attendance_rate": 100.0,
        }
    ]
