from rest_framework import serializers

from .pagination import PaginatedListSerializer

from apps.people.models import MembershipEntitlement, StudentProfile


class V2StudentCreateSerializer(serializers.Serializer):
    mobile = serializers.CharField(max_length=32, allow_blank=False)
    password = serializers.CharField(trim_whitespace=False, write_only=True)
    name = serializers.CharField(max_length=100, allow_blank=False)
    company_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    home_store_id = serializers.IntegerField(min_value=1)
    primary_trainer_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=StudentProfile.Gender.choices, default=StudentProfile.Gender.UNSPECIFIED)
    birth_date = serializers.DateField(required=False, allow_null=True, default=None)
    emergency_contact = serializers.CharField(max_length=200, allow_blank=True, default="")
    health_notes = serializers.CharField(allow_blank=True, default="")
    injury_history = serializers.CharField(allow_blank=True, default="")
    contraindications = serializers.CharField(allow_blank=True, default="")
    training_goal = serializers.CharField(max_length=500, allow_blank=True, default="")
    preferred_style = serializers.CharField(max_length=200, allow_blank=True, default="")
    membership_kind = serializers.ChoiceField(choices=MembershipEntitlement.Kind.choices)
    membership_starts_on = serializers.DateField()
    membership_expires_on = serializers.DateField()
    membership_balance = serializers.IntegerField(min_value=0, default=0)


class V2StudentSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    account = serializers.DictField()
    home_store = serializers.DictField()
    primary_trainer = serializers.DictField(allow_null=True)
    gender = serializers.CharField()
    birth_date = serializers.DateField(allow_null=True)
    emergency_contact = serializers.CharField()
    health_notes = serializers.CharField()
    injury_history = serializers.CharField()
    contraindications = serializers.CharField()
    training_goal = serializers.CharField()
    preferred_style = serializers.CharField()
    status = serializers.CharField()
    membership = serializers.DictField()
    latest_assessment = serializers.DictField(allow_null=True)
    latest_class_date = serializers.DateField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class V2StudentListSerializer(PaginatedListSerializer):
    results = V2StudentSerializer(many=True)


class V2StudentUpdateSerializer(serializers.Serializer):
    home_store_id = serializers.IntegerField(min_value=1, required=False)
    primary_trainer_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    gender = serializers.ChoiceField(choices=StudentProfile.Gender.choices, required=False)
    birth_date = serializers.DateField(required=False, allow_null=True)
    emergency_contact = serializers.CharField(max_length=200, allow_blank=True, required=False)
    health_notes = serializers.CharField(allow_blank=True, required=False)
    injury_history = serializers.CharField(allow_blank=True, required=False)
    contraindications = serializers.CharField(allow_blank=True, required=False)
    training_goal = serializers.CharField(max_length=500, allow_blank=True, required=False)
    preferred_style = serializers.CharField(max_length=200, allow_blank=True, required=False)
    status = serializers.ChoiceField(choices=StudentProfile.Status.choices, required=False)
    membership_kind = serializers.ChoiceField(choices=MembershipEntitlement.Kind.choices, required=False)
    membership_starts_on = serializers.DateField(required=False)
    membership_expires_on = serializers.DateField(required=False)
    membership_balance = serializers.IntegerField(min_value=0, required=False)
    membership_change_type = serializers.ChoiceField(
        choices=[("renew", "续期"), ("replace", "换卡"), ("balance_correction", "余额更正")],
        required=False,
    )
    membership_change_reason = serializers.CharField(allow_blank=False, required=False)


class V2MembershipChangeSerializer(serializers.Serializer):
    id = serializers.CharField()
    kind = serializers.CharField()
    before_snapshot = serializers.DictField(allow_null=True)
    after_snapshot = serializers.DictField()
    reason = serializers.CharField()
    actor = serializers.DictField()
    operated_at = serializers.DateTimeField()


class V2MembershipChangeListSerializer(PaginatedListSerializer):
    results = V2MembershipChangeSerializer(many=True)
