from datetime import timedelta
import json

from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.commands.students import create_student, update_student
from application.errors import ValidationError
from application.queries.v2_students import membership_changes_for, visible_students
from apps.people.models import StudentProfile
from interfaces.api.auth.views import ApplicationAPIView

from .student_serializers import (
    V2StudentCreateSerializer, V2StudentListSerializer, V2StudentSerializer,
    V2StudentUpdateSerializer,
    V2MembershipChangeListSerializer,
)
from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER


def _validity(entitlement, today):
    if entitlement.expires_on < today:
        return "expired"
    if entitlement.starts_on > today:
        return "not_started"
    if entitlement.expires_on < today + timedelta(days=7):
        return "expiring"
    return "active"


def _serialize_latest_assessment(student):
    latest = student.latest_assessment
    if latest is None:
        return None
    photos = latest["photos"]
    if isinstance(photos, str):
        photos = json.loads(photos)
    return {
        "id": str(latest["id"]),
        "assess_date": latest["assess_date"],
        "height": latest["height"],
        "weight": latest["weight"],
        "flexibility_score": latest["flexibility_score"],
        "core_strength_score": latest["core_strength_score"],
        "photos": photos,
    }


def serialize_student(student: StudentProfile, today=None) -> dict:
    today = today or timezone.localdate()
    membership = student.membership_entitlement
    trainer = student.primary_trainer
    latest_class_at = getattr(student, "latest_class_at", None)
    return {
        "id": str(student.id), "company_id": str(student.company_id),
        "account": {
            "id": str(student.account_id), "mobile": student.account.mobile,
            "name": student.account.name, "avatar": student.account.avatar,
            "status": student.account.status,
        },
        "home_store": {"id": str(student.home_store_id), "name": student.home_store.name},
        "primary_trainer": None if trainer is None else {
            "id": str(trainer.id), "name": trainer.name, "avatar": trainer.avatar,
        },
        "gender": student.gender,
        "birth_date": student.birth_date.isoformat() if student.birth_date else None,
        "emergency_contact": student.emergency_contact, "health_notes": student.health_notes,
        "injury_history": student.injury_history, "contraindications": student.contraindications,
        "training_goal": student.training_goal, "preferred_style": student.preferred_style,
        "status": student.status,
        "membership": {
            "kind": membership.kind, "starts_on": membership.starts_on.isoformat(),
            "expires_on": membership.expires_on.isoformat(), "balance": membership.balance,
            "validity_status": _validity(membership, today),
        },
        "latest_assessment": _serialize_latest_assessment(student),
        "latest_class_date": timezone.localtime(latest_class_at).date().isoformat() if latest_class_at else None,
        "created_at": student.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": student.updated_at.isoformat().replace("+00:00", "Z"),
    }


class V2StudentCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_students_list",
        parameters=[PAGE_PARAMETER, OpenApiParameter("q", str), OpenApiParameter("home_store_id", int), OpenApiParameter("primary_trainer_id", int), OpenApiParameter("membership_status", str, enum=["active", "expiring", "expired", "not_started"])],
        responses={200: V2StudentListSerializer},
    )
    def get(self, request):
        allowed = {"q", "home_store_id", "primary_trainer_id", "membership_status", "page"}
        unknown = set(request.query_params) - allowed
        if unknown:
            raise ValidationError(details={"fields": {field: [{"code": "unknown_field", "message": "未知参数。"}] for field in sorted(unknown)}})
        students = visible_students(request.user)
        query = request.query_params.get("q", "").strip()
        if query:
            students = students.filter(Q(account__name__icontains=query) | Q(account__mobile__icontains=query))
        for field in ["home_store_id", "primary_trainer_id"]:
            value = request.query_params.get(field)
            if value:
                try: students = students.filter(**{field: int(value)})
                except ValueError: raise ValidationError(details={"field": field, "code": "invalid_integer"}) from None
        membership_status = request.query_params.get("membership_status")
        today = timezone.localdate()
        if membership_status:
            if membership_status == "expired": students = students.filter(membership_entitlement__expires_on__lt=today)
            elif membership_status == "not_started": students = students.filter(membership_entitlement__starts_on__gt=today)
            elif membership_status == "expiring": students = students.filter(membership_entitlement__starts_on__lte=today, membership_entitlement__expires_on__gte=today, membership_entitlement__expires_on__lt=today + timedelta(days=7))
            elif membership_status == "active": students = students.filter(membership_entitlement__starts_on__lte=today, membership_entitlement__expires_on__gte=today + timedelta(days=7))
            else: raise ValidationError(details={"field": "membership_status", "code": "invalid_choice"})
        return self.paginated_response(
            request,
            students.order_by("account__name", "id"),
            lambda item: serialize_student(item, today),
        )

    @extend_schema(operation_id="v2_students_create", request=V2StudentCreateSerializer, responses={201: V2StudentSerializer})
    def post(self, request):
        data = self.validate(V2StudentCreateSerializer(data=request.data))
        student = create_student(
            actor_account_id=request.user.id,
            company_id=data.pop("company_id", None),
            primary_trainer_id=data.pop("primary_trainer_id", None),
            **data,
        )
        student = visible_students(request.user).get(id=student.id)
        return Response(serialize_student(student), status=201)


class V2StudentDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_students_retrieve", responses={200: V2StudentSerializer})
    def get(self, request, student_id: int):
        student = visible_students(request.user).filter(id=student_id).first()
        if student is None:
            raise NotFound()
        return Response(serialize_student(student))

    @extend_schema(operation_id="v2_students_update", request=V2StudentUpdateSerializer, responses={200: V2StudentSerializer})
    def patch(self, request, student_id: int):
        student = visible_students(request.user).filter(id=student_id).first()
        if student is None:
            raise NotFound()
        data = self.validate(V2StudentUpdateSerializer(data=request.data, partial=True))
        student = update_student(actor_account_id=request.user.id, student_id=student_id, values=data)
        student = visible_students(request.user).get(id=student.id)
        return Response(serialize_student(student))


class V2MembershipChangeCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(operation_id="v2_membership_changes_list", parameters=[PAGE_PARAMETER], responses={200: V2MembershipChangeListSerializer})
    def get(self, request, student_id: int):
        student = visible_students(request.user).filter(id=student_id).first()
        if student is None:
            raise NotFound()
        changes = membership_changes_for(student)
        return self.paginated_response(request, changes, lambda change: {
                "id": str(change.id),
                "kind": change.kind,
                "before_snapshot": change.before_snapshot,
                "after_snapshot": change.after_snapshot,
                "reason": change.reason,
                "actor": {"id": str(change.actor_id), "name": change.actor.name},
                "operated_at": change.operated_at.isoformat().replace("+00:00", "Z"),
            })
