import pytest
import json
from django.core.management import call_command
from io import StringIO
from pathlib import Path
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_v2_api_root_is_public_and_reports_the_literal_base_path():
    response = APIClient().get("/api/")

    assert response.status_code == 200
    assert response.json() == {
        "name": "NewYoga V2 API",
        "status": "ok",
        "base_path": "/api/",
    }


def test_v2_auth_and_account_openapi_publishes_the_strict_http_surface():
    artifact = Path(__file__).resolve().parents[2] / "openapi" / "backend-v2.json"
    schema = json.loads(artifact.read_text(encoding="utf-8"))

    assert {
        path: {method for method in operation if method != "parameters"}
        for path, operation in schema["paths"].items()
    } == {
        "/api/": {"get"},
        "/api/token/": {"post"},
        "/api/token/refresh/": {"post"},
        "/api/auth/login/": {"post"},
        "/api/auth/profile/": {"get", "patch"},
        "/api/auth/password/": {"patch"},
        "/api/registration-entries/{registration_slug}/": {"get"},
        "/api/registration-applications/": {"get", "post"},
        "/api/registration-applications/{application_id}/": {"get"},
        "/api/registration-applications/{application_id}/result/": {"get"},
        "/api/registration-applications/{application_id}/approve/": {"post"},
        "/api/registration-applications/{application_id}/reject/": {"post"},
        "/api/media/images/": {"post", "delete"},
        "/api/media/access/": {"get"},
        "/api/media/content/": {"get"},
        "/api/users/": {"get", "post"},
        "/api/companies/": {"get", "post"},
        "/api/companies/{company_id}/": {"get", "patch", "delete"},
        "/api/stores/": {"get", "post"},
        "/api/stores/{store_id}/": {"get", "patch", "delete"},
        "/api/rooms/": {"get", "post"},
        "/api/rooms/{room_id}/": {"get", "patch", "delete"},
        "/api/course-templates/": {"get", "post"},
        "/api/course-templates/{template_id}/": {"get", "patch", "delete"},
        "/api/students/": {"get", "post"},
        "/api/students/{student_id}/": {"get", "patch"},
        "/api/students/{student_id}/membership-changes/": {"get"},
        "/api/students/{student_id}/assessments/": {"get", "post"},
        "/api/students/{student_id}/assessments/{assessment_id}/": {"get", "patch"},
        "/api/schedules/": {"get", "post"},
        "/api/schedules/{schedule_id}/": {"get", "patch"},
        "/api/schedules/{schedule_id}/publish/": {"post"},
        "/api/schedules/{schedule_id}/cancel/": {"post"},
        "/api/schedules/{schedule_id}/complete/": {"post"},
        "/api/schedules/{schedule_id}/attendance/batch/": {"post"},
        "/api/bookings/": {"get", "post"},
        "/api/bookings/{booking_id}/cancel/": {"post"},
        "/api/bookings/{booking_id}/check-in/": {"post"},
        "/api/attendance/": {"get", "post"},
        "/api/attendance/stats/": {"get"},
        "/api/attendance/{attendance_id}/correct/": {"post"},
        "/api/class-records/": {"get", "post"},
        "/api/class-records/batch/": {"post"},
        "/api/class-records/{record_id}/": {"get", "patch"},
        "/api/class-records/{record_id}/unlink-plan/": {"post"},
        "/api/class-records/{record_id}/media/": {"get", "post"},
        "/api/class-records/{record_id}/media/{media_id}/": {"patch", "delete"},
        "/api/class-templates/": {"get", "post"},
        "/api/class-templates/{template_id}/": {"get", "patch", "delete"},
        "/api/training-plans/": {"get", "post"},
        "/api/training-plans/{plan_id}/": {"get", "patch", "delete"},
        "/api/training-plans/{plan_id}/pause/": {"post"},
        "/api/training-plans/{plan_id}/resume/": {"post"},
        "/api/training-plans/{plan_id}/complete/": {"post"},
        "/api/student-feedbacks/": {"get", "post"},
        "/api/student-feedbacks/{feedback_id}/": {"get", "patch"},
        "/api/stage-reports/": {"get", "post"},
        "/api/stage-reports/preview/": {"get"},
        "/api/stage-reports/{report_id}/": {"get", "patch"},
        "/api/stage-reports/{report_id}/refresh/": {"post"},
        "/api/stage-reports/{report_id}/publish/": {"post"},
        "/api/dashboard/": {"get"},
        "/api/alerts/": {"get"},
        "/api/alerts/read-all/": {"post"},
        "/api/alerts/{alert_key}/read/": {"post"},
        "/api/alerts/{alert_key}/ignore/": {"post"},
    }
    assert schema["components"]["securitySchemes"]["jwtAuth"] == {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
    assert schema["paths"]["/api/registration-applications/"]["get"]["security"] == [
        {"jwtAuth": []}
    ]
    assert "security" not in schema["paths"]["/api/registration-applications/"]["post"]
    assert schema["servers"] == [{"url": "/", "description": "Same-origin API root"}]
    login_responses = schema["paths"]["/api/auth/login/"]["post"]["responses"]
    assert set(login_responses) == {"200", "401"}
    assert login_responses["401"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/V2LoginErrorEnvelope"
    }
    assert schema["components"]["schemas"]["V2LoginErrorBody"]["properties"]["code"] == {
        "$ref": "#/components/schemas/LoginErrorCodeEnum"
    }
    assert schema["components"]["schemas"]["LoginErrorCodeEnum"]["enum"] == [
        "invalid_credentials",
        "account_disabled",
    ]


def test_v2_openapi_artifact_exactly_matches_the_v2_generator():
    artifact = Path(__file__).resolve().parents[2] / "openapi" / "backend-v2.json"
    output = StringIO()
    call_command(
        "spectacular",
        urlconf="config.v2_urls",
        custom_settings="config.v2_schema.SPECTACULAR_SETTINGS",
        format="openapi-json",
        stdout=output,
    )
    generated = output.getvalue().encode()

    assert artifact.read_bytes() == generated
