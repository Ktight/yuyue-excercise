from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db
PASSWORD = "Stage4-integration-password-42"


def _account(mobile, *roles):
    account = UserAccount.objects.create_user(mobile=mobile, password=PASSWORD)
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def _client(account):
    client = APIClient(enforce_csrf_checks=True)
    anonymous = client.get("/api/v1/auth/session")
    assert anonymous.status_code == 401
    token = client.cookies["csrftoken"].value
    login = client.post("/api/v1/auth/session", {"login": account.mobile, "password": PASSWORD},
                        format="json", HTTP_X_CSRFTOKEN=token)
    assert login.status_code == 200
    assert client.cookies["csrftoken"].value != token
    return client


def _csrf(client):
    return client.cookies["csrftoken"].value


def test_root_session_csrf_roles_and_availability_close_course_lifecycle():
    owner = _account("13800003500", "owner")
    coach_account = _account("13800003501", "coach")
    member_account = _account("13800003502", "member")
    owner_coach = _account("13800003503", "owner", "coach")
    coach = Coach.objects.create(name="教练", account=coach_account)
    member = Member.objects.create(name="会员", account=member_account, current_coach=coach)
    venue = Venue.objects.create(name="场馆", address="地址", status="active")
    starts = timezone.now() + timedelta(hours=2)
    payload = {"coach_id": coach.id, "member_id": member.id, "venue_id": venue.id,
               "starts_at": starts.isoformat(), "ends_at": (starts + timedelta(hours=1)).isoformat()}
    owner_client = _client(owner)
    assert owner_client.post("/api/v1/courses", payload, format="json").status_code == 403
    created = owner_client.post("/api/v1/courses", payload, format="json",
                                HTTP_X_CSRFTOKEN=_csrf(owner_client))
    assert created.status_code == 201
    course_id = created.json()["data"]["id"]
    for actor in (coach_account, member_account, owner_coach):
        assert _client(actor).get(f"/api/v1/courses/{course_id}").status_code == 200
    query = {"start_at": starts.isoformat(), "end_at": (starts + timedelta(hours=1)).isoformat()}
    assert owner_client.get(f"/api/v1/venues/{venue.id}/availability", query).json()["data"]["is_available"] is False
    cancelled = owner_client.post(f"/api/v1/courses/{course_id}/cancellation", {}, format="json",
                                  HTTP_X_CSRFTOKEN=_csrf(owner_client))
    assert cancelled.status_code == 200
    assert owner_client.get(f"/api/v1/venues/{venue.id}/availability", query).json()["data"]["is_available"] is True
    assert owner_client.delete(f"/api/v1/courses/{course_id}", HTTP_X_CSRFTOKEN=_csrf(owner_client)).status_code == 405


def test_real_course_guards_block_disable_reassign_and_unassign_until_cancelled():
    owner = _account("13800003510", "owner")
    old_account = _account("13800003511", "coach")
    new_account = _account("13800003512", "coach")
    member_account = _account("13800003513", "member")
    old = Coach.objects.create(name="原教练", account=old_account)
    new = Coach.objects.create(name="新教练", account=new_account)
    member = Member.objects.create(name="会员", account=member_account, current_coach=old)
    venue = Venue.objects.create(name="场馆", address="地址", status="active")
    starts = timezone.now() + timedelta(hours=2)
    course = Course.objects.create(coach=old, member=member, venue=venue,
                                   starts_at=starts, ends_at=starts + timedelta(hours=1))
    client = _client(owner)
    token = _csrf(client)
    guarded = [
        client.patch(f"/api/v1/coaches/{old.id}", {"status": "disabled"}, format="json", HTTP_X_CSRFTOKEN=token),
        client.patch(f"/api/v1/members/{member.id}", {"status": "disabled"}, format="json", HTTP_X_CSRFTOKEN=token),
        client.patch(f"/api/v1/venues/{venue.id}", {"status": "disabled"}, format="json", HTTP_X_CSRFTOKEN=token),
        client.put(f"/api/v1/members/{member.id}/coach-assignment", {"coach_id": str(new.id)},
                   format="json", HTTP_X_CSRFTOKEN=token),
        client.delete(f"/api/v1/members/{member.id}/coach-assignment", HTTP_X_CSRFTOKEN=token),
    ]
    assert [response.status_code for response in guarded] == [409] * 5
    assert {response.json()["error"]["code"] for response in guarded} == {"unfinished_course_exists"}
    cancelled = client.post(f"/api/v1/courses/{course.id}/cancellation", {}, format="json", HTTP_X_CSRFTOKEN=token)
    assert cancelled.status_code == 200
    reassigned = client.put(f"/api/v1/members/{member.id}/coach-assignment", {"coach_id": str(new.id)},
                            format="json", HTTP_X_CSRFTOKEN=token)
    assert reassigned.status_code == 200

