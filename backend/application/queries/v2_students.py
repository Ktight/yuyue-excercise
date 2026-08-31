"""Tenant-scoped V2 student read use cases.

This module owns the complete student visibility rule.  API views deliberately do
not rebuild role predicates so list, detail and nested resources cannot drift.
"""

from django.db.models import Exists, OuterRef, Q, Subquery
from django.db.models.functions import JSONObject
from rest_framework.exceptions import PermissionDenied

from apps.accounts.models import UserAccount
from apps.people.models import BodyAssessment, MembershipEntitlementChange, StudentProfile
from apps.scheduling.models import Attendance, CourseSchedule
from apps.training.models import ClassRecord


def visible_students(actor: UserAccount):
    """Return students the actor may read, including historical trainer access.

    A trainer keeps read access to a student they have actually taught even after
    the student's primary trainer changes.  Mutation authorization intentionally
    remains in the command layer and is limited to the current primary trainer.
    """

    latest_class_at = Attendance.objects.filter(
        student_id=OuterRef("pk"),
        status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
        schedule__status=CourseSchedule.Status.COMPLETED,
    ).order_by("-schedule__starts_at", "-id").values("schedule__starts_at")[:1]
    latest_assessment = BodyAssessment.objects.filter(
        student_id=OuterRef("pk"),
    ).order_by("-assess_date", "-id").annotate(payload=JSONObject(
        id="id",
        assess_date="assess_date",
        height="height",
        weight="weight",
        flexibility_score="flexibility_score",
        core_strength_score="core_strength_score",
        photos="photos",
    )).values("payload")[:1]
    students = StudentProfile.objects.select_related(
        "account", "home_store", "primary_trainer", "membership_entitlement",
    ).annotate(
        latest_class_at=Subquery(latest_class_at),
        latest_assessment=Subquery(latest_assessment),
    )
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return students
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return students.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return students.filter(
            company_id=actor.company_id,
            home_store_id=actor.primary_store_id,
        )
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        taught_history = ClassRecord.objects.filter(
            student_id=OuterRef("pk"),
            trainer_id=actor.id,
            company_id=actor.company_id,
        )
        return students.filter(company_id=actor.company_id).annotate(
            taught_by_actor=Exists(taught_history),
        ).filter(Q(primary_trainer_id=actor.id) | Q(taught_by_actor=True))
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return students.filter(account_id=actor.id)
    raise PermissionDenied()


def membership_changes_for(student: StudentProfile):
    """Return the entitlement audit stream for an already-authorized student."""

    return MembershipEntitlementChange.objects.select_related("actor").filter(
        entitlement=student.membership_entitlement,
    ).order_by("operated_at", "id")


def assessments_for(student: StudentProfile):
    """Return body assessments for an already-authorized student."""

    return BodyAssessment.objects.select_related("recorder").filter(
        student=student,
    ).order_by("-assess_date", "-id")
