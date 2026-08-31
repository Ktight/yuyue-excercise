from datetime import timedelta
import json
from pathlib import Path
from urllib.parse import quote

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.accounts.models import UserAccount
from apps.analytics.models import AlertReceipt
from apps.people.models import MembershipEntitlement, StudentProfile
from apps.scheduling.models import CourseSchedule
from apps.training.models import ClassRecord, TrainingPlan
from apps.venues.models import Company, Store
from application.queries.v2_analytics import derive_alerts, get_dashboard
from tests.test_v2_feedback_report_api import _client, _result_fixture


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _other_company_student():
    today = timezone.localdate()
    company = Company.objects.create(
        name="其他公司", contact_name="联系人", contact_mobile="13800000000",
        contract_starts_on=today, contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    store = Store.objects.create(company=company, name="其他门店", address="地址")
    account = UserAccount.objects.create_user(
        mobile="13853000001", password=PASSWORD, name="其他学员",
        platform_role=UserAccount.PlatformRole.STUDENT,
        company=company, primary_store=store,
    )
    return StudentProfile.objects.create(company=company, account=account, home_store=store)


def _phase11_fixture():
    company, store, admin, trainer, student_account, student, record, _, _ = _result_fixture()
    manager = UserAccount.objects.create_user(
        mobile="13853000002", password=PASSWORD, name="门店经理",
        platform_role=UserAccount.PlatformRole.STORE_MANAGER,
        company=company, primary_store=store,
    )
    super_admin = UserAccount.objects.create_user(
        mobile="13853000003", password=PASSWORD, name="平台管理员",
        platform_role=UserAccount.PlatformRole.SUPER_ADMIN,
    )
    return company, store, admin, manager, trainer, student_account, student, record, super_admin


def test_dashboard_returns_role_specific_scoped_metrics_and_strict_periods():
    company, store, admin, manager, trainer, student_account, student, _, super_admin = _phase11_fixture()
    _other_company_student()
    today = timezone.localdate()

    management = _client(admin).get("/api/dashboard/")
    assert management.status_code == 200
    assert management.json()["kind"] == "management"
    assert management.json()["scope"] == {
        "type": "company", "company_id": str(company.id), "store_id": None,
    }
    assert management.json()["summary"]["student_total"] == 1
    assert management.json()["summary"]["active_student_count"] == 1
    assert management.json()["summary"]["course_count"] == 1
    assert management.json()["summary"]["attendance"] == {
        "present": 1, "late": 0, "absent": 0, "leave": 0,
        "total": 1, "attendance_rate": 100.0,
    }
    assert management.json()["membership_consumption"] == {
        "count_units": 1, "stored_value_cents": 0,
    }
    assert management.json()["stores"][0]["store_id"] == str(store.id)
    assert management.json()["stores"][0]["occupied_minutes"] == 60
    assert management.json()["stores"][0]["utilization_rate"] is not None
    assert management.json()["trainer_ranking"][0]["trainer_id"] == str(trainer.id)
    assert management.json()["trainer_ranking"][0]["average_rating"] == 4.0

    store_payload = _client(manager).get("/api/dashboard/").json()
    assert store_payload["scope"]["type"] == "store"
    assert [item["store_id"] for item in store_payload["stores"]] == [str(store.id)]
    platform_payload = _client(super_admin).get("/api/dashboard/").json()
    assert platform_payload["scope"]["type"] == "platform"
    assert platform_payload["summary"]["student_total"] == 2

    trainer_payload = _client(trainer).get("/api/dashboard/").json()
    assert trainer_payload["kind"] == "trainer"
    assert trainer_payload["summary"] == {
        "course_count": 1, "service_student_count": 1,
        "average_rating": 4.0, "responsible_student_count": 1,
    }
    assert trainer_payload["student_attendance"][0]["student_id"] == str(student.id)
    assert trainer_payload["recent_records"][0]["completion_rating"] == 4

    student_payload = _client(student_account).get("/api/dashboard/").json()
    assert student_payload["kind"] == "student"
    assert student_payload["scope"]["student_id"] == str(student.id)
    assert student_payload["summary"]["attendance"]["attendance_rate"] == 100.0

    future = _client(admin).get("/api/dashboard/", {"end_date": str(today + timedelta(days=1))})
    duplicate = _client(admin).get(
        f"/api/dashboard/?start_date={today}&start_date={today}&end_date={today}",
    )
    unknown = _client(admin).get("/api/dashboard/", {"page": 1})
    assert future.status_code == 400 and future.json()["error"]["code"] == "future_end_date"
    assert duplicate.status_code == 400
    assert unknown.status_code == 400


def test_management_dashboard_query_count_does_not_grow_with_store_count():
    company, _, admin, _, _, _, _, _, _ = _phase11_fixture()
    with CaptureQueriesContext(connection) as baseline:
        get_dashboard(admin)
    for index in range(5):
        Store.objects.create(company=company, name=f"扩展门店{index}", address="地址")
    with CaptureQueriesContext(connection) as expanded:
        get_dashboard(admin)
    assert len(expanded) <= len(baseline) + 1, (len(baseline), len(expanded))


def _configure_all_alerts():
    company, store, admin, manager, trainer, student_account, student, record, super_admin = _phase11_fixture()
    today = timezone.localdate()
    entitlement = MembershipEntitlement.objects.get(student=student)
    entitlement.expires_on = today + timedelta(days=7)
    entitlement.save(update_fields=["expires_on", "updated_at"])
    inactive_account = UserAccount.objects.create_user(
        mobile="13853000004", password=PASSWORD, name="久未训练学员",
        platform_role=UserAccount.PlatformRole.STUDENT,
        company=company, primary_store=store,
    )
    inactive = StudentProfile.objects.create(
        company=company, account=inactive_account, home_store=store,
        primary_trainer=trainer,
    )
    StudentProfile.objects.filter(id=inactive.id).update(
        created_at=timezone.now() - timedelta(days=20),
    )
    MembershipEntitlement.objects.create(
        company=company, student=inactive, kind=MembershipEntitlement.Kind.COUNT,
        starts_on=today, expires_on=today + timedelta(days=90), balance=5,
    )
    TrainingPlan.objects.create(
        model_version=TrainingPlan.ModelVersion.V2,
        company=company, student=student, trainer=trainer,
        title="到期规划", start_date=today - timedelta(days=21),
        end_date=today + timedelta(days=7), target_frequency_per_week=2,
        goal_description="保持练习", status=TrainingPlan.Status.ACTIVE,
    )
    ClassRecord.objects.filter(id=record.id).update(status=ClassRecord.Status.DRAFT)
    CourseSchedule.objects.filter(id=record.schedule_id).update(
        starts_at=timezone.now() - timedelta(hours=27),
        ends_at=timezone.now() - timedelta(hours=26),
    )
    return admin, manager, trainer, student_account, super_admin, entitlement


def test_alerts_are_derived_per_recipient_and_receipts_are_user_scoped_and_irreversible():
    admin, manager, trainer, student_account, super_admin, entitlement = _configure_all_alerts()
    trainer_client = _client(trainer)
    response = trainer_client.get("/api/alerts/")
    assert response.status_code == 200
    assert {item["type"] for item in response.json()["results"]} == {
        "membership_expiring", "student_inactive", "plan_expiring", "class_record_draft",
    }
    assert response.json()["unread_count"] == 4
    assert {item["severity"] for item in response.json()["results"]} == {
        "warning", "danger", "info",
    }
    assert {item["type"] for item in _client(admin).get("/api/alerts/").json()["results"]} == {
        "membership_expiring",
    }
    assert {item["type"] for item in _client(manager).get("/api/alerts/").json()["results"]} == {
        "membership_expiring",
    }
    assert {item["type"] for item in _client(student_account).get("/api/alerts/").json()["results"]} == {
        "membership_expiring",
    }
    assert _client(super_admin).get("/api/alerts/").json()["results"] == []

    membership = next(
        item for item in response.json()["results"] if item["type"] == "membership_expiring"
    )
    encoded = quote(membership["key"], safe="")
    read = trainer_client.post(f"/api/alerts/{encoded}/read/", {}, format="json")
    assert read.status_code == 200 and read.json()["status"] == "read"
    assert trainer_client.post(f"/api/alerts/{encoded}/read/", {}, format="json").status_code == 200
    assert next(
        item for item in trainer_client.get("/api/alerts/").json()["results"]
        if item["key"] == membership["key"]
    )["disposition"] == "read"
    assert next(
        item for item in _client(admin).get("/api/alerts/").json()["results"]
        if item["type"] == "membership_expiring"
    )["disposition"] == "unread"

    ignored = trainer_client.post(f"/api/alerts/{encoded}/ignore/", {}, format="json")
    assert ignored.status_code == 200 and ignored.json()["status"] == "ignored"
    assert trainer_client.post(f"/api/alerts/{encoded}/ignore/", {}, format="json").status_code == 200
    assert membership["key"] not in {
        item["key"] for item in trainer_client.get("/api/alerts/").json()["results"]
    }
    cannot_restore = trainer_client.post(f"/api/alerts/{encoded}/read/", {}, format="json")
    assert cannot_restore.status_code == 409
    assert cannot_restore.json()["error"]["code"] == "alert_ignored"

    read_all = trainer_client.post("/api/alerts/read-all/", {}, format="json")
    assert read_all.status_code == 200
    assert read_all.json()["unread_count"] == 0
    assert read_all.json()["updated_count"] == 3
    assert AlertReceipt.objects.filter(account=trainer).count() == 4

    entitlement.expires_on = timezone.localdate() + timedelta(days=30)
    entitlement.save(update_fields=["expires_on", "updated_at"])
    disappeared = _client(admin).post(f"/api/alerts/{encoded}/read/", {}, format="json")
    assert disappeared.status_code == 404
    assert disappeared.json()["error"]["code"] == "alert_not_active"

    entitlement.expires_on = timezone.localdate() + timedelta(days=6)
    entitlement.save(update_fields=["expires_on", "updated_at"])
    retriggered = next(
        item for item in trainer_client.get("/api/alerts/").json()["results"]
        if item["type"] == "membership_expiring"
    )
    assert retriggered["key"] != membership["key"]
    assert retriggered["disposition"] == "unread"


def test_alert_trigger_boundaries_follow_complete_natural_days_and_inclusive_windows():
    _, _, trainer, _, _, entitlement = _configure_all_alerts()
    today = timezone.localdate()
    now = timezone.now()
    entitlement.expires_on = today + timedelta(days=8)
    entitlement.save(update_fields=["expires_on", "updated_at"])
    assert "membership_expiring" not in {item["type"] for item in derive_alerts(trainer, now=now)}
    entitlement.expires_on = today
    entitlement.save(update_fields=["expires_on", "updated_at"])
    assert "membership_expiring" in {item["type"] for item in derive_alerts(trainer, now=now)}

    inactive = StudentProfile.objects.get(account__name="久未训练学员")
    StudentProfile.objects.filter(id=inactive.id).update(created_at=now - timedelta(days=14))
    assert "student_inactive" not in {item["type"] for item in derive_alerts(trainer, now=now)}
    StudentProfile.objects.filter(id=inactive.id).update(created_at=now - timedelta(days=15))
    assert "student_inactive" in {item["type"] for item in derive_alerts(trainer, now=now)}

    plan = TrainingPlan.objects.get(title="到期规划")
    plan.status = TrainingPlan.Status.PAUSED
    plan.save(update_fields=["status", "updated_at"])
    assert "plan_expiring" not in {item["type"] for item in derive_alerts(trainer, now=now)}

    record = ClassRecord.objects.get(status=ClassRecord.Status.DRAFT)
    CourseSchedule.objects.filter(id=record.schedule_id).update(
        ends_at=now - timedelta(hours=23, minutes=59),
    )
    assert "class_record_draft" not in {item["type"] for item in derive_alerts(trainer, now=now)}
    CourseSchedule.objects.filter(id=record.schedule_id).update(ends_at=now - timedelta(hours=24))
    assert "class_record_draft" in {item["type"] for item in derive_alerts(trainer, now=now)}


def test_alert_query_and_action_contracts_reject_unknown_input():
    _, _, trainer, _, _, _ = _configure_all_alerts()
    client = _client(trainer)
    key = client.get("/api/alerts/").json()["results"][0]["key"]
    encoded = quote(key, safe="")
    assert client.get("/api/alerts/", {"disposition": "ignored"}).status_code == 400
    page = client.get("/api/alerts/", {"page": 1})
    assert page.status_code == 200
    assert {"count", "next", "previous", "results"} <= set(page.json())
    assert client.get("/api/alerts/", {"unknown": 1}).status_code == 400
    assert client.post(f"/api/alerts/{encoded}/read/", {"unexpected": True}, format="json").status_code == 400
    assert client.post("/api/alerts/not:a:valid/read/", {}, format="json").status_code == 404


def test_dashboard_and_alert_openapi_contract_is_typed_and_has_no_fake_write_surface():
    schema = json.loads(
        (Path(__file__).resolve().parents[2] / "openapi" / "backend-v2.json").read_text(
            encoding="utf-8",
        ),
    )
    dashboard = schema["components"]["schemas"]["V2Dashboard"]
    assert {item["$ref"].rsplit("/", 1)[-1] for item in dashboard["oneOf"]} == {
        "ManagementDashboard", "TrainerDashboard", "StudentDashboard",
    }
    assert "discriminator" not in dashboard
    disposition = next(
        item for item in schema["paths"]["/api/alerts/"]["get"]["parameters"]
        if item["name"] == "disposition"
    )
    assert set(disposition["schema"]["enum"]) == {"all", "unread", "read"}
    for path in (
        "/api/alerts/read-all/",
        "/api/alerts/{alert_key}/read/",
        "/api/alerts/{alert_key}/ignore/",
    ):
        assert "requestBody" not in schema["paths"][path]["post"]
    assert set(schema["paths"]["/api/alerts/"]) == {"get"}
