from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import UserAccount
from apps.people.models import BodyAssessment, MembershipEntitlement, StudentProfile
from apps.training.models import MediaReference
from apps.venues.models import Company, Store


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _client(account: UserAccount) -> APIClient:
    client = APIClient()
    access = client.post("/api/token/", {"mobile": account.mobile, "password": PASSWORD}, format="json").json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    return client


def _scope():
    today = timezone.localdate()
    company = Company.objects.create(
        name="评估接口公司", contact_name="联系人", contact_mobile="13800000000",
        contract_starts_on=today, contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    store = Store.objects.create(company=company, name="评估店", address="地址")
    trainer = UserAccount.objects.create_user(
        mobile="13835000001", password=PASSWORD, name="负责训练师",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    outsider = UserAccount.objects.create_user(
        mobile="13835000002", password=PASSWORD, name="其他训练师",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    account = UserAccount.objects.create_user(
        mobile="13835000003", password=PASSWORD, name="评估学员",
        platform_role=UserAccount.PlatformRole.STUDENT, company=company, primary_store=store,
    )
    student = StudentProfile.objects.create(
        company=company, account=account, home_store=store, primary_trainer=trainer,
    )
    MembershipEntitlement.objects.create(
        company=company, student=student, kind="month", starts_on=today,
        expires_on=today + timedelta(days=30), balance=0,
    )
    return trainer, outsider, account, student


def _assessment_photo(trainer: UserAccount) -> str:
    item = MediaReference.objects.create(
        company=trainer.company,
        uploaded_by=trainer,
        purpose=MediaReference.Purpose.BODY_ASSESSMENT,
        storage_key=f"media-references/{trainer.id:032x}",
        thumbnail_storage_key=f"media-thumbnails/{trainer.id:032x}",
        original_filename="assessment.png",
        content_type="image/png",
        file_size=100,
        thumbnail_file_size=80,
        state=MediaReference.State.AVAILABLE,
    )
    return item.reference


def test_assigned_trainer_creates_updates_and_lists_immutable_body_assessment_history():
    trainer, _, _, student = _scope()
    client = _client(trainer)
    today = timezone.localdate()
    photo = _assessment_photo(trainer)
    created = client.post(
        f"/api/students/{student.id}/assessments/",
        {
            "assess_date": str(today), "height": 168.5, "weight": 56.2,
            "posture_spine": "轻度侧弯", "posture_pelvis": "正常", "posture_shoulder": "右高",
            "flexibility_score": 7, "core_strength_score": 6,
            "photos": [photo], "notes": "首次评估",
        }, format="json",
    )
    changed = client.patch(
        f"/api/students/{student.id}/assessments/{created.json().get('id')}/",
        {"flexibility_score": 8, "notes": "复核后修正"}, format="json",
    )
    listed = client.get(f"/api/students/{student.id}/assessments/")
    delete_not_supported = client.delete(f"/api/students/{student.id}/assessments/{created.json().get('id')}/")

    assert created.status_code == 201
    assert created.json()["photos"] == [photo]
    assert created.json()["company_id"] == str(student.company_id)
    assert created.json()["recorder"]["id"] == str(trainer.id)
    assert changed.status_code == 200
    assert changed.json()["flexibility_score"] == 8
    assert listed.json()["results"] == [changed.json()]
    assert delete_not_supported.status_code == 405
    assert BodyAssessment.objects.filter(id=created.json()["id"]).exists()


def test_non_assigned_trainer_cannot_see_assessment_and_student_is_read_only():
    trainer, outsider, student_account, student = _scope()
    created = _client(trainer).post(
        f"/api/students/{student.id}/assessments/",
        {"assess_date": str(timezone.localdate()), "photos": []}, format="json",
    )

    hidden = _client(outsider).get(f"/api/students/{student.id}/assessments/{created.json().get('id')}/")
    own_list = _client(student_account).get(f"/api/students/{student.id}/assessments/")
    forbidden_write = _client(student_account).post(
        f"/api/students/{student.id}/assessments/",
        {"assess_date": str(timezone.localdate()), "photos": []}, format="json",
    )

    assert hidden.status_code == 404
    assert own_list.status_code == 200
    assert own_list.json()["results"] == [created.json()]
    assert forbidden_write.status_code == 403
