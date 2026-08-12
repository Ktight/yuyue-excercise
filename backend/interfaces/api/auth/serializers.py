from rest_framework import serializers

from application.dto import AuthenticatedIdentity


class LoginSerializer(serializers.Serializer):
    login = serializers.CharField(max_length=32)
    password = serializers.CharField(trim_whitespace=False, write_only=True)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False, write_only=True)
    new_password = serializers.CharField(trim_whitespace=False, write_only=True)


def serialize_identity(identity: AuthenticatedIdentity) -> dict:
    return {
        "account": {
            "id": str(identity.account_id),
            "login": identity.login,
        },
        "roles": list(identity.roles),
        "coach_profile_id": (
            str(identity.coach_profile_id)
            if identity.coach_profile_id is not None
            else None
        ),
        "member_profile_id": (
            str(identity.member_profile_id)
            if identity.member_profile_id is not None
            else None
        ),
    }


def validation_details(serializer: serializers.Serializer) -> dict:
    fields: dict[str, list[dict[str, str]]] = {}
    for field, errors in serializer.errors.items():
        fields[field] = [
            {
                "code": getattr(error, "code", "invalid"),
                "message": str(error),
            }
            for error in errors
        ]
    return {"fields": fields}
