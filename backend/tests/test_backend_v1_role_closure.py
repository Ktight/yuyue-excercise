from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord
from apps.venues.models import Venue
from application.ports import TemporaryAccess


pytestmark = pytest.mark.django_db
PASSWORD = "Task47-release-password-42"
MINIMAL_JPEG = (
    b"\xff\xd8\xff\xdb\x00\x43\x00" + b"\x01" * 64
    + b"\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00"
    + b"\xff\xc4\x00\x14\x00\x01" + b"\x00" * 15 + b"\x00"
    + b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00\x01\xff\xd9"
)


def make_account(mobile: str, role: str) -> UserAccount:
    account = UserAccount.objects.create_user(mobile=mobile, password=PASSWORD)
    AccountRole.objects.create(account=account, role=Role.objects.get(code=role))
    return account


def session_client(account: UserAccount) -> APIClient:
    client = APIClient(enforce_csrf_checks=True)
    anonymous = client.get("/api/v1/auth/session")
    assert anonymous.status_code == 401
    assert anonymous.json()["error"]["code"] == "authentication_required"
    token = anonymous.cookies["csrftoken"].value
    login = client.post(
        "/api/v1/auth/session",
        {"login": account.mobile, "password": PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert login.status_code == 200
    assert login.json()["data"]["account"]["id"] == str(account.id)
    return client


def test_three_roles_close_course_record_and_media_production_flow(monkeypatch) -> None:
    class ReleaseStorage:
        def __init__(self):
            self.objects = {}

        def put(self, *, storage_key, stream, size, content_type):
            self.objects[storage_key] = stream.read()

        def delete(self, *, storage_key):
            self.objects.pop(storage_key, None)

        def temporary_get_url(self, *, storage_key, ttl_seconds):
            return TemporaryAccess(
                access_url=f"https://media.example/{storage_key}?signed=1",
                expires_at=timezone.now() + timedelta(seconds=ttl_seconds),
            )

    storage = ReleaseStorage()
    monkeypatch.setattr("interfaces.api.training.views._storage", lambda: storage)
    owner = make_account("13800004700", Role.Code.OWNER)
    coach_account = make_account("13800004701", Role.Code.COACH)
    member_account = make_account("13800004702", Role.Code.MEMBER)
    coach = Coach.objects.create(account=coach_account, name="发布教练")
    member = Member.objects.create(
        account=member_account,
        current_coach=coach,
        name="发布会员",
    )
    venue = Venue.objects.create(
        name="发布场馆",
        address="地址",
        status=Venue.Status.ACTIVE,
    )
    owner_client = session_client(owner)
    coach_client = session_client(coach_account)
    member_client = session_client(member_account)
    starts_at = timezone.now() + timedelta(hours=2)
    course_payload = {
        "coach_id": coach.id,
        "member_id": member.id,
        "venue_id": venue.id,
        "starts_at": starts_at.isoformat(),
        "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
    }

    missing_csrf = owner_client.post("/api/v1/courses", course_payload, format="json")
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["error"]["code"] == "csrf_failed"
    created_course = owner_client.post(
        "/api/v1/courses",
        course_payload,
        format="json",
        HTTP_X_CSRFTOKEN=owner_client.cookies["csrftoken"].value,
    )
    assert created_course.status_code == 201
    course_id = created_course.json()["data"]["id"]
    assert isinstance(course_id, str)

    record_starts_at = timezone.now() - timedelta(hours=2)
    record_course = Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=record_starts_at,
        ends_at=record_starts_at + timedelta(hours=1),
    )

    record_payload = {
        "action_teaching": "发布闭环",
        "exercise_rationale": "",
        "diet_guidance": "",
        "completion_notes": "",
        "follow_up_advice": "",
    }
    created_record = coach_client.post(
        f"/api/v1/courses/{record_course.id}/training-record",
        record_payload,
        format="json",
        HTTP_X_CSRFTOKEN=coach_client.cookies["csrftoken"].value,
    )
    assert created_record.status_code == 201
    record_id = created_record.json()["data"]["id"]
    assert isinstance(record_id, str)
    for client in (owner_client, coach_client, member_client):
        visible = client.get(f"/api/v1/training-records/{record_id}")
        assert visible.status_code == 200
        assert visible.json()["data"]["course_id"] == str(record_course.id)
        assert visible.json()["data"]["created_at"].endswith("Z")

    owner_write = owner_client.patch(
        f"/api/v1/training-records/{record_id}",
        {"completion_notes": "禁止"},
        format="json",
        HTTP_X_CSRFTOKEN=owner_client.cookies["csrftoken"].value,
    )
    assert owner_write.status_code == 403
    assert owner_write.json()["error"]["code"] == "permission_denied"
    hidden = session_client(make_account("13800004703", Role.Code.COACH)).get(
        f"/api/v1/training-records/{record_id}"
    )
    assert hidden.status_code == 404

    upload = coach_client.post(
        f"/api/v1/training-records/{record_id}/media",
        {
            "file": SimpleUploadedFile(
                "release-proof.jpg",
                MINIMAL_JPEG,
                content_type="image/jpeg",
            )
        },
        format="multipart",
        HTTP_X_CSRFTOKEN=coach_client.cookies["csrftoken"].value,
    )
    assert upload.status_code == 201
    assert "access_url" in upload.json()["data"]
    assert "storage_key" not in upload.json()["data"]
    assert TrainingRecord.objects.get(id=int(record_id)).media_items.count() == 1


def test_release_error_order_includes_stable_409() -> None:
    owner = make_account("13800004710", Role.Code.OWNER)
    client = session_client(owner)
    venue = Venue.objects.create(
        name="冲突场馆",
        address="地址",
        status=Venue.Status.ACTIVE,
    )
    response = client.patch(
        f"/api/v1/venues/{venue.id}",
        {"status": "active"},
        format="json",
        HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "venue_status_unchanged"


def test_owner_only_venue_write_and_hidden_detail_are_401_403_404() -> None:
    anonymous = APIClient().post(
        "/api/v1/venues",
        {"name": "匿名", "address": "地址"},
        format="json",
    )
    assert anonymous.status_code == 401
    assert anonymous.json()["error"]["code"] == "authentication_required"

    coach_account = make_account("13800004720", Role.Code.COACH)
    coach_client = session_client(coach_account)
    forbidden = coach_client.post(
        "/api/v1/venues",
        {"name": "越权", "address": "地址"},
        format="json",
        HTTP_X_CSRFTOKEN=coach_client.cookies["csrftoken"].value,
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "permission_denied"

    hidden = coach_client.get("/api/v1/venues/999999")
    assert hidden.status_code == 404
    assert hidden.json()["error"]["code"] == "resource_not_found"
