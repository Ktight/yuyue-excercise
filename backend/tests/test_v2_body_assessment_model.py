from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import UserAccount
from apps.people.models import BodyAssessment, StudentProfile
from apps.venues.models import Company, Store


pytestmark = pytest.mark.django_db


def _student() -> tuple[StudentProfile, UserAccount]:
    today = timezone.localdate()
    company = Company.objects.create(
        name="评估公司", contact_name="联系人", contact_mobile="13800000000",
        contract_starts_on=today, contract_ends_on=today + timedelta(days=365),
    )
    store = Store.objects.create(company=company, name="评估门店", address="地址")
    account = UserAccount.objects.create_user(
        mobile="13833000001", password="Strong-test-password-42", name="学员",
        platform_role=UserAccount.PlatformRole.STUDENT, company=company, primary_store=store,
    )
    recorder = UserAccount.objects.create_user(
        mobile="13833000002", password="Strong-test-password-42", name="训练师",
        platform_role=UserAccount.PlatformRole.TRAINER, company=company, primary_store=store,
    )
    return StudentProfile.objects.create(
        company=company, account=account, home_store=store, primary_trainer=recorder,
    ), recorder


def test_body_assessment_preserves_metrics_scores_and_private_media_refs():
    student, recorder = _student()
    assessment = BodyAssessment.objects.create(
        company=student.company, student=student, recorder=recorder,
        assess_date=timezone.localdate(), height=168.5, weight=56.2,
        posture_spine="轻度侧弯", posture_pelvis="正常", posture_shoulder="右高",
        flexibility_score=7, core_strength_score=6,
        photos=["media-assessment-front", "media-assessment-side"],
        notes="首次评估",
    )

    assessment.refresh_from_db()
    assert assessment.photos == ["media-assessment-front", "media-assessment-side"]
    assert assessment.flexibility_score == 7


@pytest.mark.parametrize("field,value", [("flexibility_score", 0), ("core_strength_score", 11), ("height", -1), ("weight", 0)])
def test_body_assessment_database_rejects_impossible_metrics(field, value):
    student, recorder = _student()
    values = {
        "company": student.company, "student": student, "recorder": recorder,
        "assess_date": timezone.localdate(), field: value,
    }

    with pytest.raises(IntegrityError), transaction.atomic():
        BodyAssessment.objects.create(**values)
