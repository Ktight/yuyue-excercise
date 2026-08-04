from rest_framework import serializers, viewsets
from rest_framework.exceptions import PermissionDenied

from core.constants import UserRole
from core.mixins import ContractResponseMixin, NoContentDestroyMixin
from core.permissions import IsCompanyAdmin, IsStoreManager, IsSuperAdmin
from core.throttles import BusinessMutationRateThrottle

from .models import Company, Room, Store
from .serializers import CompanySerializer, RoomSerializer, StoreSerializer


class CompanyViewSet(
    NoContentDestroyMixin,
    ContractResponseMixin,
    viewsets.ModelViewSet,
):
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    throttle_classes = [BusinessMutationRateThrottle]
    queryset = Company.objects.all()
    serializer_class = CompanySerializer

    def get_permissions(self):
        permission_classes = (
            [IsSuperAdmin]
            if self.action in {'create', 'destroy'}
            else [IsCompanyAdmin]
        )
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.role == UserRole.SUPER_ADMIN:
            return queryset
        return queryset.filter(pk=self.request.user.company_id)


class StoreViewSet(
    NoContentDestroyMixin,
    ContractResponseMixin,
    viewsets.ModelViewSet,
):
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    throttle_classes = [BusinessMutationRateThrottle]
    queryset = Store.objects.select_related('company').prefetch_related('rooms')
    serializer_class = StoreSerializer

    def get_permissions(self):
        permission_classes = (
            [IsStoreManager]
            if self.action in {'list', 'retrieve'}
            else [IsCompanyAdmin]
        )
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role == UserRole.SUPER_ADMIN:
            return queryset
        if user.role == UserRole.STORE_MANAGER:
            return queryset.filter(
                company_id=user.company_id,
                pk=user.store_id,
            )
        return queryset.filter(company_id=user.company_id)

    def perform_create(self, serializer):
        user = self.request.user
        selected_company = serializer.validated_data.get('company')
        if user.role == UserRole.SUPER_ADMIN:
            if selected_company is None:
                raise serializers.ValidationError(
                    {'company': ['超级管理员创建门店时必须指定公司。']}
                )
            serializer.save()
            return
        if user.company_id is None:
            raise serializers.ValidationError(
                {'company': ['当前操作者未关联公司。']}
            )
        if selected_company is not None and selected_company.id != user.company_id:
            raise serializers.ValidationError(
                {'company': ['不能为其他公司创建门店。']}
            )
        serializer.save(company_id=user.company_id)


class RoomViewSet(
    NoContentDestroyMixin,
    ContractResponseMixin,
    viewsets.ModelViewSet,
):
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    throttle_classes = [BusinessMutationRateThrottle]
    queryset = Room.objects.select_related('store', 'store__company')
    serializer_class = RoomSerializer
    permission_classes = [IsStoreManager]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role == UserRole.SUPER_ADMIN:
            return queryset
        if user.role == UserRole.COMPANY_ADMIN:
            return queryset.filter(store__company_id=user.company_id)
        return queryset.filter(store_id=user.store_id)

    def _validate_store_scope(self, store):
        user = self.request.user
        if user.role == UserRole.SUPER_ADMIN:
            return
        if user.role == UserRole.COMPANY_ADMIN:
            if store.company_id == user.company_id:
                return
        elif store.id == user.store_id and store.company_id == user.company_id:
            return
        raise PermissionDenied('不能修改其他租户的场地。')

    def perform_create(self, serializer):
        store = serializer.validated_data['store']
        self._validate_store_scope(store)
        serializer.save()

    def perform_update(self, serializer):
        store = serializer.validated_data.get(
            'store',
            serializer.instance.store,
        )
        self._validate_store_scope(store)
        serializer.save()
