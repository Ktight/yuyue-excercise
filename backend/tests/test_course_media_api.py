from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework.test import APIClient

from application.ports import TemporaryAccess
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course, CourseMedia
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db

MINIMAL_JPEG = (
    b"\xff\xd8"
    b"\xff\xdb\x00\x43\x00" + b"\x01" * 64
    + b"\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00"
    + b"\xff\xc4\x00\x14\x00\x01" + b"\x00" * 15 + b"\x00"
    + b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00\x01\xff\xd9"
)


class Storage:
    def __init__(self):
        self.objects = {}
        self.calls = []

    def put(self, *, storage_key, stream, size, content_type):
        self.calls.append(("put", storage_key, content_type))
        self.objects[storage_key] = stream.read()

    def delete(self, *, storage_key):
        self.calls.append(("delete", storage_key))
        self.objects.pop(storage_key, None)

    def temporary_get_url(self, *, storage_key, ttl_seconds):
        self.calls.append(("sign", storage_key, ttl_seconds))
        return TemporaryAccess(
            access_url=f"https://media.test/{storage_key}",
            expires_at=timezone.now() + timedelta(seconds=ttl_seconds),
        )


def account(mobile, *roles):
    user = UserAccount.objects.create_user(mobile=mobile, password="Strong-test-password-42")
    for code in roles:
        AccountRole.objects.create(account=user, role=Role.objects.get(code=code))
    return user


def client(user):
    result = APIClient()
    result.force_login(user)
    return result


def context():
    owner = account("13800009100", "owner")
    coach_account = account("13800009101", "coach")
    member_account = account("13800009102", "member")
    outsider = account("13800009103", "member")
    coach = Coach.objects.create(name="课程教练", account=coach_account)
    member = Member.objects.create(name="课程会员", account=member_account, current_coach=coach)
    Member.objects.create(name="其他会员", account=outsider, current_coach=coach)
    venue = Venue.objects.create(name="课程场馆", address="地址", status=Venue.Status.ACTIVE)
    now = timezone.now()
    course = Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=3),
    )
    return owner, coach_account, member_account, outsider, course


def test_course_media_is_separate_scoped_and_owner_managed(monkeypatch):
    from interfaces.api.scheduling import views

    owner, coach, member, outsider, course = context()
    storage = Storage()
    monkeypatch.setattr(views, "_media_storage", lambda: storage)
    url = f"/api/v1/courses/{course.id}/media"

    created = client(owner).post(
        url,
        {"file": SimpleUploadedFile("cover.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
    )
    assert created.status_code == 201
    data = created.json()["data"]
    assert data["course_id"] == str(course.id)
    assert data["media_type"] == "image"
    assert "storage_key" not in data
    item = CourseMedia.objects.get(id=data["id"])
    assert item.storage_key.startswith(f"courses/{course.id}/")

    for actor in (owner, coach, member):
        response = client(actor).get(url)
        assert response.status_code == 200
        assert [value["id"] for value in response.json()["data"]] == [str(item.id)]
        assert "storage_key" not in response.json()["data"][0]
    assert client(outsider).get(url).status_code == 404
    assert client(coach).post(
        url,
        {"file": SimpleUploadedFile("forbidden.jpg", MINIMAL_JPEG, content_type="image/jpeg")},
        format="multipart",
    ).status_code == 403

    deleted = client(owner).delete(f"{url}/{item.id}")
    assert deleted.status_code == 204
    assert not CourseMedia.objects.filter(id=item.id).exists()
    assert [call[0] for call in storage.calls].count("put") == 1
    assert [call[0] for call in storage.calls].count("delete") == 1
