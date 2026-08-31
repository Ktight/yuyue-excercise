class TenantContextMiddleware:
    """Expose tenant context for session-authenticated API requests.

    JWT authentication happens later in DRF and is covered by TenantJWTAuthentication.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        request.company_id = (
            getattr(user, "company_id", None)
            if getattr(user, "is_authenticated", False)
            else None
        )
        return self.get_response(request)
