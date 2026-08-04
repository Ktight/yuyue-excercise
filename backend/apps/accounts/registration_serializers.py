from django.contrib.auth import password_validation
from rest_framework import serializers

from core.constants import VerificationPurpose
from core.serializers import RejectUnknownFieldsMixin
from core.validators import PHONE_VALIDATOR


class VerificationCodeRequestSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    phone = serializers.CharField(max_length=20, validators=[PHONE_VALIDATOR])
    purpose = serializers.ChoiceField(choices=VerificationPurpose.CHOICES)
    device_id = serializers.CharField(max_length=128, required=False, write_only=True)


class VerificationCodeVerifySerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    phone = serializers.CharField(max_length=20, validators=[PHONE_VALIDATOR])
    purpose = serializers.ChoiceField(choices=VerificationPurpose.CHOICES)
    code = serializers.RegexField(r'^\d{6}$', write_only=True)


class StudentRegistrationSerializer(RejectUnknownFieldsMixin, serializers.Serializer):
    verification_token = serializers.CharField(max_length=256, write_only=True)
    password = serializers.CharField(
        min_length=8,
        max_length=128,
        trim_whitespace=False,
        write_only=True,
    )
    display_name = serializers.CharField(min_length=1, max_length=100)
    consent_version = serializers.CharField(min_length=1, max_length=32)

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value
