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
    title = StrictStringField(required=False, default="私教课程", max_length=120, allow_blank=False)
    description = StrictStringField(required=False, default="", allow_blank=True, max_length=4000)
    practice_reminder = StrictStringField(required=False, default="", allow_blank=True, max_length=4000)
    coach_id = CanonicalIDField()
    member_id = CanonicalIDField()
    member_ids = serializers.ListField(child=CanonicalIDField(), required=False, allow_empty=False, max_length=50)
    venue_id = CanonicalIDField()
    starts_at = AwareDateTimeField()
    ends_at = AwareDateTimeField()


class CoursePatchSerializer(serializers.Serializer):
    title = StrictStringField(required=False, max_length=120, allow_blank=False)
    description = StrictStringField(required=False, allow_blank=True, max_length=4000)
    practice_reminder = StrictStringField(required=False, allow_blank=True, max_length=4000)
    coach_id = CanonicalIDField(required=False)
    member_id = CanonicalIDField(required=False)
    member_ids = serializers.ListField(child=CanonicalIDField(), required=False, allow_empty=False, max_length=50)
    venue_id = CanonicalIDField(required=False)
    starts_at = AwareDateTimeField(required=False)
    ends_at = AwareDateTimeField(required=False)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("至少提供一个修改字段。")
        return attrs


class CourseCancellationSerializer(serializers.Serializer):
    cancellation_reason = StrictStringField(required=False, allow_blank=True, default="")


class CourseMediaUploadSerializer(serializers.Serializer):
    file = serializers.FileField(allow_empty_file=False)


class AvailabilityQuerySerializer(serializers.Serializer):
    start_at = AwareDateTimeField()
    end_at = AwareDateTimeField()


class CourseSerializer(serializers.Serializer):
    id = serializers.CharField()
    coach_id = serializers.CharField()
    coach_name = serializers.CharField()
    member_id = serializers.CharField()
    member_name = serializers.CharField()
    member_ids = serializers.ListField(child=serializers.CharField())
    member_names = serializers.ListField(child=serializers.CharField())
    venue_id = serializers.CharField()
    venue_name = serializers.CharField()
    title = serializers.CharField()
    description = serializers.CharField()
    practice_reminder = serializers.CharField()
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


class CourseMediaSerializer(serializers.Serializer):
    id = serializers.CharField()
    course_id = serializers.CharField()
    media_type = serializers.ChoiceField(choices=("image", "video"))
    access_url = serializers.URLField()
    expires_at = UtcDateTimeField()
    original_filename = serializers.CharField()
    file_size = serializers.IntegerField()
    uploaded_by_id = serializers.CharField()
    sort_order = serializers.IntegerField()
    created_at = UtcDateTimeField()
    updated_at = UtcDateTimeField()


class CourseMediaEnvelopeSerializer(serializers.Serializer):
    data = CourseMediaSerializer()


class CourseMediaListEnvelopeSerializer(serializers.Serializer):
    data = CourseMediaSerializer(many=True)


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
        "member_ids": [str(value) for value in course.member_ids],
        "member_names": list(course.member_names),
        "venue_id": str(course.venue_id),
        "venue_name": course.venue_name,
        "title": course.title,
        "description": course.description,
        "practice_reminder": course.practice_reminder,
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


def serialize_course_media(item) -> dict:
    return {
        "id": str(item.id),
        "course_id": str(item.course_id),
        "media_type": item.media_type,
        "access_url": item.access_url,
        "expires_at": _DATETIME.to_representation(item.expires_at),
        "original_filename": item.original_filename,
        "file_size": item.file_size,
        "uploaded_by_id": str(item.uploaded_by_id),
        "sort_order": item.sort_order,
        "created_at": _DATETIME.to_representation(item.created_at),
        "updated_at": _DATETIME.to_representation(item.updated_at),
    }
