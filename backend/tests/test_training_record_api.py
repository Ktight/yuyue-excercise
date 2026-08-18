import base64
from datetime import timedelta
import json
from urllib.parse import parse_qs, urlparse

import pytest
from django.conf import settings
from django.core import signing
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.training.models import TrainingRecord
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def roles():
    for code in Role.Code.values:
        Role.objects.get_or_create(code=code)


def account(mobile, *role_codes, status=UserAccount.Status.ACTIVE):
    user = UserAccount.objects.create_user(mobile=mobile, password="Api-password-42", status=status)
    for code in role_codes:
        AccountRole.objects.create(account=user, role=Role.objects.get(code=code))
    return user


def context(prefix=1, *, starts_at=None):
    coach_user = account(f"137420{prefix:05d}", Role.Code.COACH)
    member_user = account(f"137421{prefix:05d}", Role.Code.MEMBER)
    coach = Coach.objects.create(account=coach_user, name=f"coach-{prefix}")
    member = Member.objects.create(account=member_user, name=f"member-{prefix}", current_coach=coach)
    venue = Venue.objects.create(name=f"venue-{prefix}", address="address", status=Venue.Status.ACTIVE)
    start = starts_at or timezone.now() - timedelta(hours=2)
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=start, ends_at=start + timedelta(hours=1))
    return coach_user, member_user, course


def client(user=None, *, csrf=False):
    result = APIClient(enforce_csrf_checks=csrf)
    if user:
        result.force_login(user)
    return result


def record(course, text="work"):
    return TrainingRecord.objects.create(course=course, action_teaching=text)


def signed_cursor(data, salt):
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("ascii")
    payload = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return signing.Signer(key=settings.SECRET_KEY, salt=salt).sign(payload)


def test_real_root_routes_auth_scope_and_stable_dto():
    coach, member, course = context(1)
    item = record(course)
    assert client().get("/api/v1/training-records").status_code == 401
    for actor in (coach, member):
        response = client(actor).get(f"/api/v1/training-records/{item.id}")
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["id"] == str(item.id) and data["course_id"] == str(course.id)
        assert data["coach_name"] == course.coach.name
        assert data["member_name"] == course.member.name
        assert data["venue_name"] == course.venue.name
        assert data["starts_at"].endswith("Z") and data["media"] == []
    outsider, _, _ = context(2)
    assert client(outsider).get(f"/api/v1/training-records/{item.id}").status_code == 404
    assert client(coach).get("/api/v1/training-records/01").status_code == 404


def test_create_patch_are_strict_scope_first_and_use_commands_once(monkeypatch):
    coach, _, course = context(3)
    outsider, _, _ = context(4)
    from interfaces.api.training import views
    calls = {"create": 0, "update": 0}
    real_create, real_update = views.create_training_record, views.update_training_record
    def create(**kwargs):
        calls["create"] += 1
        return real_create(**kwargs)
    def update(**kwargs):
        calls["update"] += 1
        return real_update(**kwargs)
    monkeypatch.setattr(views, "create_training_record", create)
    monkeypatch.setattr(views, "update_training_record", update)

    hidden = client(outsider).post(f"/api/v1/courses/{course.id}/training-record", {"unknown": 1}, format="json")
    assert hidden.status_code == 404
    bad = client(coach).post(f"/api/v1/courses/{course.id}/training-record", {"unknown": 1}, format="json")
    assert bad.status_code == 400 and TrainingRecord.objects.count() == 0
    created = client(coach).post(f"/api/v1/courses/{course.id}/training-record", {"action_teaching": "work"}, format="json")
    assert created.status_code == 201 and calls["create"] == 1
    item_id = created.json()["data"]["id"]
    patched = client(coach).patch(f"/api/v1/training-records/{item_id}", {"completion_notes": "done"}, format="json")
    assert patched.status_code == 200 and patched.json()["data"]["completion_notes"] == "done"
    assert calls["update"] == 1


def test_course_member_records_are_independent_and_member_scoped():
    coach, primary_account, course = context(5)
    secondary_account = account("13742100006", Role.Code.MEMBER)
    secondary = Member.objects.create(
        account=secondary_account,
        name="member-secondary",
        current_coach=course.coach,
    )
    course.participants.add(course.member, secondary)

    primary = client(coach).post(
        f"/api/v1/courses/{course.id}/members/{course.member_id}/training-record",
        {"action_teaching": "primary"},
        format="json",
    )
    secondary_response = client(coach).post(
        f"/api/v1/courses/{course.id}/members/{secondary.id}/training-record",
        {"action_teaching": "secondary"},
        format="json",
    )

    assert primary.status_code == secondary_response.status_code == 201
    assert primary.json()["data"]["member_id"] == str(course.member_id)
    assert secondary_response.json()["data"]["member_id"] == str(secondary.id)
    assert TrainingRecord.objects.filter(course=course).count() == 2

    primary_list = client(primary_account).get("/api/v1/training-records")
    secondary_list = client(secondary_account).get("/api/v1/training-records")
    assert [item["member_id"] for item in primary_list.json()["data"]] == [
        str(course.member_id)
    ]
    assert [item["member_id"] for item in secondary_list.json()["data"]] == [
        str(secondary.id)
    ]
    assert client(primary_account).get(
        f"/api/v1/training-records/{secondary_response.json()['data']['id']}"
    ).status_code == 404


@pytest.mark.parametrize("payload", [None, [], 3, True, {"action_teaching": None}, {"action_teaching": 3}])
def test_record_json_shape_and_types_are_strict(payload):
    coach, _, course = context(10)
    response = client(coach).post(f"/api/v1/courses/{course.id}/training-record", payload, format="json")
    assert response.status_code == 400
    assert not TrainingRecord.objects.exists()


def test_record_writes_require_json_and_real_csrf():
    coach, _, course = context(20)
    assert client(coach).post(f"/api/v1/courses/{course.id}/training-record", "x", content_type="text/plain").status_code == 415
    assert client(coach, csrf=True).post(f"/api/v1/courses/{course.id}/training-record",
                                         {"action_teaching": "x"}, format="json").status_code == 403
    assert not TrainingRecord.objects.exists()


def test_duplicate_json_fields_are_rejected_without_a_write():
    coach, _, course = context(21)
    response = client(coach).post(
        f"/api/v1/courses/{course.id}/training-record",
        '{"action_teaching":"one","action_teaching":"two"}',
        content_type="application/json",
    )
    assert response.status_code == 400
    assert not TrainingRecord.objects.exists()

    item = record(course)
    duplicate_patch = client(coach).patch(
        f"/api/v1/training-records/{item.id}",
        '{"completion_notes":"one","completion_notes":"two"}',
        content_type="application/json",
    )
    assert duplicate_patch.status_code == 400


def test_record_cursor_is_signed_canonical_and_has_no_tie_gaps():
    coach, _, course1 = context(30)
    _, _, course2 = context(31, starts_at=course1.starts_at)
    course2.coach = course1.coach
    course2.member.current_coach = course1.coach
    course2.member.save(update_fields=["current_coach"])
    course2.save(update_fields=["coach"])
    record(course1, "one"); record(course2, "two")
    first = client(coach).get("/api/v1/training-records?page_size=1")
    assert first.status_code == 200
    cursor = parse_qs(urlparse(first.json()["links"]["next"]).query)["cursor"][0]
    second = client(coach).get(f"/api/v1/training-records?page_size=1&cursor={cursor}")
    assert second.status_code == 200
    assert first.json()["data"][0]["id"] != second.json()["data"][0]["id"]
    assert client(coach).get(f"/api/v1/training-records?cursor={cursor[:-1]}x").status_code == 400
    payload, signature = cursor.rsplit(":", 1)
    for bad_cursor in (f"x{payload[1:]}:{signature}", f"{payload}:{signature[:-1]}x", f"{payload}=:{signature}"):
        response = client(coach).get(f"/api/v1/training-records?cursor={bad_cursor}")
        assert response.status_code == 400
        assert response.json()["error"]["request_id"] == response["X-Request-ID"]
    assert client(coach).get("/api/v1/training-records?page_size=1&page_size=2").status_code == 400
    assert client(coach).get("/api/v1/training-records?page_size=100").status_code == 200


@pytest.mark.parametrize(
    "text",
    ["2026-08-11T08:00:00+00:00", "2026-08-11T16:00:00+08:00", "2026-08-11T08:00:00.000000Z"],
)
def test_validly_signed_record_cursor_rejects_equivalent_noncanonical_time(text):
    coach, _, _ = context(40)
    cursor = signed_cursor(
        {"id": 1, "starts_at": text},
        "interfaces.api.training.training-record-cursor.v1",
    )
    response = client(coach).get(f"/api/v1/training-records?cursor={cursor}")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_course_singleton_get_has_strict_query_and_scope_aware_404():
    coach, _, course = context(50)
    item = record(course)
    assert client(coach).get(f"/api/v1/courses/{course.id}/training-record").json()["data"]["id"] == str(item.id)
    assert client(coach).get(f"/api/v1/courses/{course.id}/training-record?x=1").status_code == 400
    assert client(coach).get(f"/api/v1/courses/{course.id}/training-record?x=1&x=2").status_code == 400
    outsider, _, _ = context(51)
    assert client(outsider).get(f"/api/v1/courses/{course.id}/training-record").status_code == 404


def test_record_patch_requires_csrf_and_succeeds_with_real_cookie_token():
    coach, _, course = context(55)
    item = record(course)
    url = f"/api/v1/training-records/{item.id}"
    protected = client(coach, csrf=True)
    assert protected.patch(url, {"completion_notes": "blocked"}, format="json").status_code == 403
    protected.get("/api/v1/auth/session")
    token = protected.cookies["csrftoken"].value
    success = protected.patch(
        url, {"completion_notes": "allowed"}, format="json", HTTP_X_CSRFTOKEN=token
    )
    assert success.status_code == 200
    assert success.json()["data"]["completion_notes"] == "allowed"


@pytest.mark.parametrize("payload", [[], 1, True, None, {"unknown": "x"}])
def test_patch_rejects_nonobject_null_and_unknown_without_changing_record(payload):
    coach, _, course = context(60)
    item = record(course)
    response = client(coach).patch(f"/api/v1/training-records/{item.id}", payload, format="json")
    assert response.status_code == 400
    item.refresh_from_db()
    assert item.action_teaching == "work"


def test_record_write_role_union_and_disabled_history_scope_are_exact():
    coach, member_user, course = context(70)
    item = record(course)
    owner = account("13742999970", Role.Code.OWNER)
    AccountRole.objects.create(account=coach, role=Role.objects.get(code=Role.Code.OWNER))
    assert client(coach).patch(f"/api/v1/training-records/{item.id}",
                               {"completion_notes": "own"}, format="json").status_code == 200
    assert client(owner).patch(f"/api/v1/training-records/{item.id}",
                               {"completion_notes": "owner"}, format="json").status_code == 403

    course.member.status = Member.Status.DISABLED
    course.member.save(update_fields=["status"])
    assert client(member_user).get(f"/api/v1/training-records/{item.id}").status_code == 200

    _, future_member, future_course = context(71, starts_at=timezone.now() + timedelta(hours=2))
    future = record(future_course)
    future_course.member.status = Member.Status.DISABLED
    future_course.member.save(update_fields=["status"])
    assert client(future_member).get(f"/api/v1/training-records/{future.id}").status_code == 404
