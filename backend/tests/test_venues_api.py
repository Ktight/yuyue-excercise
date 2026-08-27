from urllib.parse import parse_qs, urlparse
from datetime import timedelta

import pytest
from django.middleware.csrf import _get_new_csrf_string
from django.utils import timezone
from django.urls import include, path
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db

urlpatterns = [path("api/v1/", include("interfaces.api.venues.urls"))]


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create_user(
        mobile=mobile,
        password="Strong-test-password-42",
        status=status,
    )
    for code in roles:
        AccountRole.objects.create(
            account=account,
            role=Role.objects.get(code=code),
        )
    return account


def client_for(
    account: UserAccount | None = None, *, enforce_csrf: bool = False
) -> tuple[APIClient, str | None]:
    client = APIClient(enforce_csrf_checks=enforce_csrf)
    token = None
    if account is not None:
        client.force_login(account)
        if enforce_csrf:
            token = _get_new_csrf_string()
            client.cookies["csrftoken"] = token
    return client, token


def make_venues(count: int) -> list[Venue]:
    return [
        Venue.objects.create(
            name=f"场馆 {index}",
            address=f"地址 {index}",
            status=Venue.Status.ACTIVE,
        )
        for index in range(1, count + 1)
    ]


@pytest.mark.urls(__name__)
def test_anonymous_is_401_and_course_derived_roles_have_empty_list() -> None:
    owner = make_account("13800002200", "owner")
    coach = make_account("13800002201", "coach")
    member = make_account("13800002202", "member")
    make_venues(1)

    anonymous, _ = client_for()
    response = anonymous.get("/api/v1/venues")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"

    for account in (coach, member):
        client, _ = client_for(account)
        response = client.get("/api/v1/venues")
        assert response.status_code == 200
        assert response.json()["data"] == []
        assert response.json()["links"]["next"] is None

    owner_client, _ = client_for(owner)
    assert len(owner_client.get("/api/v1/venues").json()["data"]) == 1


@pytest.mark.urls(__name__)
def test_owner_cursor_pagination_is_opaque_and_stable() -> None:
    owner = make_account("13800002203", "owner")
    venues = make_venues(3)
    client, _ = client_for(owner)

    first = client.get("/api/v1/venues?page_size=2")
    assert first.status_code == 200
    payload = first.json()
    assert [item["id"] for item in payload["data"]] == [
        str(venues[0].id),
        str(venues[1].id),
    ]
    assert payload["meta"] == {"page_size": 2}
    next_link = payload["links"]["next"]
    cursor = parse_qs(urlparse(next_link).query)["cursor"][0]
    assert cursor != str(venues[1].id)

    second = client.get(next_link)
    assert second.status_code == 200
    assert [item["id"] for item in second.json()["data"]] == [str(venues[2].id)]
    assert second.json()["links"]["next"] is None


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("variant", ["tampered", "padded"])
def test_real_cursor_rejects_tampering_and_non_canonical_padding(
    variant: str,
) -> None:
    owner = make_account("13800002230", "owner")
    make_venues(2)
    client, _ = client_for(owner)
    first = client.get("/api/v1/venues?page_size=1")
    cursor = parse_qs(urlparse(first.json()["links"]["next"]).query)["cursor"][0]
    if variant == "tampered":
        replacement = "A" if cursor[-1] != "A" else "B"
        invalid_cursor = cursor[:-1] + replacement
    else:
        invalid_cursor = cursor + "="

    response = client.get(
        f"/api/v1/venues?page_size=1&cursor={invalid_cursor}"
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.json()["error"]["details"]["fields"]["cursor"] == [
        {"code": "invalid_cursor", "message": "游标无效。"}
    ]


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    "query",
    [
        "?status=active",
        "?page_size=0",
        "?page_size=2&page_size=3",
        "?cursor=not-a-valid-cursor",
    ],
)
def test_list_strictly_rejects_unknown_invalid_duplicate_and_bad_cursor(
    query: str,
) -> None:
    owner = make_account(f"1380000221{len(query)}", "owner")
    client, _ = client_for(owner)
    response = client.get(f"/api/v1/venues{query}")
    assert response.status_code == 400
    assert response.json()["error"]["code"] in {"invalid_request", "validation_error"}


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    ("query", "field", "field_code"),
    [
        ("?page_size=101", "page_size", "max_value"),
        ("?page_size=not-an-integer", "page_size", "invalid"),
        ("?cursor=first&cursor=second", "cursor", "duplicate_parameter"),
        ("?cursor=not-a-valid-cursor", "cursor", "invalid_cursor"),
    ],
)
def test_pagination_errors_have_stable_field_codes(
    query: str,
    field: str,
    field_code: str,
) -> None:
    owner = make_account("13800002231", "owner")
    client, _ = client_for(owner)
    response = client.get(f"/api/v1/venues{query}")
    assert response.status_code == 400
    assert response.json()["error"]["details"]["fields"][field][0][
        "code"
    ] == field_code


@pytest.mark.urls(__name__)
def test_write_requires_csrf_and_owner_permission() -> None:
    owner = make_account("13800002220", "owner")
    coach = make_account("13800002221", "coach")

    missing, _ = client_for(owner, enforce_csrf=True)
    missing.cookies.pop("csrftoken", None)
    denied = missing.post(
        "/api/v1/venues",
        {"name": "新馆", "address": "地址"},
        format="json",
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "csrf_failed"

    coach_client, coach_token = client_for(coach, enforce_csrf=True)
    forbidden = coach_client.post(
        "/api/v1/venues",
        {"name": "越权", "address": "地址"},
        format="json",
        HTTP_X_CSRFTOKEN=coach_token,
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "permission_denied"


@pytest.mark.urls(__name__)
def test_owner_coach_union_creates_reads_and_updates() -> None:
    actor = make_account("13800002222", "owner", "coach")
    client, token = client_for(actor, enforce_csrf=True)
    created = client.post(
        "/api/v1/venues",
        {"name": " 联合馆 ", "image": "data:image/webp;base64,AA==", "address": " 地址 ", "contact": "123"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert created.status_code == 201
    assert created.json()["data"]["id"].isdigit()
    assert created.json()["data"]["name"] == "联合馆"
    assert created.json()["data"]["image"] == "data:image/webp;base64,AA=="
    venue_id = created.json()["data"]["id"]

    updated = client.patch(
        f"/api/v1/venues/{venue_id}",
        {"image": "data:image/webp;base64,BB==", "contact": "456"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["contact"] == "456"
    assert updated.json()["data"]["image"] == "data:image/webp;base64,BB=="
    assert client.get(f"/api/v1/venues/{venue_id}").status_code == 200


@pytest.mark.urls(__name__)
def test_detail_scope_hides_venue_before_write_validation() -> None:
    coach = make_account("13800002223", "coach")
    venue = make_venues(1)[0]
    client, token = client_for(coach, enforce_csrf=True)
    response = client.patch(
        f"/api/v1/venues/{venue.id}",
        {"unknown": "value"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "resource_not_found"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize(
    "body",
    [
        {},
        {"unknown": "value"},
        {"name": "混合", "status": "disabled"},
        {"status": None},
    ],
)
def test_patch_strictly_rejects_empty_unknown_mixed_and_null_fields(body: dict) -> None:
    owner = make_account(f"1380000223{len(str(body))}", "owner")
    venue = make_venues(1)[0]
    client, token = client_for(owner, enforce_csrf=True)
    response = client.patch(
        f"/api/v1/venues/{venue.id}",
        body,
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] in {"invalid_request", "validation_error"}
    venue.refresh_from_db()
    assert venue.name == "场馆 1"
    assert venue.status == "active"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("method", ["post", "patch"])
@pytest.mark.parametrize("raw_body", ["[]", '"invalid"', "null"])
def test_write_endpoints_reject_non_object_json_without_500(
    method: str,
    raw_body: str,
) -> None:
    owner = make_account("13800002232", "owner")
    venue = make_venues(1)[0]
    client, token = client_for(owner, enforce_csrf=True)
    url = "/api/v1/venues" if method == "post" else f"/api/v1/venues/{venue.id}"
    before_count = Venue.objects.count()

    response = getattr(client, method)(
        url,
        raw_body,
        content_type="application/json",
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert Venue.objects.count() == before_count
    venue.refresh_from_db()
    assert venue.name == "场馆 1"


@pytest.mark.urls(__name__)
def test_repeated_status_is_409_and_unknown_media_type_is_415() -> None:
    owner = make_account("13800002224", "owner")
    venue = make_venues(1)[0]
    client, token = client_for(owner, enforce_csrf=True)
    conflict = client.patch(
        f"/api/v1/venues/{venue.id}",
        {"status": "active"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "venue_status_unchanged"

    unsupported = client.post(
        "/api/v1/venues",
        data="name=x",
        content_type="text/plain",
        HTTP_X_CSRFTOKEN=token,
    )
    assert unsupported.status_code == 415
    assert unsupported.json()["error"]["code"] == "unsupported_media_type"


@pytest.mark.urls(__name__)
def test_non_list_endpoints_reject_query_parameters() -> None:
    owner = make_account("13800002225", "owner")
    venue = make_venues(1)[0]
    client, token = client_for(owner, enforce_csrf=True)
    assert client.get(f"/api/v1/venues/{venue.id}?expand=all").status_code == 400
    response = client.patch(
        f"/api/v1/venues/{venue.id}?dry_run=true",
        {"contact": "不会写入"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 400
    venue.refresh_from_db()
    assert venue.contact == ""


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("method", ["get", "patch"])
@pytest.mark.parametrize("target", ["hidden", "missing"])
def test_detail_scope_404_precedes_unknown_query_validation(
    method: str,
    target: str,
) -> None:
    owner = make_account("13800002233", "owner")
    coach = make_account("13800002234", "coach")
    venue = make_venues(1)[0]
    actor = coach if target == "hidden" else owner
    venue_id = venue.id if target == "hidden" else 999999
    client, token = client_for(actor, enforce_csrf=True)
    response = getattr(client, method)(
        f"/api/v1/venues/{venue_id}?unexpected=true",
        {"contact": "不应写入"} if method == "patch" else None,
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "resource_not_found"
    venue.refresh_from_db()
    assert venue.contact == ""


@pytest.mark.urls(__name__)
def test_real_course_drives_visibility_and_blocks_venue_disable() -> None:
    owner = make_account("13800002226", "owner")
    coach_account = make_account("13800002227", "coach")
    coach = Coach.objects.create(account=coach_account, name="课程教练")
    member = Member.objects.create(current_coach=coach, name="课程会员")
    venue = make_venues(1)[0]
    starts_at = timezone.now() + timedelta(hours=1)
    Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=starts_at, ends_at=starts_at + timedelta(hours=1),
    )
    coach_client, _ = client_for(coach_account)
    visible = coach_client.get("/api/v1/venues")
    assert visible.status_code == 200
    assert [item["id"] for item in visible.json()["data"]] == [str(venue.id)]

    owner_client, token = client_for(owner, enforce_csrf=True)
    blocked = owner_client.patch(
        f"/api/v1/venues/{venue.id}",
        {"status": "disabled"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "unfinished_course_exists"
    venue.refresh_from_db()
    assert venue.status == Venue.Status.ACTIVE
