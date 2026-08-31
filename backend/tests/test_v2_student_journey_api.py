from datetime import timedelta
import json
from pathlib import Path

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import UserAccount
from apps.feedback.models import StageReport
from apps.people.models import MembershipEntitlement, StudentProfile
from apps.scheduling.models import CourseSchedule
from application.commands.v2_scheduling import create_booking
from tests.test_v2_scheduling_commands import v2_fixture


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"
POSES = {"warmup": [], "main": [], "cooldown": []}


def _client(account: UserAccount) -> APIClient:
    client = APIClient()
    token = client.post(
        "/api/token/",
        {"mobile": account.mobile, "password": PASSWORD},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_student_http_journey_browse_book_check_in_record_feedback_and_report():
    company, _, admin, trainer, student_account, student, _, schedule = v2_fixture()
    student.primary_trainer = trainer
    student.save(update_fields=["primary_trainer", "updated_at"])
    template = schedule.course_template
    template.description = "呼吸、流动与放松"
    template.cover = "media:course-cover"
    template.save(update_fields=["description", "cover", "updated_at"])

    student_client = _client(student_account)
    available = student_client.get(
        "/api/schedules/",
        {"available": "true", "store_id": schedule.store_id, "category": template.category},
    )
    assert available.status_code == 200
    assert len(available.json()["results"]) == 1
    card = available.json()["results"][0]
    assert card | {
        "id": str(schedule.id),
        "course_description": "呼吸、流动与放松",
        "course_cover": "media:course-cover",
        "course_difficulty": template.difficulty,
        "trainer_avatar": "",
        "viewer_booking_id": None,
        "viewer_booking_status": None,
        "booking_availability": "open",
        "can_book": True,
    } == card

    booked = student_client.post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json",
    )
    assert booked.status_code == 201
    booking_id = booked.json()["id"]
    assert booked.json()["attendance"] is None
    detail = student_client.get(f"/api/schedules/{schedule.id}/")
    assert detail.status_code == 200
    assert detail.json()["viewer_booking_id"] == booking_id
    assert detail.json()["viewer_booking_status"] == "booked"
    assert detail.json()["booking_availability"] == "already_booked"
    assert detail.json()["can_book"] is False

    too_early = student_client.post(f"/api/bookings/{booking_id}/check-in/", {}, format="json")
    assert too_early.status_code == 409
    assert too_early.json()["error"]["code"] == "self_checkin_window_closed"
    rejects_client_status = student_client.post(
        f"/api/bookings/{booking_id}/check-in/", {"status": "absent"}, format="json",
    )
    assert rejects_client_status.status_code == 400
    assert rejects_client_status.json()["error"]["details"]["code"] == "must_be_empty"

    now = timezone.now()
    schedule.starts_at = now + timedelta(minutes=5)
    schedule.ends_at = now + timedelta(minutes=65)
    schedule.save(update_fields=["starts_at", "ends_at", "updated_at"])
    checked_in = student_client.post(f"/api/bookings/{booking_id}/check-in/", {}, format="json")
    repeated = student_client.post(f"/api/bookings/{booking_id}/check-in/", {}, format="json")
    assert checked_in.status_code == repeated.status_code == 200
    assert checked_in.json()["id"] == repeated.json()["id"]
    assert checked_in.json()["status"] == "present"
    assert _client(admin).post(f"/api/bookings/{booking_id}/check-in/", {}, format="json").status_code == 403

    schedule.starts_at = now - timedelta(minutes=5)
    schedule.ends_at = now + timedelta(minutes=55)
    schedule.save(update_fields=["starts_at", "ends_at", "updated_at"])
    record = _client(trainer).post(
        "/api/class-records/",
        {
            "attendance_id": checked_in.json()["id"],
            "theme": "核心稳定",
            "pose_sequence": POSES,
            "trainer_notes": "呼吸更稳定",
            "completion_rating": 4,
            "status": "completed",
        },
        format="json",
    )
    assert record.status_code == 201
    assert student_client.get(f"/api/class-records/{record.json()['id']}/").status_code == 200

    feedback = student_client.post(
        "/api/student-feedbacks/",
        {
            "class_record_id": record.json()["id"],
            "feeling": "moderate",
            "comment": "节奏合适",
        },
        format="json",
    )
    assert feedback.status_code == 201
    trainer_feedback = _client(trainer).get(
        "/api/student-feedbacks/", {"class_record_id": record.json()["id"]},
    )
    assert trainer_feedback.status_code == 200
    assert trainer_feedback.json()["results"][0]["id"] == feedback.json()["id"]

    timeline = student_client.get("/api/bookings/")
    assert timeline.status_code == 200
    timeline_item = timeline.json()["results"][0]
    assert timeline_item["attendance"]["id"] == checked_in.json()["id"]
    assert timeline_item["attendance"]["class_record_id"] == record.json()["id"]
    assert timeline_item["attendance"]["feedback_id"] == feedback.json()["id"]

    schedule.status = CourseSchedule.Status.COMPLETED
    schedule.completed_at = timezone.now()
    schedule.save(update_fields=["status", "completed_at", "updated_at"])
    today = timezone.localdate()
    report = _client(trainer).post(
        "/api/stage-reports/",
        {"student_id": student.id, "start_date": str(today), "end_date": str(today)},
        format="json",
    )
    assert report.status_code == 201
    published = _client(trainer).post(
        f"/api/stage-reports/{report.json()['id']}/publish/", {}, format="json",
    )
    assert published.status_code == 200
    student_reports = student_client.get("/api/stage-reports/")
    assert [item["id"] for item in student_reports.json()["results"]] == [report.json()["id"]]

    profile = student_client.get(f"/api/students/{student.id}/")
    assert profile.status_code == 200
    assert profile.json()["primary_trainer"] == {
        "id": str(trainer.id), "name": trainer.name, "avatar": "",
    }
    dashboard = student_client.get("/api/dashboard/")
    assert dashboard.status_code == 200
    assert dashboard.json()["summary"]["completed_record_count"] == 1
    assert dashboard.json()["summary"]["average_rating"] == 4.0


def test_student_schedule_available_filter_is_strict_and_server_enforced():
    _, _, _, _, student_account, _, _, schedule = v2_fixture(capacity=2)
    client = _client(student_account)

    assert client.get("/api/schedules/", {"available": "yes"}).status_code == 400
    assert client.get("/api/schedules/", {"store_id": "not-an-id"}).status_code == 400
    assert client.get("/api/schedules/", {"category": "unknown"}).status_code == 400
    assert client.get("/api/schedules/", {"status": "unknown"}).status_code == 400
    assert client.get("/api/schedules/?available=true&available=true").status_code == 400
    assert client.get("/api/bookings/", {"status": "unknown"}).status_code == 400
    assert client.get("/api/bookings/", {"schedule_id": "not-an-id"}).status_code == 400
    assert client.get("/api/schedules/", {"available": "true"}).status_code == 200

    schedule.booking_deadline = timezone.now() - timedelta(seconds=1)
    schedule.save(update_fields=["booking_deadline", "updated_at"])
    assert client.get("/api/schedules/", {"available": "true"}).json()["results"] == []
    visible_but_closed = client.get(f"/api/schedules/{schedule.id}/")
    assert visible_but_closed.json()["booking_availability"] == "deadline_passed"
    assert visible_but_closed.json()["can_book"] is False


def test_student_schedule_reports_the_real_booked_count_with_multiple_students():
    company, store, _, _, student_account, student, _, schedule = v2_fixture(capacity=3, balance=4)
    other_account = UserAccount.objects.create_user(
        mobile="13810000018",
        password=PASSWORD,
        name="计数验证学员",
        platform_role=UserAccount.PlatformRole.STUDENT,
        company=company,
        primary_store=store,
    )
    other_student = StudentProfile.objects.create(
        company=company,
        account=other_account,
        home_store=store,
    )
    MembershipEntitlement.objects.create(
        company=company,
        student=other_student,
        kind=MembershipEntitlement.Kind.COUNT,
        starts_on=timezone.localdate(),
        expires_on=timezone.localdate() + timedelta(days=30),
        balance=4,
    )
    create_booking(
        actor_account_id=student_account.id,
        schedule_id=schedule.id,
        student_id=student.id,
    )
    create_booking(
        actor_account_id=other_account.id,
        schedule_id=schedule.id,
        student_id=other_student.id,
    )

    response = _client(student_account).get(f"/api/schedules/{schedule.id}/")

    assert response.status_code == 200
    assert response.json()["bookings_count"] == 2
    assert response.json()["viewer_booking_status"] == "booked"


def test_student_cannot_see_another_students_booking_timeline_or_check_in():
    company, store, _, _, student_account, _, _, schedule = v2_fixture()
    other_account = UserAccount.objects.create_user(
        mobile="13810000008",
        password=PASSWORD,
        name="另一学员",
        platform_role=UserAccount.PlatformRole.STUDENT,
        company=company,
        primary_store=store,
    )
    from apps.people.models import MembershipEntitlement, StudentProfile

    other = StudentProfile.objects.create(company=company, account=other_account, home_store=store)
    MembershipEntitlement.objects.create(
        company=company,
        student=other,
        kind=MembershipEntitlement.Kind.COUNT,
        starts_on=timezone.localdate(),
        expires_on=timezone.localdate() + timedelta(days=30),
        balance=2,
    )
    other_booking = _client(other_account).post(
        "/api/bookings/", {"schedule_id": schedule.id}, format="json",
    ).json()

    client = _client(student_account)
    assert client.get("/api/bookings/").json()["results"] == []
    assert client.post(
        f"/api/bookings/{other_booking['id']}/check-in/", {}, format="json",
    ).status_code == 404


def test_phase12_openapi_freezes_student_schedule_timeline_and_check_in_contract():
    schema = json.loads(
        (Path(__file__).resolve().parents[2] / "openapi" / "backend-v2.json").read_text(
            encoding="utf-8",
        ),
    )
    assert len(schema["paths"]) == 66
    schedule_get = schema["paths"]["/api/schedules/"]["get"]
    parameters = {item["name"]: item for item in schedule_get["parameters"]}
    assert parameters["available"]["schema"]["type"] == "boolean"
    assert parameters["category"]["schema"]["enum"] == ["group", "private", "small_group"]
    assert parameters["status"]["schema"]["enum"] == ["cancelled", "completed", "draft", "published"]

    schedule_schema = schema["components"]["schemas"]["Schedule"]
    required = set(schedule_schema["required"])
    assert {
        "course_description", "course_cover", "course_difficulty", "trainer_avatar",
        "viewer_booking_id", "viewer_booking_status", "booking_availability", "can_book",
    } <= required
    assert schedule_schema["properties"]["booking_availability"]["$ref"].endswith(
        "/BookingAvailabilityEnum",
    )
    booking_attendance = schema["components"]["schemas"]["BookingAttendance"]
    assert {"class_record_id", "feedback_id"} <= set(booking_attendance["required"])

    check_in = schema["paths"]["/api/bookings/{booking_id}/check-in/"]["post"]
    assert "requestBody" not in check_in
    assert check_in["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/Attendance",
    }


def test_student_booking_timeline_query_count_does_not_grow_with_rows():
    company, store, _, trainer, student_account, student, _, first = v2_fixture(balance=20)
    create_booking(
        actor_account_id=student_account.id,
        schedule_id=first.id,
        student_id=student.id,
    )
    client = _client(student_account)
    with CaptureQueriesContext(connection) as baseline:
        response = client.get("/api/bookings/")
    assert response.status_code == 200

    for index in range(6):
        schedule = CourseSchedule.objects.create(
            company=company,
            store=store,
            room=first.room,
            course_template=first.course_template,
            course_name_snapshot=first.course_name_snapshot,
            category_snapshot=first.category_snapshot,
            trainer=trainer,
            starts_at=first.starts_at + timedelta(days=index + 1),
            ends_at=first.ends_at + timedelta(days=index + 1),
            capacity=first.capacity,
            count_cost_snapshot=first.count_cost_snapshot,
            stored_value_cost_snapshot=first.stored_value_cost_snapshot,
            status=CourseSchedule.Status.PUBLISHED,
        )
        create_booking(
            actor_account_id=student_account.id,
            schedule_id=schedule.id,
            student_id=student.id,
        )
    with CaptureQueriesContext(connection) as expanded:
        response = client.get("/api/bookings/")
    assert response.status_code == 200
    assert len(response.json()["results"]) == 7
    assert len(expanded) <= len(baseline) + 1, (len(baseline), len(expanded))
