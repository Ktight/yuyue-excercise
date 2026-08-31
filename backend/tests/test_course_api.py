import base64
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from django.urls import include, path
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course, CourseParticipant
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db

urlpatterns = [
    path("api/v1/auth/", include("interfaces.api.auth.urls")),
    path("api/v1/", include("interfaces.api.scheduling.urls")),
]


def account(mobile, *roles):
    result = UserAccount.objects.create_user(mobile=mobile, password="Strong-test-password-42")
    for code in roles:
        AccountRole.objects.create(account=result, role=Role.objects.get(code=code))
    return result


def client_for(user=None, *, csrf=False):
    client = APIClient(enforce_csrf_checks=csrf)
    if user:
        client.force_login(user)
    return client


def fixture():
    owner = account("13800003400", "owner")
    coach_account = account("13800003401", "coach")
    member_account = account("13800003402", "member")
    coach = Coach.objects.create(name="教练", account=coach_account)
    member = Member.objects.create(name="会员", account=member_account, current_coach=coach)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    now = timezone.now()
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=3))
    return owner, coach_account, member_account, coach, member, venue, course, now


@pytest.mark.urls(__name__)
def test_anonymous_401_and_role_scopes_use_string_ids_utc_and_explicit_status() -> None:
    owner, coach_user, member_user, _, _, _, course, _ = fixture()
    assert client_for().get("/api/v1/courses").status_code == 401
    for actor in (owner, coach_user, member_user):
        response = client_for(actor).get(f"/api/v1/courses/{course.id}")
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["id"] == str(course.id)
        assert data["coach_name"] == course.coach.name
        assert data["member_name"] == course.member.name
        assert data["venue_name"] == course.venue.name
        assert data["display_status"] == "scheduled"
        assert data["starts_at"].endswith("Z") and data["ends_at"].endswith("Z")


@pytest.mark.urls(__name__)
def test_member_cancels_only_their_booking_without_cancelling_the_course() -> None:
    owner, _, member_user, coach, member, venue, course, now = fixture()

    cancelled = client_for(member_user).post(
        f"/api/v1/courses/{course.id}/cancellation",
        {"cancellation_reason": "会员取消预约"},
        format="json",
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["schedule_status"] == "scheduled"
    course.refresh_from_db()
    assert course.schedule_status == Course.ScheduleStatus.SCHEDULED
    booking = CourseParticipant.objects.get(course=course, member=member)
    assert booking.status == CourseParticipant.Status.CANCELLED
    assert booking.cancelled_by_id == member_user.id
    assert booking.cancellation_reason == "会员取消预约"

    other_member_user = account("13800003403", "member")
    other_member = Member.objects.create(
        name="其他会员", account=other_member_user, current_coach=coach,
    )
    other_course = Course.objects.create(
        coach=coach,
        member=other_member,
        venue=venue,
        starts_at=now + timedelta(hours=4),
        ends_at=now + timedelta(hours=5),
    )
    hidden = client_for(member_user).post(
        f"/api/v1/courses/{other_course.id}/cancellation", {}, format="json",
    )
    assert hidden.status_code == 404
    other_course.refresh_from_db()
    assert other_course.schedule_status == Course.ScheduleStatus.SCHEDULED

    started = Course.objects.create(
        coach=coach,
        member=member,
        venue=venue,
        starts_at=now - timedelta(minutes=10),
        ends_at=now + timedelta(minutes=50),
    )
    too_late = client_for(member_user).post(
        f"/api/v1/courses/{started.id}/cancellation", {}, format="json",
    )
    assert too_late.status_code == 409
    started.refresh_from_db()
    assert started.schedule_status == Course.ScheduleStatus.SCHEDULED


@pytest.mark.urls(__name__)
def test_owner_post_patch_cancel_each_calls_real_public_command_once(monkeypatch) -> None:
    from interfaces.api.scheduling import views
    owner, _, _, coach, member, venue, _, now = fixture()
    calls = {"create": [], "update": [], "cancel": []}
    for key, name in (("create", "create_course"), ("update", "update_course"), ("cancel", "cancel_course")):
        real = getattr(views, name)
        def wrapper_factory(label, command):
            def wrapped(**kwargs):
                calls[label].append(kwargs)
                return command(**kwargs)
            return wrapped
        monkeypatch.setattr(views, name, wrapper_factory(key, real))
    starts = now + timedelta(hours=5)
    created = client_for(owner).post("/api/v1/courses", {
        "coach_id": coach.id, "member_id": member.id, "venue_id": venue.id,
        "starts_at": starts.isoformat(), "ends_at": (starts + timedelta(hours=1)).isoformat(),
    }, format="json")
    course_id = created.json()["data"]["id"]
    patched = client_for(owner).patch(f"/api/v1/courses/{course_id}", {
        "starts_at": (starts + timedelta(hours=1)).isoformat(),
        "ends_at": (starts + timedelta(hours=2)).isoformat(),
    }, format="json")
    cancelled = client_for(owner).post(f"/api/v1/courses/{course_id}/cancellation",
                                       {"cancellation_reason": "有事"}, format="json")
    assert (created.status_code, patched.status_code, cancelled.status_code) == (201, 200, 200)
    assert {key: len(value) for key, value in calls.items()} == {"create": 1, "update": 1, "cancel": 1}
    assert cancelled.json()["data"]["schedule_status"] == "cancelled"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("payload", [[], "x", None, 0, True])
def test_writes_reject_non_object_json(payload) -> None:
    owner, _, _, _, _, _, course, _ = fixture()
    response = client_for(owner).patch(f"/api/v1/courses/{course.id}", payload, format="json")
    assert response.status_code == 400


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("payload", [
    {"unexpected": 1}, {"cancelled_at": "2026-01-01T00:00:00Z"},
    {"starts_at": "2026-01-01T00:00:00", "ends_at": "2026-01-01T01:00:00"},
    {"coach_id": "1"}, {},
])
def test_patch_strictly_rejects_unknown_cancel_naive_wrong_type_and_empty(payload) -> None:
    owner, _, _, _, _, _, course, _ = fixture()
    response = client_for(owner).patch(f"/api/v1/courses/{course.id}", payload, format="json")
    assert response.status_code == 400
    assert response.json()["error"]["code"] in {"invalid_request", "validation_error"}


@pytest.mark.urls(__name__)
def test_error_order_is_401_then_hidden_404_then_visible_403_then_business_409() -> None:
    owner, coach_user, member_user, coach, member, venue, course, now = fixture()
    hidden_member = Member.objects.create(name="隐藏会员")
    hidden = Course.objects.create(coach=Coach.objects.create(name="隐藏教练"), member=hidden_member,
                                   venue=venue, starts_at=now + timedelta(hours=5), ends_at=now + timedelta(hours=6))
    assert client_for().patch(f"/api/v1/courses/{course.id}", {}, format="json").status_code == 401
    assert client_for(coach_user).patch(f"/api/v1/courses/{hidden.id}", {"unexpected": 1}, format="json").status_code == 404
    assert client_for(member_user).patch(f"/api/v1/courses/{course.id}", {
        "starts_at": (now + timedelta(hours=4)).isoformat(),
        "ends_at": (now + timedelta(hours=5)).isoformat(),
    }, format="json").status_code == 403
    conflict = client_for(owner).post("/api/v1/courses", {
        "coach_id": coach.id, "member_id": member.id, "venue_id": venue.id,
        "starts_at": course.starts_at.isoformat(), "ends_at": course.ends_at.isoformat(),
    }, format="json")
    assert conflict.status_code == 409 and conflict.json()["error"]["code"] == "course_time_conflict"


@pytest.mark.urls(__name__)
def test_list_signed_canonical_cursor_and_strict_queries() -> None:
    owner, _, _, coach, member, venue, _, now = fixture()
    for i in range(4):
        Course.objects.create(coach=coach, member=member, venue=venue,
                              starts_at=now + timedelta(hours=10 + i), ends_at=now + timedelta(hours=11 + i))
    client = client_for(owner)
    first = client.get("/api/v1/courses?page_size=2")
    second = client.get(first.json()["links"]["next"])
    assert first.status_code == second.status_code == 200
    assert {x["id"] for x in first.json()["data"]}.isdisjoint({x["id"] for x in second.json()["data"]})
    cursor = parse_qs(urlparse(first.json()["links"]["next"]).query)["cursor"][0]
    payload, signature = cursor.rsplit(":", 1)
    tampered_payload = base64.urlsafe_b64encode(b'{"id":999}').decode().rstrip("=")
    tampered_payload_cursor = f"{tampered_payload}:{signature}"
    replacement = "A" if signature[-1] != "A" else "B"
    tampered_signature_cursor = f"{payload}:{signature[:-1]}{replacement}"
    assert tampered_payload_cursor != cursor
    assert tampered_signature_cursor != cursor
    for url in (
        f"/api/v1/courses?page_size=2&cursor={tampered_payload_cursor}",
        f"/api/v1/courses?page_size=2&cursor={tampered_signature_cursor}",
        f"/api/v1/courses?page_size=2&cursor={cursor}=",
        "/api/v1/courses?page_size=2&page_size=3",
        "/api/v1/courses?status=scheduled",
    ):
        response = client.get(url)
        assert response.status_code == 400


@pytest.mark.urls(__name__)
def test_venue_availability_and_course_list_are_owner_only_and_strict() -> None:
    owner, coach_user, _, _, _, venue, course, _ = fixture()
    client = client_for(owner)
    adjacent = client.get(f"/api/v1/venues/{venue.id}/availability", {
        "start_at": course.ends_at.isoformat(), "end_at": (course.ends_at + timedelta(hours=1)).isoformat(),
    })
    assert adjacent.status_code == 200 and adjacent.json()["data"]["is_available"] is True
    assert client.get(f"/api/v1/venues/{venue.id}/courses").status_code == 200
    assert client_for(coach_user).get(f"/api/v1/venues/{venue.id}/courses").status_code == 403
    for query in ({"start_at": "2026-01-01T00:00:00", "end_at": "2026-01-01T01:00:00Z"},
                  [("start_at", course.ends_at.isoformat()), ("start_at", course.ends_at.isoformat()),
                   ("end_at", (course.ends_at + timedelta(hours=1)).isoformat())]):
        assert client.get(f"/api/v1/venues/{venue.id}/availability", query).status_code == 400


@pytest.mark.urls(__name__)
def test_write_requires_real_session_csrf() -> None:
    owner, _, _, coach, member, venue, _, now = fixture()
    payload = {"coach_id": coach.id, "member_id": member.id, "venue_id": venue.id,
               "starts_at": (now + timedelta(hours=8)).isoformat(),
               "ends_at": (now + timedelta(hours=9)).isoformat()}
    missing = client_for(owner, csrf=True).post("/api/v1/courses", payload, format="json")
    assert missing.status_code == 403 and missing.json()["error"]["code"] == "csrf_failed"
    client = APIClient(enforce_csrf_checks=True)
    anonymous = client.get("/api/v1/auth/session")
    token = anonymous.cookies["csrftoken"].value
    login = client.post("/api/v1/auth/session", {"login": owner.mobile, "password": "Strong-test-password-42"},
                        format="json", HTTP_X_CSRFTOKEN=token)
    latest = client.cookies["csrftoken"].value
    response = client.post("/api/v1/courses", payload, format="json", HTTP_X_CSRFTOKEN=latest)
    assert login.status_code == 200 and latest != token and response.status_code == 201


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("method,url", [
    ("delete", "/api/v1/courses/{id}"),
    ("delete", "/api/v1/courses/{id}/cancellation"),
    ("post", "/api/v1/venues/{id}/availability"),
])
def test_no_delete_restore_or_extra_methods(method, url) -> None:
    owner, _, _, _, _, venue, course, _ = fixture()
    target = venue.id if "venues" in url else course.id
    response = getattr(client_for(owner), method)(url.format(id=target), {}, format="json")
    assert response.status_code == 405


@pytest.mark.urls(__name__)
def test_owner_coach_union_and_disabled_profiles_keep_only_history() -> None:
    owner_coach = account("13800003420", "owner", "coach")
    coach = Coach.objects.create(name="组合教练", account=owner_coach)
    member = Member.objects.create(name="会员", current_coach=coach)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    now = timezone.now()
    own = Course.objects.create(coach=coach, member=member, venue=venue,
                                starts_at=now + timedelta(hours=1), ends_at=now + timedelta(hours=2))
    other_coach = Coach.objects.create(name="其他教练")
    other_member = Member.objects.create(name="其他会员", current_coach=other_coach)
    other = Course.objects.create(coach=other_coach, member=other_member, venue=venue,
                                  starts_at=now + timedelta(hours=3), ends_at=now + timedelta(hours=4))
    assert {x["id"] for x in client_for(owner_coach).get("/api/v1/courses").json()["data"]} == {str(own.id), str(other.id)}

    coach_only = account("13800003421", "coach")
    disabled_coach = Coach.objects.create(name="停用教练", account=coach_only, status=Coach.Status.DISABLED)
    disabled_member_account = account("13800003422", "member")
    disabled_member = Member.objects.create(name="停用会员", account=disabled_member_account,
                                            current_coach=disabled_coach, status=Member.Status.DISABLED)
    old = Course.objects.create(coach=disabled_coach, member=disabled_member, venue=venue,
                                starts_at=now - timedelta(hours=2), ends_at=now - timedelta(hours=1))
    Course.objects.create(coach=disabled_coach, member=disabled_member, venue=venue,
                          starts_at=now + timedelta(hours=5), ends_at=now + timedelta(hours=6))
    assert [x["id"] for x in client_for(coach_only).get("/api/v1/courses").json()["data"]] == [str(old.id)]
    assert [x["id"] for x in client_for(disabled_member_account).get("/api/v1/courses").json()["data"]] == [str(old.id)]


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("path", ["/api/v1/courses/01", "/api/v1/courses/0", "/api/v1/courses/-1",
                                  "/api/v1/venues/01/courses", "/api/v1/venues/0/availability"])
def test_noncanonical_path_ids_do_not_resolve(path) -> None:
    owner = account("13800003430", "owner")
    assert client_for(owner).get(path).status_code == 404


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("payload", [{"unexpected": 1}, {"cancellation_reason": 42}, [], None])
def test_cancellation_body_is_strict(payload) -> None:
    owner, _, _, _, _, _, course, _ = fixture()
    if payload is None:
        response = client_for(owner).post(f"/api/v1/courses/{course.id}/cancellation",
                                          data="null", content_type="application/json")
    else:
        response = client_for(owner).post(f"/api/v1/courses/{course.id}/cancellation", payload, format="json")
    assert response.status_code == 400
    course.refresh_from_db()
    assert course.schedule_status == Course.ScheduleStatus.SCHEDULED


@pytest.mark.urls(__name__)
def test_patch_and_cancellation_also_require_csrf() -> None:
    owner, _, _, _, _, _, course, now = fixture()
    client = client_for(owner, csrf=True)
    patched = client.patch(f"/api/v1/courses/{course.id}", {
        "starts_at": (now + timedelta(hours=4)).isoformat(),
        "ends_at": (now + timedelta(hours=5)).isoformat(),
    }, format="json")
    cancelled = client.post(f"/api/v1/courses/{course.id}/cancellation", {}, format="json")
    assert patched.status_code == cancelled.status_code == 403
    assert patched.json()["error"]["code"] == cancelled.json()["error"]["code"] == "csrf_failed"


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("payload", [
    [], "invalid", None, 42, True,
    {"coach_id": 1, "member_id": 1, "venue_id": 1,
     "starts_at": "2026-01-01T00:00:00", "ends_at": "2026-01-01T01:00:00Z"},
    {"coach_id": 1, "member_id": 1, "venue_id": 1,
     "starts_at": "2026-01-01T00:00:00Z", "ends_at": "2026-01-01T01:00:00Z",
     "is_backfill": True},
])
def test_create_rejects_non_object_naive_and_historical_extension_fields(payload) -> None:
    owner, _, _, _, _, _, _, _ = fixture()
    if payload is None:
        response = client_for(owner).post("/api/v1/courses", data="null", content_type="application/json")
    else:
        response = client_for(owner).post("/api/v1/courses", payload, format="json")
    assert response.status_code == 400


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("query", ["page_size=01", "page_size=+1", "page_size=%D9%A1", "cursor=x&cursor=y"])
def test_list_rejects_noncanonical_and_duplicate_pagination(query) -> None:
    owner = account("13800003440", "owner")
    assert client_for(owner).get(f"/api/v1/courses?{query}").status_code == 400


@pytest.mark.urls(__name__)
def test_owner_coach_can_manage_via_owner_union_while_pure_coach_cannot_write() -> None:
    owner_coach = account("13800003450", "owner", "coach")
    pure_coach = account("13800003451", "coach")
    other_coach_account = account("13800003452", "coach")
    owner_profile = Coach.objects.create(name="老板教练", account=owner_coach)
    pure_profile = Coach.objects.create(name="课程教练", account=pure_coach)
    other_profile = Coach.objects.create(name="其他教练", account=other_coach_account)
    owner_member = Member.objects.create(name="老板会员", current_coach=owner_profile)
    pure_member = Member.objects.create(name="课程会员", current_coach=pure_profile)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    now = timezone.now()
    starts = now + timedelta(hours=5)
    client = client_for(owner_coach)
    created = client.post("/api/v1/courses", {
        "coach_id": owner_profile.id, "member_id": owner_member.id, "venue_id": venue.id,
        "starts_at": starts.isoformat(), "ends_at": (starts + timedelta(hours=1)).isoformat(),
    }, format="json")
    course_id = created.json()["data"]["id"]
    patched = client.patch(f"/api/v1/courses/{course_id}", {
        "starts_at": (starts + timedelta(hours=1)).isoformat(),
        "ends_at": (starts + timedelta(hours=2)).isoformat(),
    }, format="json")
    cancelled = client.post(f"/api/v1/courses/{course_id}/cancellation", {}, format="json")
    assert (created.status_code, patched.status_code, cancelled.status_code) == (201, 200, 200)

    pure_course = Course.objects.create(coach=pure_profile, member=pure_member, venue=venue,
                                        starts_at=now + timedelta(hours=8), ends_at=now + timedelta(hours=9))
    valid_patch = {"starts_at": (now + timedelta(hours=9)).isoformat(),
                   "ends_at": (now + timedelta(hours=10)).isoformat()}
    assert client_for(pure_coach).patch(f"/api/v1/courses/{pure_course.id}", valid_patch, format="json").status_code == 403
    assert client_for(other_coach_account).patch(f"/api/v1/courses/{pure_course.id}", valid_patch, format="json").status_code == 404

    # Owner permission remains global even when the owner's coach profile is not the course coach.
    assert client.patch(f"/api/v1/courses/{pure_course.id}", valid_patch, format="json").status_code == 200


@pytest.mark.urls(__name__)
@pytest.mark.parametrize("disabled_role", ["coach", "member"])
def test_disabled_profile_course_scope_and_write_matrix(disabled_role) -> None:
    owner = account(f"1380000346{0 if disabled_role == 'coach' else 1}", "owner")
    coach_user = account(f"1380000346{2 if disabled_role == 'coach' else 3}", "coach")
    member_user = account(f"1380000346{4 if disabled_role == 'coach' else 5}", "member")
    coach = Coach.objects.create(name="教练", account=coach_user,
                                 status=Coach.Status.DISABLED if disabled_role == "coach" else Coach.Status.ACTIVE)
    member = Member.objects.create(name="会员", account=member_user, current_coach=coach,
                                   status=Member.Status.DISABLED if disabled_role == "member" else Member.Status.ACTIVE)
    venue = Venue.objects.create(name="场馆", address="地址", status=Venue.Status.ACTIVE)
    now = timezone.now()
    scheduled = Course.objects.create(coach=coach, member=member, venue=venue,
                                      starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=3))
    in_progress = Course.objects.create(coach=coach, member=member, venue=venue,
                                        starts_at=now - timedelta(minutes=30), ends_at=now + timedelta(minutes=30))
    finished = Course.objects.create(coach=coach, member=member, venue=venue,
                                     starts_at=now - timedelta(hours=3), ends_at=now - timedelta(hours=2))
    cancelled = Course.objects.create(coach=coach, member=member, venue=venue,
                                      starts_at=now + timedelta(hours=5), ends_at=now + timedelta(hours=6),
                                      schedule_status=Course.ScheduleStatus.CANCELLED,
                                      cancelled_at=now, cancelled_by=owner)
    disabled_actor = coach_user if disabled_role == "coach" else member_user
    active_related_actor = member_user if disabled_role == "coach" else coach_user
    disabled_ids = [x["id"] for x in client_for(disabled_actor).get("/api/v1/courses").json()["data"]]
    assert disabled_ids == [str(cancelled.id), str(finished.id)]
    for hidden in (scheduled, in_progress):
        assert client_for(disabled_actor).get(f"/api/v1/courses/{hidden.id}").status_code == 404
    for historical in (finished, cancelled):
        assert client_for(disabled_actor).get(f"/api/v1/courses/{historical.id}").status_code == 200
    assert {x["id"] for x in client_for(owner).get("/api/v1/courses").json()["data"]} == {
        str(scheduled.id), str(in_progress.id), str(finished.id), str(cancelled.id)}
    assert len(client_for(active_related_actor).get("/api/v1/courses").json()["data"]) == 4

    patch = {"starts_at": (now + timedelta(hours=7)).isoformat(),
             "ends_at": (now + timedelta(hours=8)).isoformat()}
    assert client_for(disabled_actor).patch(f"/api/v1/courses/{finished.id}", patch, format="json").status_code == 403
    assert client_for(active_related_actor).patch(f"/api/v1/courses/{scheduled.id}", patch, format="json").status_code == 403
    owner_update = client_for(owner).patch(f"/api/v1/courses/{scheduled.id}", patch, format="json")
    assert owner_update.status_code == 409
    assert owner_update.json()["error"]["code"] == "course_resource_inactive"
    assert client_for(owner).post(f"/api/v1/courses/{scheduled.id}/cancellation", {}, format="json").status_code == 200


@pytest.mark.urls(__name__)
def test_disabled_venue_does_not_hide_history_but_rejects_rescheduling() -> None:
    owner, coach_user, member_user, coach, member, _, _, now = fixture()
    venue = Venue.objects.create(name="停用馆", address="地址", status=Venue.Status.DISABLED)
    course = Course.objects.create(coach=coach, member=member, venue=venue,
                                   starts_at=now + timedelta(hours=4), ends_at=now + timedelta(hours=5))
    for actor in (owner, coach_user, member_user):
        assert client_for(actor).get(f"/api/v1/courses/{course.id}").status_code == 200
    patch = {"starts_at": (now + timedelta(hours=6)).isoformat(),
             "ends_at": (now + timedelta(hours=7)).isoformat()}
    assert client_for(coach_user).patch(f"/api/v1/courses/{course.id}", patch, format="json").status_code == 403
    assert client_for(member_user).patch(f"/api/v1/courses/{course.id}", patch, format="json").status_code == 403
    rejected = client_for(owner).patch(f"/api/v1/courses/{course.id}", patch, format="json")
    assert rejected.status_code == 409 and rejected.json()["error"]["code"] == "course_resource_inactive"
    assert client_for(owner).post(f"/api/v1/courses/{course.id}/cancellation", {}, format="json").status_code == 200


@pytest.mark.urls(__name__)
def test_availability_changes_from_occupied_to_available_after_real_cancellation() -> None:
    owner, _, _, _, _, venue, course, _ = fixture()
    client = client_for(owner)
    query = {"start_at": course.starts_at.isoformat(), "end_at": course.ends_at.isoformat()}
    occupied = client.get(f"/api/v1/venues/{venue.id}/availability", query)
    cancelled = client.post(f"/api/v1/courses/{course.id}/cancellation", {}, format="json")
    released = client.get(f"/api/v1/venues/{venue.id}/availability", query)
    assert occupied.status_code == cancelled.status_code == released.status_code == 200
    assert occupied.json()["data"]["is_available"] is False
    assert released.json()["data"]["is_available"] is True


@pytest.mark.urls(__name__)
def test_same_start_time_cursor_uses_descending_id_tie_break_without_gaps() -> None:
    owner, _, _, coach, member, venue, _, now = fixture()
    same_start = now + timedelta(hours=12)
    courses = [Course.objects.create(coach=coach, member=member, venue=venue,
                                     starts_at=same_start, ends_at=same_start + timedelta(hours=1)) for _ in range(5)]
    expected = [str(item.id) for item in reversed(courses)]
    for base_url in ("/api/v1/courses", f"/api/v1/venues/{venue.id}/courses"):
        seen = []
        url = f"{base_url}?page_size=2"
        while url:
            response = client_for(owner).get(url)
            assert response.status_code == 200
            seen.extend(item["id"] for item in response.json()["data"])
            url = response.json()["links"]["next"]
        # The fixture has one additional course with a different start; filter to the equal-start IDs.
        assert [item for item in seen if item in set(expected)] == expected
        assert len(set(seen) & set(expected)) == 5


@pytest.mark.urls(__name__)
def test_is_backfill_is_independently_rejected_as_unknown_without_write() -> None:
    owner, _, _, coach, member, venue, _, now = fixture()
    before = Course.objects.count()
    starts = now + timedelta(days=2)
    response = client_for(owner).post("/api/v1/courses", {
        "coach_id": coach.id, "member_id": member.id, "venue_id": venue.id,
        "starts_at": starts.isoformat(), "ends_at": (starts + timedelta(hours=1)).isoformat(),
        "is_backfill": True,
    }, format="json")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.json()["error"]["details"]["fields"]["is_backfill"][0]["code"] == "unknown_field"
    assert Course.objects.count() == before


@pytest.mark.urls(__name__)
def test_course_content_round_trips_and_finished_course_allows_content_only_edit() -> None:
    owner, _, _, coach, member, venue, _, now = fixture()
    starts = now + timedelta(hours=8)
    created = client_for(owner).post("/api/v1/courses", {
        "title": "肩颈舒缓私教",
        "description": "以呼吸和肩颈活动为主。",
        "practice_reminder": "请提前十分钟到场。",
        "coach_id": coach.id,
        "member_id": member.id,
        "venue_id": venue.id,
        "starts_at": starts.isoformat(),
        "ends_at": (starts + timedelta(hours=1)).isoformat(),
    }, format="json")
    assert created.status_code == 201
    assert {key: created.json()["data"][key] for key in (
        "title", "description", "practice_reminder",
    )} == {
        "title": "肩颈舒缓私教",
        "description": "以呼吸和肩颈活动为主。",
        "practice_reminder": "请提前十分钟到场。",
    }

    finished = Course.objects.create(
        coach=coach, member=member, venue=venue, title="旧课程名称",
        starts_at=now - timedelta(hours=2), ends_at=now - timedelta(hours=1),
    )
    patched = client_for(owner).patch(f"/api/v1/courses/{finished.id}", {
        "title": "已完成课程回顾",
        "description": "保留给移动端展示的课程内容。",
        "practice_reminder": "课后注意补水。",
    }, format="json")
    assert patched.status_code == 200
    assert patched.json()["data"]["title"] == "已完成课程回顾"
    finished.refresh_from_db()
    assert (finished.title, finished.description, finished.practice_reminder) == (
        "已完成课程回顾", "保留给移动端展示的课程内容。", "课后注意补水。",
    )

    rejected = client_for(owner).patch(f"/api/v1/courses/{finished.id}", {
        "title": "不应连同排课变更保存",
        "starts_at": (now + timedelta(days=1)).isoformat(),
    }, format="json")
    assert rejected.status_code == 409
    finished.refresh_from_db()
    assert finished.title == "已完成课程回顾"


@pytest.mark.urls(__name__)
def test_course_members_are_a_real_multi_member_scope_and_conflict_resource() -> None:
    owner, _, _, coach, member, venue, _, now = fixture()
    second_account = account("13800003409", "member")
    second = Member.objects.create(name="第二会员", account=second_account, current_coach=coach)
    starts = now + timedelta(hours=10)
    created = client_for(owner).post("/api/v1/courses", {
        "title": "双人私教课程",
        "coach_id": coach.id,
        "member_id": member.id,
        "member_ids": [member.id, second.id],
        "venue_id": venue.id,
        "starts_at": starts.isoformat(),
        "ends_at": (starts + timedelta(hours=1)).isoformat(),
    }, format="json")
    assert created.status_code == 201
    data = created.json()["data"]
    assert data["member_ids"] == [str(member.id), str(second.id)]
    assert data["member_names"] == [member.name, second.name]
    assert client_for(second_account).get(f"/api/v1/courses/{data['id']}").status_code == 200

    overlapping = client_for(owner).post("/api/v1/courses", {
        "coach_id": coach.id,
        "member_id": second.id,
        "member_ids": [second.id],
        "venue_id": Venue.objects.create(name="另一个场馆", address="地址", status=Venue.Status.ACTIVE).id,
        "starts_at": starts.isoformat(),
        "ends_at": (starts + timedelta(hours=1)).isoformat(),
    }, format="json")
    assert overlapping.status_code == 409
    assert overlapping.json()["error"]["code"] == "course_time_conflict"
