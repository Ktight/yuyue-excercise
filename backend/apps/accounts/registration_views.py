from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from core.responses import success_response

from .registration import (
    issue_verification_code,
    register_student,
    verify_code,
)
from .registration_serializers import (
    StudentRegistrationSerializer,
    VerificationCodeRequestSerializer,
    VerificationCodeVerifySerializer,
)
from .throttles import (
    RegistrationIPRateThrottle,
    VerificationDeviceRateThrottle,
    VerificationIPDailyRateThrottle,
    VerificationIPRateThrottle,
    VerificationPhoneDailyRateThrottle,
    VerificationPhoneRateThrottle,
)


class VerificationCodeView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [
        VerificationIPRateThrottle,
        VerificationIPDailyRateThrottle,
        VerificationPhoneRateThrottle,
        VerificationPhoneDailyRateThrottle,
        VerificationDeviceRateThrottle,
    ]

    def post(self, request):
        serializer = VerificationCodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = issue_verification_code(
            phone=serializer.validated_data['phone'],
            purpose=serializer.validated_data['purpose'],
            request=request,
        )
        return success_response(data=data, status=status.HTTP_202_ACCEPTED)


class VerificationCodeVerifyView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [VerificationIPRateThrottle, VerificationPhoneRateThrottle]

    def post(self, request):
        serializer = VerificationCodeVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success_response(data=verify_code(request=request, **serializer.validated_data))


class StudentRegistrationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [RegistrationIPRateThrottle]

    def post(self, request):
        serializer = StudentRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = register_student(request=request, **serializer.validated_data)
        return success_response(data=data, status=status.HTTP_201_CREATED)
