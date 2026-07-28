"""Reusable model mixins and managers."""

from django.db import models
from rest_framework import status
from rest_framework.response import Response

from apps.companies.models import Company
from core.responses import success_payload, success_response


class TenantManager(models.Manager):
    """Request-independent manager with an explicit tenant-scoping helper.

    Managers intentionally do not read thread-local request state: background
    jobs, commands and ASGI tasks must pass the tenant they are authorized to
    access.
    """

    def for_company(self, company_id):
        if company_id is None:
            raise ValueError('company_id is required for tenant-scoped queries.')
        return self.get_queryset().filter(company_id=company_id)


class TenantModelMixin(models.Model):
    """Shared fields for models that belong to a company tenant."""

    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = TenantManager()

    class Meta:
        abstract = True


class ContractResponseMixin:
    """Wrap ModelViewSet success responses in the public contract envelope."""

    @staticmethod
    def _wrap(response):
        response.data = success_payload(data=response.data)
        return response

    def create(self, request, *args, **kwargs):
        return self._wrap(super().create(request, *args, **kwargs))

    def retrieve(self, request, *args, **kwargs):
        return self._wrap(super().retrieve(request, *args, **kwargs))

    def update(self, request, *args, **kwargs):
        return self._wrap(super().update(request, *args, **kwargs))

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return success_response(data=None, status=status.HTTP_200_OK)


class NoContentDestroyMixin:
    """Return the HTTP 204 response used by organization contracts."""

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)
