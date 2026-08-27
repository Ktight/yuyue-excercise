from rest_framework import serializers

from application.queries.accounts import AccountView


class CreateAccountSerializer(serializers.Serializer):
    mobile = serializers.CharField(max_length=32)
    password = serializers.CharField(trim_whitespace=False, write_only=True)
    role_codes = serializers.ListField(
        child=serializers.CharField(max_length=16),
        allow_empty=False,
    )
    status = serializers.ChoiceField(
        choices=("active", "disabled"),
        default="active",
    )


class UpdateAccountSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=("active", "disabled"))


def serialize_account(account: AccountView) -> dict:
    return {
        "id": str(account.account_id),
        "mobile": account.mobile,
        "status": account.status,
        "roles": list(account.roles),
        "coach_profile_id": (
            str(account.coach_profile_id)
            if account.coach_profile_id is not None
            else None
        ),
        "member_profile_id": (
            str(account.member_profile_id)
            if account.member_profile_id is not None
            else None
        ),
    }
