from rest_framework import serializers

from .pagination import PaginatedListSerializer

from apps.people.models import MembershipEntitlement, StudentRegistrationApplication


class RegistrationSubmitSerializer(serializers.Serializer):
    registration_slug = serializers.SlugField(max_length=80)
    home_store_id = serializers.IntegerField(min_value=1)
    name = serializers.CharField(max_length=100, allow_blank=False)
    mobile = serializers.CharField(max_length=32, allow_blank=False)
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class RegistrationSubmissionSerializer(serializers.Serializer):
    id = serializers.CharField()
    status = serializers.CharField()
    tracking_token = serializers.CharField()
    created_at = serializers.DateTimeField()


class RegistrationResultSerializer(serializers.Serializer):
    id = serializers.CharField()
    status = serializers.CharField()
    company_name = serializers.CharField()
    home_store_name = serializers.CharField()
    reviewed_at = serializers.DateTimeField(allow_null=True)
    rejection_reason = serializers.CharField()
    can_login = serializers.BooleanField()


class RegistrationApplicationSerializer(serializers.Serializer):
    id = serializers.CharField()
    company = serializers.DictField()
    home_store = serializers.DictField()
    name = serializers.CharField()
    mobile = serializers.CharField()
    status = serializers.CharField()
    reviewed_by = serializers.DictField(allow_null=True)
    reviewed_at = serializers.DateTimeField(allow_null=True)
    rejection_reason = serializers.CharField()
    created_student_id = serializers.CharField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class RegistrationApplicationListSerializer(PaginatedListSerializer):
    results = RegistrationApplicationSerializer(many=True)


class RegistrationApprovalSerializer(serializers.Serializer):
    membership_kind = serializers.ChoiceField(choices=MembershipEntitlement.Kind.choices)
    membership_starts_on = serializers.DateField()
    membership_expires_on = serializers.DateField()
    membership_balance = serializers.IntegerField(min_value=0, default=0)
    primary_trainer_id = serializers.IntegerField(
        min_value=1, required=False, allow_null=True, default=None
    )


class RegistrationRejectionSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False, trim_whitespace=True)


class RegistrationEntrySerializer(serializers.Serializer):
    registration_slug = serializers.CharField()
    company_name = serializers.CharField()
    stores = serializers.ListField(child=serializers.DictField())


def serialize_application(application: StudentRegistrationApplication) -> dict:
    return {
        "id": str(application.id),
        "company": {"id": str(application.company_id), "name": application.company.name},
        "home_store": {"id": str(application.home_store_id), "name": application.home_store.name},
        "name": application.name,
        "mobile": application.mobile,
        "status": application.status,
        "reviewed_by": (
            {"id": str(application.reviewed_by_id), "name": application.reviewed_by.name}
            if application.reviewed_by_id else None
        ),
        "reviewed_at": application.reviewed_at.isoformat() if application.reviewed_at else None,
        "rejection_reason": application.rejection_reason,
        "created_student_id": str(application.created_student_id) if application.created_student_id else None,
        "created_at": application.created_at.isoformat(),
        "updated_at": application.updated_at.isoformat(),
    }


def serialize_result(application: StudentRegistrationApplication) -> dict:
    return {
        "id": str(application.id),
        "status": application.status,
        "company_name": application.company.name,
        "home_store_name": application.home_store.name,
        "reviewed_at": application.reviewed_at.isoformat() if application.reviewed_at else None,
        "rejection_reason": (
            application.rejection_reason
            if application.status == StudentRegistrationApplication.Status.REJECTED else ""
        ),
        "can_login": application.status == StudentRegistrationApplication.Status.APPROVED,
    }
