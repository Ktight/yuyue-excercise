from rest_framework import serializers

from .pagination import PaginatedListSerializer

from apps.venues.models import Company, Room, Store


class V2CompanyCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, allow_blank=False)
    registration_slug = serializers.SlugField(max_length=80, required=False)
    contact_name = serializers.CharField(max_length=100, allow_blank=False)
    contact_mobile = serializers.CharField(max_length=32, allow_blank=False)
    contract_starts_on = serializers.DateField()
    contract_ends_on = serializers.DateField()


class V2CompanyUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, allow_blank=False, required=False)
    contact_name = serializers.CharField(max_length=100, allow_blank=False, required=False)
    contact_mobile = serializers.CharField(max_length=32, allow_blank=False, required=False)
    contract_starts_on = serializers.DateField(required=False)
    contract_ends_on = serializers.DateField(required=False)
    status = serializers.ChoiceField(choices=Company.Status.choices, required=False)


class V2CompanySerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(read_only=True)
    registration_slug = serializers.CharField(read_only=True)
    contact_name = serializers.CharField(read_only=True)
    contact_mobile = serializers.CharField(read_only=True)
    contract_starts_on = serializers.DateField(read_only=True)
    contract_ends_on = serializers.DateField(read_only=True)
    status = serializers.CharField(read_only=True)
    first_activated_at = serializers.DateTimeField(read_only=True, allow_null=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class V2CompanyListSerializer(PaginatedListSerializer):
    results = V2CompanySerializer(many=True)


def serialize_company(company: Company) -> dict:
    return {
        "id": str(company.id),
        "name": company.name,
        "registration_slug": company.registration_slug,
        "contact_name": company.contact_name,
        "contact_mobile": company.contact_mobile,
        "contract_starts_on": company.contract_starts_on.isoformat(),
        "contract_ends_on": company.contract_ends_on.isoformat(),
        "status": company.status,
        "first_activated_at": company.first_activated_at.isoformat().replace("+00:00", "Z") if company.first_activated_at else None,
        "created_at": company.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": company.updated_at.isoformat().replace("+00:00", "Z"),
    }


class V2RoomWriteSerializer(serializers.Serializer):
    store_id = serializers.IntegerField(min_value=1)
    name = serializers.CharField(max_length=200, allow_blank=False)
    capacity = serializers.IntegerField(min_value=1)
    facilities = serializers.ListField(child=serializers.CharField(max_length=100), default=list)
    status = serializers.ChoiceField(choices=Room.Status.choices, default=Room.Status.ACTIVE)


class V2RoomSerializer(V2RoomWriteSerializer):
    id = serializers.CharField(read_only=True)
    company_id = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class V2RoomListSerializer(PaginatedListSerializer):
    results = V2RoomSerializer(many=True)


class V2RoomUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, allow_blank=False, required=False)
    capacity = serializers.IntegerField(min_value=1, required=False)
    facilities = serializers.ListField(child=serializers.CharField(max_length=100), required=False)
    status = serializers.ChoiceField(choices=Room.Status.choices, required=False)


def serialize_room(room: Room) -> dict:
    return {
        "id": str(room.id), "company_id": str(room.store.company_id), "store_id": str(room.store_id),
        "name": room.name, "capacity": room.capacity, "facilities": room.facilities, "status": room.status,
        "created_at": room.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": room.updated_at.isoformat().replace("+00:00", "Z"),
    }


class V2StoreWriteSerializer(serializers.Serializer):
    company_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    name = serializers.CharField(max_length=200, allow_blank=False)
    address = serializers.CharField(max_length=500, allow_blank=False)
    contact_mobile = serializers.CharField(max_length=32, allow_blank=True, default="")
    business_hours = serializers.CharField(max_length=200, allow_blank=True, default="")
    weekly_business_hours = serializers.JSONField(default=Store._meta.get_field("weekly_business_hours").default)
    status = serializers.ChoiceField(choices=Store.Status.choices, default=Store.Status.ACTIVE)


class V2StoreSerializer(V2StoreWriteSerializer):
    id = serializers.CharField(read_only=True)
    rooms = V2RoomSerializer(many=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class V2StoreListSerializer(PaginatedListSerializer):
    results = V2StoreSerializer(many=True)


class V2StoreUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, allow_blank=False, required=False)
    address = serializers.CharField(max_length=500, allow_blank=False, required=False)
    contact_mobile = serializers.CharField(max_length=32, allow_blank=True, required=False)
    business_hours = serializers.CharField(max_length=200, allow_blank=True, required=False)
    weekly_business_hours = serializers.JSONField(required=False)
    status = serializers.ChoiceField(choices=Store.Status.choices, required=False)


def serialize_store(store: Store) -> dict:
    rooms = getattr(store, "ordered_rooms", None)
    if rooms is None:
        rooms = store.rooms.all().order_by("id")
    return {
        "id": str(store.id), "company_id": str(store.company_id), "name": store.name,
        "address": store.address, "contact_mobile": store.contact_mobile,
        "business_hours": store.business_hours, "status": store.status,
        "weekly_business_hours": store.weekly_business_hours,
        "rooms": [serialize_room(room) for room in rooms],
        "created_at": store.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": store.updated_at.isoformat().replace("+00:00", "Z"),
    }
