import pytest
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def account(mobile: str, password: str, *roles: str) -> UserAccount:
    value = UserAccount.objects.create_user(mobile=mobile, password=password)
    for code in roles:
        AccountRole.objects.create(account=value, role=Role.objects.get(code=code))
    return value


def logged_in_client(*, mobile: str, password: str) -> APIClient:
    client = APIClient(enforce_csrf_checks=True)
    assert client.get("/api/v1/auth/session").status_code == 401
    token = client.cookies["csrftoken"].value
    response = client.post(
        "/api/v1/auth/session",
        {"login": mobile, "password": password},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 200
    return client


def csrf(client: APIClient) -> str:
    return client.cookies["csrftoken"].value


def test_root_routes_real_session_csrf_and_owner_resource_flow() -> None:
    password = "Integration-password-42"
    owner = account("13800002300", password, "owner", "coach")
    client = logged_in_client(mobile=owner.mobile, password=password)

    identity = client.get("/api/v1/auth/session")
    assert identity.status_code == 200
    assert identity.json()["data"]["roles"] == ["coach", "owner"]

    rejected_without_csrf = client.post(
        "/api/v1/coaches", {"name": "Rejected coach"}, format="json"
    )
    assert rejected_without_csrf.status_code == 403
    assert not Coach.objects.filter(name="Rejected coach").exists()

    created_account = client.post(
        "/api/v1/accounts/",
        {
            "mobile": "13800002301",
            "password": "Another-password-42",
            "role_codes": ["member"],
        },
        format="json",
        HTTP_X_CSRFTOKEN=csrf(client),
    )
    assert created_account.status_code == 201

    created_coach = client.post(
        "/api/v1/coaches",
        {
            "name": "Integration coach",
            "mobile": "13800002305",
            "password": "Integration-coach-password-42",
        },
        format="json",
        HTTP_X_CSRFTOKEN=csrf(client),
    )
    created_venue = client.post(
        "/api/v1/venues",
        {"name": "Integration venue", "address": "Integration address"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(client),
    )
    assert created_coach.status_code == 201
    assert created_venue.status_code == 201
    assert client.get("/api/v1/accounts/").status_code == 200
    assert client.get("/api/v1/coaches").status_code == 200
    assert client.get("/api/v1/venues").status_code == 200

    logged_out = client.delete(
        "/api/v1/auth/session", HTTP_X_CSRFTOKEN=csrf(client)
    )
    assert logged_out.status_code == 204
    assert client.get("/api/v1/auth/session").status_code == 401


def test_cross_role_scopes_and_resource_hiding() -> None:
    password = "Integration-password-42"
    owner = account("13800002302", password, "owner")
    coach_account = account("13800002303", password, "coach")
    member_account = account("13800002304", password, "member")
    coach = Coach.objects.create(account=coach_account, name="Coach")
    member = Member.objects.create(
        account=member_account, current_coach=coach, name="Member"
    )
    venue = Venue.objects.create(
        name="Venue", address="Address", status=Venue.Status.ACTIVE
    )

    coach_client = logged_in_client(mobile=coach_account.mobile, password=password)
    coach_member_ids = [
        item["id"] for item in coach_client.get("/api/v1/members").json()["data"]
    ]
    assert coach_member_ids == [str(member.id)]
    assert coach_client.get("/api/v1/venues").json()["data"] == []
    assert coach_client.get(f"/api/v1/venues/{venue.id}").status_code == 404
    assert coach_client.get("/api/v1/accounts/").status_code == 403

    member_client = logged_in_client(mobile=member_account.mobile, password=password)
    member_ids = [
        item["id"] for item in member_client.get("/api/v1/members").json()["data"]
    ]
    assert member_ids == [str(member.id)]
    assert member_client.get(f"/api/v1/coaches/{coach.id}").status_code == 404

    owner_client = logged_in_client(mobile=owner.mobile, password=password)
    assert owner_client.get(f"/api/v1/venues/{venue.id}").status_code == 200


def test_root_error_semantics_cover_401_403_404_and_409() -> None:
    password = "Integration-password-42"
    owner = account("13800002305", password, "owner")
    coach = account("13800002306", password, "coach")
    venue = Venue.objects.create(
        name="Venue", address="Address", status=Venue.Status.ACTIVE
    )
    assert APIClient().get("/api/v1/venues").status_code == 401

    coach_client = logged_in_client(mobile=coach.mobile, password=password)
    forbidden = coach_client.post(
        "/api/v1/venues",
        {"name": "Forbidden venue", "address": "Address"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(coach_client),
    )
    assert forbidden.status_code == 403

    owner_client = logged_in_client(mobile=owner.mobile, password=password)
    assert owner_client.get("/api/v1/venues/999999").status_code == 404
    conflict = owner_client.patch(
        f"/api/v1/venues/{venue.id}",
        {"status": "active"},
        format="json",
        HTTP_X_CSRFTOKEN=csrf(owner_client),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "venue_status_unchanged"
