from rest_framework import serializers

from apps.accounts.models import UserAccount
from apps.people.models import MembershipEntitlement


class V2UserCreateSerializer(serializers.Serializer):
    mobile = serializers.CharField(max_length=32)
    password = serializers.CharField(trim_whitespace=False, write_only=True)
    name = serializers.CharField(max_length=100, allow_blank=False)
    role = serializers.ChoiceField(choices=UserAccount.PlatformRole.choices)
    company_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    primary_store_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=UserAccount.Status.choices,
        default=UserAccount.Status.ACTIVE,
    )
    membership_kind = serializers.ChoiceField(
        choices=MembershipEntitlement.Kind.choices,
        required=False,
        allow_null=True,
    )
    membership_starts_on = serializers.DateField(required=False, allow_null=True)
    membership_expires_on = serializers.DateField(required=False, allow_null=True)
    membership_balance = serializers.IntegerField(min_value=0, default=0)
