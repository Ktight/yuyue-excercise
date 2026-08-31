from rest_framework import serializers
from drf_spectacular.utils import OpenApiParameter


PAGE_PARAMETER = OpenApiParameter(
    "page",
    int,
    description="页码，从 1 开始；每页固定 20 条。",
)


class PaginatedListSerializer(serializers.Serializer):
    """Shared collection envelope; fields stay optional for legacy batch writes."""

    count = serializers.IntegerField(min_value=0, required=False)
    next = serializers.URLField(allow_null=True, required=False)
    previous = serializers.URLField(allow_null=True, required=False)
