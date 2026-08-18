from rest_framework import serializers


class VenueListQuerySerializer(serializers.Serializer):
    page_size = serializers.IntegerField(min_value=1, max_value=100, required=False, default=20)
    cursor = serializers.CharField(required=False, allow_blank=False)


class VenueCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    image = serializers.CharField(max_length=1024, required=False, allow_blank=True)
    address = serializers.CharField(max_length=500)
    location_info = serializers.CharField(max_length=500, required=False, allow_blank=True)
    contact = serializers.CharField(max_length=100, required=False, allow_blank=True)


class VenuePatchSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200, required=False)
    image = serializers.CharField(max_length=1024, required=False, allow_blank=True)
    address = serializers.CharField(max_length=500, required=False)
    location_info = serializers.CharField(max_length=500, required=False, allow_blank=True)
    contact = serializers.CharField(max_length=100, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=("active", "disabled"), required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("至少提交一个字段。", code="empty_patch")
        ordinary = {"name", "image", "address", "location_info", "contact"}
        if "status" in attrs and set(attrs) & ordinary:
            raise serializers.ValidationError(
                "资料字段和状态无法在一个原子操作中同时修改。",
                code="multiple_commands_required",
            )
        return attrs


def serialize_venue(venue) -> dict:
    return {
        "id": str(venue.id),
        "name": venue.name,
        "image": venue.image,
        "address": venue.address,
        "location_info": venue.location_info,
        "contact": venue.contact,
        "status": venue.status,
    }
