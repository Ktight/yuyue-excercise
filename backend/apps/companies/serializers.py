from rest_framework import serializers

from core.constants import UserRole
from core.serializers import RejectUnknownFieldsMixin

from .models import Company, Room, Store


class RoomSerializer(RejectUnknownFieldsMixin, serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ['id', 'store', 'name', 'capacity', 'facilities', 'status']


class StoreSerializer(RejectUnknownFieldsMixin, serializers.ModelSerializer):
    rooms = RoomSerializer(many=True, read_only=True)

    class Meta:
        model = Store
        fields = [
            'id',
            'company',
            'rooms',
            'name',
            'address',
            'phone',
            'business_hours',
            'status',
            'created_at',
        ]
        read_only_fields = ['rooms', 'created_at']
        extra_kwargs = {'company': {'required': False}}

    def validate(self, attrs):
        if (
            self.instance is not None
            and 'company' in attrs
            and attrs['company'].id != self.instance.company_id
        ):
            raise serializers.ValidationError(
                {'company': ['门店创建后不能转移到其他公司。']}
            )
        return attrs


class CompanySerializer(
    RejectUnknownFieldsMixin,
    serializers.ModelSerializer,
):
    class Meta:
        model = Company
        fields = [
            'id',
            'name',
            'contact_person',
            'contact_phone',
            'contract_start',
            'contract_end',
            'status',
            'created_at',
        ]
        read_only_fields = ['created_at']

    def validate(self, attrs):
        request = self.context.get('request')
        if (
            request is not None
            and request.user.role != UserRole.SUPER_ADMIN
            and {'contract_start', 'contract_end', 'status'} & set(attrs)
        ):
            raise serializers.ValidationError(
                {
                    'non_field_errors': [
                        '只有超级管理员可以修改合同期限或公司状态。'
                    ]
                }
            )
        contract_start = attrs.get(
            'contract_start',
            getattr(self.instance, 'contract_start', None),
        )
        contract_end = attrs.get(
            'contract_end',
            getattr(self.instance, 'contract_end', None),
        )
        if (
            contract_start is not None
            and contract_end is not None
            and contract_end < contract_start
        ):
            raise serializers.ValidationError(
                {'contract_end': ['合同结束日期不能早于开始日期。']}
            )
        return attrs
