from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from interfaces.api.auth.views import ApplicationAPIView


class V2ApiRootSerializer(serializers.Serializer):
    name = serializers.CharField()
    status = serializers.CharField()
    base_path = serializers.CharField()


class V2ApiRootView(ApplicationAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(operation_id="v2_api_root", responses={200: V2ApiRootSerializer})
    def get(self, request):
        return Response({
            "name": "NewYoga V2 API",
            "status": "ok",
            "base_path": "/api/",
        })
