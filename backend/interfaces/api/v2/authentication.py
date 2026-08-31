from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework_simplejwt.authentication import JWTAuthentication


def bind_tenant_context(request, user) -> None:
    company_id = getattr(user, "company_id", None)
    request.company_id = company_id
    request._request.company_id = company_id


class TenantJWTAuthentication(JWTAuthentication):
    """Authenticate a V2 JWT and expose its server-derived tenant on both DRF requests."""

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            user, _ = result
            bind_tenant_context(request, user)
        return result


class TenantJWTScheme(OpenApiAuthenticationExtension):
    target_class = "interfaces.api.v2.authentication.TenantJWTAuthentication"
    name = "jwtAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
