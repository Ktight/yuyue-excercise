from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import UserAccount
from apps.people.models import BodyAssessment, MembershipEntitlement, MembershipEntitlementChange, StudentProfile
from apps.scheduling.models import Attendance, Booking, CourseSchedule, CourseTemplate
from apps.training.models import ClassRecord
from apps.venues.models import Company, Room, Store


pytestmark = pytest.mark.django_db
PASSWORD = "Strong-test-password-42"


def _company_store(name: str) -> tuple[Company, Store]:
    today = timezone.localdate()
    company = Company.objects.create(
        name=name, contact_name="联系人", contact_mobile="13800000000",
        contract_starts_on=today, contract_ends_on=today + timedelta(days=365),
        status=Company.Status.ACTIVE,
    )
    return company, Store.objects.create(company=company, name=f"{name}门店", address="地址")


def _trainer(mobile: str, company: Company, store: Store) -> UserAccount:
    return UserAccount.objects.create_user(
        mobile=mobile, password=PASSWORD, name="训练师",
        platform_role=UserAccount.PlatformRole.TRAINER,
        company=company, primary_store=store,
    )


def _client(account: UserAccount) -> APIClient:
    client = APIClient()
    token = client.post("/api/token/", {"mobile": account.mobile, "password": PASSWORD}, format="json").json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def test_trainer_atomically_creates_an_assigned_student_profile_and_membership():
    company, store = _company_store("学员公司")
    trainer = _trainer("13834000001", company, store)
    today = timezone.localdate()
    payload = {
        "mobile": "13834000002", "password": PASSWORD, "name": "新学员",
        "home_store_id": store.id, "gender": "female", "birth_date": "1995-03-08",
        "emergency_contact": "家属 13900000000", "health_notes": "肩颈紧张",
        "injury_history": "无", "contraindications": "避免过伸",
        "training_goal": "改善体态", "preferred_style": "理疗",
        "membership_kind": "count", "membership_starts_on": str(today),
        "membership_expires_on": str(today + timedelta(days=6)), "membership_balance": 12,
    }

    response = _client(trainer).post("/api/students/", payload, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["account"]["mobile"] == "13834000002"
    assert body["company_id"] == str(company.id)
    assert body["home_store"]["id"] == str(store.id)
    assert body["primary_trainer"]["id"] == str(trainer.id)
    assert body["membership"]["kind"] == "count"
    assert body["membership"]["balance"] == 12
    assert body["membership"]["validity_status"] == "expiring"
    profile = StudentProfile.objects.get(id=body["id"])
    assert profile.account.platform_role == UserAccount.PlatformRole.STUDENT
    assert MembershipEntitlement.objects.get(student=profile).balance == 12
    change = MembershipEntitlementChange.objects.get(entitlement__student=profile)
    assert change.kind == MembershipEntitlementChange.Kind.CREATE
    assert change.before_snapshot is None


def test_trainer_search_and_expiry_filters_only_return_currently_assigned_students():
    company, store = _company_store("筛选公司")
    trainer = _trainer("13834000003", company, store)
    other_trainer = _trainer("13834000004", company, store)
    today = timezone.localdate()
    client = _client(trainer)
    created = client.post(
        "/api/students/",
        {
            "mobile": "13834000005", "password": PASSWORD, "name": "临期学员",
            "home_store_id": store.id, "membership_kind": "month",
            "membership_starts_on": str(today), "membership_expires_on": str(today + timedelta(days=5)),
        }, format="json",
    )

    filtered = client.get("/api/students/", {"q": "临期", "membership_status": "expiring"})
    hidden = _client(other_trainer).get(f"/api/students/{created.json().get('id')}/")

    assert created.status_code == 201
    assert filtered.status_code == 200
    assert filtered.json()["results"] == [created.json()]
    assert hidden.status_code == 404


def test_trainer_can_read_but_not_edit_a_student_from_their_teaching_history():
    company, store = _company_store("历史授课公司")
    trainer = _trainer("13834000006", company, store)
    current_trainer = _trainer("13834000007", company, store)
    today = timezone.localdate()
    created = _client(trainer).post(
        "/api/students/",
        {
            "mobile": "13834000008", "password": PASSWORD, "name": "历史学员",
            "home_store_id": store.id, "membership_kind": "month",
            "membership_starts_on": str(today - timedelta(days=30)),
            "membership_expires_on": str(today + timedelta(days=30)),
        },
        format="json",
    )
    student = StudentProfile.objects.get(id=created.json()["id"])
    room = Room.objects.create(store=store, name="历史教室", capacity=1)
    template = CourseTemplate.objects.create(
        company=company, name="历史私教课", category=CourseTemplate.Category.PRIVATE,
        default_duration_minutes=60, default_capacity=1,
        difficulty=CourseTemplate.Difficulty.BEGINNER, count_cost=1,
    )
    now = timezone.now()
    schedule = CourseSchedule.objects.create(
        company=company, store=store, room=room, course_template=template,
        course_name_snapshot=template.name, category_snapshot=template.category,
        trainer=trainer, starts_at=now - timedelta(hours=2),
        ends_at=now - timedelta(hours=1), capacity=1,
        status=CourseSchedule.Status.COMPLETED, completed_at=now - timedelta(hours=1),
    )
    booking = Booking.objects.create(
        company=company, schedule=schedule, student=student,
        booked_by=student.account,
    )
    attendance = Attendance.objects.create(
        booking=booking, company=company, schedule=schedule, student=student,
        status=Attendance.Status.PRESENT, checked_in_at=schedule.starts_at,
        operated_by=trainer,
    )
    ClassRecord.objects.create(
        company=company, attendance=attendance, schedule=schedule, student=student,
        trainer=trainer, store=store, class_date=today, theme="历史课时",
        status=ClassRecord.Status.COMPLETED,
    )
    student.primary_trainer = current_trainer
    student.save(update_fields=["primary_trainer", "updated_at"])
    client = _client(trainer)

    listed = client.get("/api/students/")
    detail = client.get(f"/api/students/{student.id}/")
    edited = client.patch(
        f"/api/students/{student.id}/",
        {"health_notes": "历史训练师不得修改"},
        format="json",
    )

    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["results"]] == [str(student.id)]
    assert detail.status_code == 200
    assert edited.status_code == 403


def test_student_list_reads_only_the_latest_assessment_without_an_extra_prefetch_query():
    company, store = _company_store("最新评估公司")
    trainer = _trainer("13834000013", company, store)
    today = timezone.localdate()
    client = _client(trainer)
    created = client.post("/api/students/", {
        "mobile": "13834000014",
        "password": PASSWORD,
        "name": "评估查询学员",
        "home_store_id": store.id,
        "membership_kind": "count",
        "membership_starts_on": str(today),
        "membership_expires_on": str(today + timedelta(days=30)),
        "membership_balance": 10,
    }, format="json")
    student = StudentProfile.objects.get(id=created.json()["id"])
    BodyAssessment.objects.create(
        company=company,
        student=student,
        recorder=trainer,
        assess_date=today - timedelta(days=7),
        flexibility_score=3,
    )
    latest = BodyAssessment.objects.create(
        company=company,
        student=student,
        recorder=trainer,
        assess_date=today,
        flexibility_score=8,
        photos=["media:latest-assessment"],
    )

    with CaptureQueriesContext(connection) as queries:
        response = client.get("/api/students/")

    assert response.status_code == 200
    assert response.json()["results"][0]["latest_assessment"] == {
        "id": str(latest.id),
        "assess_date": today.isoformat(),
        "height": None,
        "weight": None,
        "flexibility_score": 8,
        "core_strength_score": None,
        "photos": ["media:latest-assessment"],
    }
    # Authentication, pagination count and the annotated page query stay bounded.
    assert len(queries) <= 3, len(queries)


def test_company_a_trainer_cannot_see_company_b_students_or_courses():
    company_a, store_a = _company_store("甲公司")
    trainer_a = _trainer("13834000020", company_a, store_a)
    company_b, store_b = _company_store("乙公司")
    account_b = UserAccount.objects.create_user(
        mobile="13834000021",
        password=PASSWORD,
        name="乙公司学员",
        platform_role=UserAccount.PlatformRole.STUDENT,
        company=company_b,
        primary_store=store_b,
    )
    student_b = StudentProfile.objects.create(
        company=company_b, account=account_b, home_store=store_b
    )
    MembershipEntitlement.objects.create(
        company=company_b,
        student=student_b,
        kind=MembershipEntitlement.Kind.COUNT,
        starts_on=timezone.localdate(),
        expires_on=timezone.localdate() + timedelta(days=30),
        balance=5,
    )
    course_b = CourseTemplate.objects.create(
        company=company_b,
        name="乙公司私教课",
        category=CourseTemplate.Category.PRIVATE,
        default_duration_minutes=60,
        default_capacity=1,
        difficulty=CourseTemplate.Difficulty.BEGINNER,
        count_cost=1,
    )
    client = _client(trainer_a)

    students = client.get("/api/students/")
    student_detail = client.get(f"/api/students/{student_b.id}/")
    courses = client.get("/api/course-templates/")
    course_detail = client.get(f"/api/course-templates/{course_b.id}/")

    assert students.status_code == 200
    assert students.json()["results"] == []
    assert student_detail.status_code == 404
    assert courses.status_code == 200
    assert courses.json()["results"] == []
    assert course_detail.status_code == 404


def test_student_list_reports_latest_completed_attended_class_date():
    company, store = _company_store("最近上课公司")
    trainer = _trainer("13834000103", company, store)
    today = timezone.localdate()
    client = _client(trainer)
    created = client.post(
        "/api/students/",
        {
            "mobile":"13834000104", "password":PASSWORD, "name":"上课学员",
            "home_store_id":store.id, "membership_kind":"month",
            "membership_starts_on":str(today - timedelta(days=30)),
            "membership_expires_on":str(today + timedelta(days=30)),
        }, format="json",
    )
    student = StudentProfile.objects.get(id=created.json()["id"])
    room = Room.objects.create(store=store, name="教室", capacity=1)
    template = CourseTemplate.objects.create(
        company=company, name="私教", category=CourseTemplate.Category.PRIVATE,
        default_duration_minutes=60, default_capacity=1,
        difficulty=CourseTemplate.Difficulty.BEGINNER, count_cost=1, stored_value_cost=1,
    )
    starts_at = timezone.now() - timedelta(days=2)
    schedule = CourseSchedule.objects.create(
        company=company, store=store, room=room, course_template=template,
        course_name_snapshot=template.name, category_snapshot=template.category,
        trainer=trainer, starts_at=starts_at, ends_at=starts_at + timedelta(hours=1),
        capacity=1, count_cost_snapshot=1, stored_value_cost_snapshot=1,
        status=CourseSchedule.Status.COMPLETED, completed_at=starts_at + timedelta(hours=1),
    )
    booking = Booking.objects.create(company=company, schedule=schedule, student=student)
    Attendance.objects.create(
        booking=booking, company=company, schedule=schedule, student=student,
        status=Attendance.Status.PRESENT, checked_in_at=starts_at, operated_by=trainer,
    )

    response = client.get("/api/students/")

    assert response.status_code == 200
    assert response.json()["results"][0]["latest_class_date"] == timezone.localtime(starts_at).date().isoformat()


def test_invalid_membership_period_rolls_back_account_and_profile_creation():
    company, store = _company_store("回滚公司")
    trainer = _trainer("13834000006", company, store)
    today = timezone.localdate()

    response = _client(trainer).post(
        "/api/students/",
        {
            "mobile": "13834000007", "password": PASSWORD, "name": "回滚学员",
            "home_store_id": store.id, "membership_kind": "count",
            "membership_starts_on": str(today + timedelta(days=1)),
            "membership_expires_on": str(today), "membership_balance": 10,
        }, format="json",
    )

    assert response.status_code == 400
    assert not UserAccount.objects.filter(mobile="13834000007").exists()
    assert not StudentProfile.objects.filter(account__mobile="13834000007").exists()


def test_profile_updates_enforce_role_specific_fields_and_tenant_scope():
    company, store = _company_store("更新公司")
    trainer = _trainer("13834000008", company, store)
    today = timezone.localdate()
    created = _client(trainer).post(
        "/api/students/",
        {
            "mobile": "13834000009", "password": PASSWORD, "name": "更新学员",
            "home_store_id": store.id, "membership_kind": "count",
            "membership_starts_on": str(today),
            "membership_expires_on": str(today + timedelta(days=30)), "membership_balance": 10,
        }, format="json",
    )
    student_id = created.json()["id"]
    student_account = UserAccount.objects.get(mobile="13834000009")
    admin = UserAccount.objects.create_user(
        mobile="13834000010", password=PASSWORD, name="公司管理员",
        platform_role=UserAccount.PlatformRole.COMPANY_ADMIN, company=company,
    )

    trainer_health = _client(trainer).patch(
        f"/api/students/{student_id}/",
        {"health_notes": "改善中", "training_goal": "增强核心"}, format="json",
    )
    trainer_membership = _client(trainer).patch(
        f"/api/students/{student_id}/", {"membership_balance": 99}, format="json",
    )
    admin_membership = _client(admin).patch(
        f"/api/students/{student_id}/",
        {
            "membership_expires_on": str(today + timedelta(days=60)),
            "membership_balance": 20,
            "membership_change_type": "replace",
            "membership_change_reason": "续期并更正剩余次数",
        },
        format="json",
    )
    student_contact = _client(student_account).patch(
        f"/api/students/{student_id}/", {"emergency_contact": "新联系人 13600000000"}, format="json",
    )

    assert trainer_health.status_code == 200
    assert trainer_health.json()["health_notes"] == "改善中"
    assert trainer_membership.status_code == 403
    assert admin_membership.status_code == 200
    assert admin_membership.json()["membership"]["balance"] == 20
    assert MembershipEntitlementChange.objects.filter(
        entitlement__student_id=student_id,
        kind=MembershipEntitlementChange.Kind.REPLACE,
    ).count() == 1
    assert student_contact.status_code == 200
    assert student_contact.json()["emergency_contact"] == "新联系人 13600000000"
