from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from application.commands.registrations import (
    approve_member_registration,
    reject_member_registration,
    submit_member_registration,
)
from application.queries.registrations import list_member_registration_applications
from interfaces.api.auth.views import (
    ApplicationAPIView,
    CsrfEnforcedSessionAuthentication,
)

from .serializers import (
    MemberRegistrationApplicationCreateSerializer,
    serialize_member_registration_application,
)


class MemberRegistrationApplicationCollectionView(ApplicationAPIView):
    authentication_classes = [CsrfEnforcedSessionAuthentication]
    permission_classes = [AllowAny]

    def get_permissions(self):
        permission_classes = [AllowAny] if self.request.method == "POST" else [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get(self, request):
        applications = list_member_registration_applications(
            actor_account_id=request.user.id
        )
        return Response(
            {
                "data": [
                    serialize_member_registration_application(application)
                    for application in applications
                ]
            }
        )

    def post(self, request):
        data = self.validate(
            MemberRegistrationApplicationCreateSerializer(data=request.data)
        )
        application = submit_member_registration(**data)
        return Response(
            {"data": serialize_member_registration_application(application)},
            status=status.HTTP_202_ACCEPTED,
        )


class MemberRegistrationApplicationApprovalView(ApplicationAPIView):
    authentication_classes = [CsrfEnforcedSessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, application_id: int):
        application = approve_member_registration(
            actor_account_id=request.user.id,
            application_id=application_id,
        )
        return Response({"data": serialize_member_registration_application(application)})


class MemberRegistrationApplicationRejectionView(ApplicationAPIView):
    authentication_classes = [CsrfEnforcedSessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, application_id: int):
        application = reject_member_registration(
            actor_account_id=request.user.id,
            application_id=application_id,
        )
        return Response({"data": serialize_member_registration_application(application)})
