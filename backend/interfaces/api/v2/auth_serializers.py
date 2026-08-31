from rest_framework import serializers

from .pagination import PaginatedListSerializer
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from application.queries.v2_authentication import account_for_login
from apps.accounts.models import UserAccount
from config.v2_schema import LOGIN_ERROR_CODE_CHOICES


class V2LoginAuthenticationFailed(AuthenticationFailed):
    """Authentication failure carrying a stable public login error code."""

    def __init__(self, *, error_code: str, message: str):
        self.error_code = error_code
        self.public_message = message
        super().__init__(detail=message, code=error_code)


class V2TokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["user_id"] = str(user.id)
        token["role"] = user.platform_role
        token["name"] = user.name
        return token


def serialize_v2_user(user) -> dict:
    return {
        "id": str(user.id),
        "mobile": user.mobile,
        "name": user.name,
        "avatar": user.avatar,
        "role": user.platform_role,
        "company_id": str(user.company_id) if user.company_id is not None else None,
        "primary_store_id": (
            str(user.primary_store_id) if user.primary_store_id is not None else None
        ),
        "status": user.status,
    }


class V2LoginSerializer(V2TokenObtainPairSerializer):
    def validate(self, attrs):
        mobile = attrs[self.username_field]
        password = attrs["password"]
        account = account_for_login(mobile)

        if account is None:
            # Match Django's ModelBackend dummy hash so unknown accounts and
            # wrong passwords both pay one password-hash cost.
            UserAccount().set_password(password)
            raise V2LoginAuthenticationFailed(
                error_code="invalid_credentials",
                message="手机号或密码错误。",
            )

        if not account.check_password(password):
            raise V2LoginAuthenticationFailed(
                error_code="invalid_credentials",
                message="手机号或密码错误。",
            )

        if not account.is_active:
            raise V2LoginAuthenticationFailed(
                error_code="account_disabled",
                message="账号已停用，请联系管理员。",
            )

        refresh = self.get_token(account)
        self.user = account
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": serialize_v2_user(account),
        }


class V2ProfilePatchSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, allow_blank=False, required=False)
    avatar = serializers.CharField(max_length=1024, allow_blank=True, required=False)


class V2PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False, write_only=True)
    new_password = serializers.CharField(trim_whitespace=False, write_only=True)


class V2UserSerializer(serializers.Serializer):
    id = serializers.CharField()
    mobile = serializers.CharField()
    name = serializers.CharField()
    avatar = serializers.CharField()
    role = serializers.ChoiceField(choices=UserAccount.PlatformRole.choices)
    company_id = serializers.CharField(allow_null=True)
    primary_store_id = serializers.CharField(allow_null=True)
    status = serializers.ChoiceField(choices=UserAccount.Status.choices)


class V2UserListSerializer(PaginatedListSerializer):
    results = V2UserSerializer(many=True)


class V2TokenPairSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()


class V2LoginResponseSerializer(V2TokenPairSerializer):
    user = V2UserSerializer()


class V2LoginErrorBodySerializer(serializers.Serializer):
    code = serializers.ChoiceField(choices=LOGIN_ERROR_CODE_CHOICES)
    message = serializers.CharField()
    details = serializers.DictField()
    request_id = serializers.CharField()


class V2LoginErrorEnvelopeSerializer(serializers.Serializer):
    error = V2LoginErrorBodySerializer()
