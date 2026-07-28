from rest_framework import serializers

from core.constants import UserRole

from .models import Company, Room, Store


class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ['id', 'store', 'name', 'capacity', 'facilities', 'status']


class StoreSerializer(serializers.ModelSerializer):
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


class CompanySerializer(serializers.ModelSerializer):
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
        return attrs
