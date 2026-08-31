from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema

from application.commands.v2_registrations import (
    approve_student_registration,
    get_registration_result,
    reject_student_registration,
    submit_student_registration,
)
from application.errors import PermissionDenied, ValidationError
from application.queries.v2_registrations import (
    operational_registration_entry,
    registration_application_queryset,
    visible_registration_applications,
)
from apps.accounts.models import UserAccount
from apps.people.models import StudentRegistrationApplication
from interfaces.api.auth.views import ApplicationAPIView
from interfaces.api.schema import error_responses

from .authentication import TenantJWTAuthentication
from .pagination import PAGE_PARAMETER
from .registration_serializers import (
    RegistrationApplicationListSerializer,
    RegistrationApplicationSerializer,
    RegistrationApprovalSerializer,
    RegistrationEntrySerializer,
    RegistrationRejectionSerializer,
    RegistrationResultSerializer,
    RegistrationSubmissionSerializer,
    RegistrationSubmitSerializer,
    serialize_application,
    serialize_result,
)


REGISTRATION_ERRORS = error_responses(400, 401, 403, 404, 409, 500)


class V2RegistrationEntryView(ApplicationAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="v2_registration_entry_retrieve",
        responses={200: RegistrationEntrySerializer, **error_responses(404, 409, 500)},
    )
    def get(self, request, registration_slug: str):
        today = timezone.localdate()
        company, stores = operational_registration_entry(
            registration_slug=registration_slug,
            today=today,
        )
        return Response({
            "registration_slug": company.registration_slug,
            "company_name": company.name,
            "stores": [{"id": str(store.id), "name": store.name} for store in stores],
        })


class V2RegistrationApplicationCollectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == "POST":
            return [AllowAny()]
        return super().get_permissions()

    @extend_schema(
        operation_id="v2_registration_applications_list",
        parameters=[
            PAGE_PARAMETER,
            OpenApiParameter("status", str, enum=StudentRegistrationApplication.Status.values),
            OpenApiParameter("home_store_id", int),
            OpenApiParameter("q", str),
        ],
        responses={200: RegistrationApplicationListSerializer, **REGISTRATION_ERRORS},
    )
    def get(self, request):
        if not request.user or not request.user.is_authenticated:
            raise PermissionDenied()
        unknown = set(request.query_params) - {"status", "home_store_id", "q", "page"}
        if unknown:
            raise ValidationError(details={"fields": {
                name: [{"code": "unknown_field"}] for name in sorted(unknown)
            }})
        queryset = visible_registration_applications(request.user)
        status = request.query_params.get("status")
        if status:
            if status not in StudentRegistrationApplication.Status.values:
                raise ValidationError(details={"field": "status", "code": "invalid_choice"})
            queryset = queryset.filter(status=status)
        if request.query_params.get("home_store_id"):
            queryset = queryset.filter(home_store_id=request.query_params["home_store_id"])
        q = request.query_params.get("q", "").strip()
        if q:
            queryset = queryset.filter(Q(name__icontains=q) | Q(mobile__icontains=q))
        return self.paginated_response(
            request,
            queryset.order_by("-created_at", "-id"),
            serialize_application,
        )

    @extend_schema(
        operation_id="v2_registration_applications_create",
        request=RegistrationSubmitSerializer,
        responses={202: RegistrationSubmissionSerializer, **error_responses(400, 404, 409, 500)},
        auth=[],
    )
    def post(self, request):
        data = self.validate(RegistrationSubmitSerializer(data=request.data))
        application, tracking_token = submit_student_registration(**data)
        return Response({
            "id": str(application.id),
            "status": application.status,
            "tracking_token": tracking_token,
            "created_at": application.created_at.isoformat(),
        }, status=202)


class V2RegistrationResultView(ApplicationAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        operation_id="v2_registration_application_result",
        parameters=[OpenApiParameter(
            "X-Registration-Token", str, location=OpenApiParameter.HEADER, required=True,
            description="Only returned once by the public application submission response.",
        )],
        responses={200: RegistrationResultSerializer, **error_responses(404, 500)},
    )
    def get(self, request, application_id: int):
        application = get_registration_result(
            application_id=application_id,
            tracking_token=request.headers.get("X-Registration-Token", ""),
        )
        application = registration_application_queryset().get(id=application.id)
        return Response(serialize_result(application))


class V2RegistrationApplicationDetailView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_registration_applications_retrieve",
        responses={200: RegistrationApplicationSerializer, **REGISTRATION_ERRORS},
    )
    def get(self, request, application_id: int):
        application = visible_registration_applications(request.user).filter(id=application_id).first()
        if application is None:
            raise NotFound()
        return Response(serialize_application(application))


class V2RegistrationApprovalView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_registration_applications_approve",
        request=RegistrationApprovalSerializer,
        responses={200: RegistrationApplicationSerializer, **REGISTRATION_ERRORS},
    )
    def post(self, request, application_id: int):
        data = self.validate(RegistrationApprovalSerializer(data=request.data))
        application = approve_student_registration(
            actor_account_id=request.user.id, application_id=application_id, **data
        )
        return Response(serialize_application(registration_application_queryset().get(id=application.id)))


class V2RegistrationRejectionView(ApplicationAPIView):
    authentication_classes = [TenantJWTAuthentication]
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="v2_registration_applications_reject",
        request=RegistrationRejectionSerializer,
        responses={200: RegistrationApplicationSerializer, **REGISTRATION_ERRORS},
    )
    def post(self, request, application_id: int):
        data = self.validate(RegistrationRejectionSerializer(data=request.data))
        application = reject_student_registration(
            actor_account_id=request.user.id, application_id=application_id, **data
        )
        return Response(serialize_application(registration_application_queryset().get(id=application.id)))
