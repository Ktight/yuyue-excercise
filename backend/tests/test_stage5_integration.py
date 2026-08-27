from datetime import timedelta

import pytest
from django.urls import get_resolver
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course, CourseParticipant
from apps.training.models import TrainingRecord, TrainingRecordMedia
from apps.venues.models import Venue

pytestmark = pytest.mark.django_db
PASSWORD = "Stage5-integration-password-42"


def account(mobile, *codes):
    value = UserAccount.objects.create_user(mobile=mobile, password=PASSWORD)
    for code in codes: AccountRole.objects.create(account=value, role=Role.objects.get(code=code))
    return value


def client(account):
    value = APIClient(enforce_csrf_checks=True)
    assert value.get("/api/v1/auth/session").status_code == 401
    token = value.cookies["csrftoken"].value
    assert value.post("/api/v1/auth/session", {"login": account.mobile, "password": PASSWORD},
                      format="json", HTTP_X_CSRFTOKEN=token).status_code == 200
    return value


def test_training_include_is_single_and_real_session_csrf_role_flow_is_reachable():
    root = get_resolver().url_patterns
    api = next(pattern for pattern in root if str(pattern.pattern) == "api/v1/")
    assert sum(getattr(pattern.urlconf_module, "__name__", "") == "interfaces.api.training.urls"
               for pattern in api.url_patterns) == 1
    owner = account("13643000001", "owner")
    coach_account = account("13643000002", "coach")
    member_account = account("13643000003", "member")
    second_member_account = account("13643000005", "member")
    owner_coach = account("13643000004", "owner", "coach")
    coach = Coach.objects.create(account=coach_account, name="coach")
    member = Member.objects.create(account=member_account, name="member", current_coach=coach)
    second_member = Member.objects.create(account=second_member_account, name="member-2", current_coach=coach)
    venue = Venue.objects.create(name="venue", address="address", status="active")
    start = timezone.now() - timedelta(minutes=5)
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=start, ends_at=start + timedelta(hours=1))
    CourseParticipant.objects.bulk_create([
        CourseParticipant(course=course, member=member),
        CourseParticipant(course=course, member=second_member),
    ])
    coach_client = client(coach_account)
    payload = {"action_teaching": "work", "exercise_rationale": "", "diet_guidance": "",
               "completion_notes": "", "follow_up_advice": ""}
    assert coach_client.post(f"/api/v1/courses/{course.id}/training-record", payload,
                             format="json").status_code == 403
    created = coach_client.post(f"/api/v1/courses/{course.id}/training-record", payload,
                                format="json", HTTP_X_CSRFTOKEN=coach_client.cookies["csrftoken"].value)
    assert created.status_code == 201
    record_id = created.json()["data"]["id"]
    for actor in (owner, coach_account, member_account):
        assert client(actor).get(f"/api/v1/training-records/{record_id}").status_code == 200
    assert client(second_member_account).get(
        f"/api/v1/training-records/{record_id}"
    ).status_code == 404

    second_created = coach_client.post(
        f"/api/v1/courses/{course.id}/members/{second_member.id}/training-record",
        payload,
        format="json",
        HTTP_X_CSRFTOKEN=coach_client.cookies["csrftoken"].value,
    )
    assert second_created.status_code == 201
    second_record_id = second_created.json()["data"]["id"]
    for actor in (owner, coach_account, second_member_account):
        assert client(actor).get(
            f"/api/v1/training-records/{second_record_id}"
        ).status_code == 200
    assert client(member_account).get(
        f"/api/v1/training-records/{second_record_id}"
    ).status_code == 404
    owner_coach_client = client(owner_coach)
    assert owner_coach_client.patch(
        f"/api/v1/training-records/{record_id}",
        {"completion_notes": "forbidden"}, format="json",
        HTTP_X_CSRFTOKEN=owner_coach_client.cookies["csrftoken"].value,
    ).status_code == 403


def test_cancelled_course_media_commands_are_plain_rejections_not_a_fake_race():
    coach_account = account("13643000012", "coach")
    owner = account("13643000011", "owner")
    coach = Coach.objects.create(account=coach_account, name="coach")
    member = Member.objects.create(name="member", current_coach=coach)
    venue = Venue.objects.create(name="venue", address="address", status="active")
    start = timezone.now() - timedelta(hours=2)
    course = Course.objects.create(coach=coach, member=member, venue=venue, starts_at=start, ends_at=start + timedelta(hours=1),
                                   schedule_status="cancelled", cancelled_at=timezone.now(), cancelled_by=owner)
    record = TrainingRecord.objects.create(course=course, action_teaching="work")
    media = TrainingRecordMedia.objects.create(record=record, media_type="image", storage_key="keep",
                                                original_filename="x", file_size=1, uploaded_by=coach_account)
    c = client(coach_account); token = c.cookies["csrftoken"].value
    responses = [
        c.post(f"/api/v1/training-records/{record.id}/media", {"file": b"x"}, HTTP_X_CSRFTOKEN=token),
        c.put(f"/api/v1/training-records/{record.id}/media-order", {"media_ids": [media.id]}, format="json", HTTP_X_CSRFTOKEN=token),
        c.delete(f"/api/v1/training-records/{record.id}/media/{media.id}", HTTP_X_CSRFTOKEN=token),
    ]
    assert [response.status_code for response in responses] == [409, 409, 409]
    assert {response.json()["error"]["code"] for response in responses} == {"course_cancelled"}
    media.refresh_from_db(); assert media.storage_key == "keep"
