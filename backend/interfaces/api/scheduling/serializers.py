from datetime import timezone
import re

from rest_framework import serializers
from interfaces.api.schema import PaginationLinksSerializer, PaginationMetaSerializer, UtcDateTimeField


_OFFSET = re.compile(r"(?:Z|[+-][0-9]{2}:[0-9]{2})$")


class CanonicalIDField(serializers.IntegerField):
    def to_internal_value(self, data):
        if type(data) is not int or data < 1:
            self.fail("invalid")
        return data


class AwareDateTimeField(serializers.DateTimeField):
    default_error_messages = {"invalid": "日期时间必须包含时区偏移。"}

    def to_internal_value(self, value):
        if not isinstance(value, str) or _OFFSET.search(value) is None:
            self.fail("invalid")
        return super().to_internal_value(value)


class StrictStringField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        return super().to_internal_value(data)


class CourseCreateSerializer(serializers.Serializer):
    coach_id = CanonicalIDField()
    member_id = CanonicalIDField()
    venue_id = CanonicalIDField()
    starts_at = AwareDateTimeField()
    ends_at = AwareDateTimeField()


class CoursePatchSerializer(serializers.Serializer):
    coach_id = CanonicalIDField(required=False)
    member_id = CanonicalIDField(required=False)
    venue_id = CanonicalIDField(required=False)
    starts_at = AwareDateTimeField(required=False)
    ends_at = AwareDateTimeField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("至少提供一个修改字段。")
        return attrs


class CourseCancellationSerializer(serializers.Serializer):
    cancellation_reason = StrictStringField(required=False, allow_blank=True, default="")


class AvailabilityQuerySerializer(serializers.Serializer):
    start_at = AwareDateTimeField()
    end_at = AwareDateTimeField()


class CourseSerializer(serializers.Serializer):
    id = serializers.CharField()
    coach_id = serializers.CharField()
    coach_name = serializers.CharField()
    member_id = serializers.CharField()
    member_name = serializers.CharField()
    venue_id = serializers.CharField()
    venue_name = serializers.CharField()
    starts_at = UtcDateTimeField()
    ends_at = UtcDateTimeField()
    schedule_status = serializers.ChoiceField(choices=("scheduled", "cancelled"))
    display_status = serializers.ChoiceField(choices=("scheduled", "in_progress", "finished", "cancelled"))
    cancelled_at = UtcDateTimeField(allow_null=True)
    cancelled_by_id = serializers.CharField(allow_null=True)
    cancellation_reason = serializers.CharField()
    created_at = UtcDateTimeField()
    updated_at = UtcDateTimeField()


class CourseEnvelopeSerializer(serializers.Serializer):
    data = CourseSerializer()


class CourseListEnvelopeSerializer(serializers.Serializer):
    data = CourseSerializer(many=True)
    meta = PaginationMetaSerializer()
    links = PaginationLinksSerializer()


class AvailabilitySerializer(serializers.Serializer):
    venue_id = serializers.CharField()
    start_at = UtcDateTimeField()
    end_at = UtcDateTimeField()
    is_available = serializers.BooleanField()


class AvailabilityEnvelopeSerializer(serializers.Serializer):
    data = AvailabilitySerializer()


_DATETIME = serializers.DateTimeField(default_timezone=timezone.utc)


def serialize_course(course) -> dict:
    return {
        "id": str(course.id),
        "coach_id": str(course.coach_id),
        "coach_name": course.coach_name,
        "member_id": str(course.member_id),
        "member_name": course.member_name,
        "venue_id": str(course.venue_id),
        "venue_name": course.venue_name,
        "starts_at": _DATETIME.to_representation(course.starts_at),
        "ends_at": _DATETIME.to_representation(course.ends_at),
        "schedule_status": course.schedule_status,
        "display_status": course.display_status,
        "cancelled_at": _DATETIME.to_representation(course.cancelled_at) if course.cancelled_at else None,
        "cancelled_by_id": str(course.cancelled_by_id) if course.cancelled_by_id else None,
        "cancellation_reason": course.cancellation_reason,
        "created_at": _DATETIME.to_representation(course.created_at),
        "updated_at": _DATETIME.to_representation(course.updated_at),
    }


def serialize_availability(item) -> dict:
    return {
        "venue_id": str(item.venue_id),
        "start_at": _DATETIME.to_representation(item.starts_at),
        "end_at": _DATETIME.to_representation(item.ends_at),
        "is_available": item.is_available,
    }
