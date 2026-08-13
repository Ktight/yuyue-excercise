from datetime import timezone

from rest_framework import serializers
from interfaces.api.schema import PaginationLinksSerializer, PaginationMetaSerializer, UtcDateTimeField


class TrainingPlanPutSerializer(serializers.Serializer):
    content = serializers.CharField(allow_blank=False, trim_whitespace=True)


class StrictStringField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        return super().to_internal_value(data)


class StrictIntegerField(serializers.IntegerField):
    def to_internal_value(self, data):
        if type(data) is not int:
            self.fail("invalid")
        return super().to_internal_value(data)


class TrainingRecordCreateSerializer(serializers.Serializer):
    action_teaching = StrictStringField(required=False, allow_blank=True, default="")
    exercise_rationale = StrictStringField(required=False, allow_blank=True, default="")
    diet_guidance = StrictStringField(required=False, allow_blank=True, default="")
    completion_notes = StrictStringField(required=False, allow_blank=True, default="")
    follow_up_advice = StrictStringField(required=False, allow_blank=True, default="")


class TrainingRecordPatchSerializer(serializers.Serializer):
    action_teaching = StrictStringField(required=False, allow_blank=True)
    exercise_rationale = StrictStringField(required=False, allow_blank=True)
    diet_guidance = StrictStringField(required=False, allow_blank=True)
    completion_notes = StrictStringField(required=False, allow_blank=True)
    follow_up_advice = StrictStringField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("至少提供一个修改字段。")
        return attrs


class MediaOrderSerializer(serializers.Serializer):
    media_ids = serializers.ListField(
        child=StrictIntegerField(min_value=1),
        allow_empty=True,
    )

    def validate_media_ids(self, value):
        if any(type(item) is not int for item in value):
            raise serializers.ValidationError("媒体 ID 必须是 canonical 正整数。")
        return value


class MediaUploadUnavailableSerializer(serializers.Serializer):
    file = serializers.FileField()


class TrainingPlanSerializer(serializers.Serializer):
    id = serializers.CharField(); member_id = serializers.CharField(); content = serializers.CharField()
    created_at = UtcDateTimeField(); updated_at = UtcDateTimeField()


class TrainingMediaSerializer(serializers.Serializer):
    id = serializers.CharField(); media_type = serializers.ChoiceField(choices=("image", "video"))
    access_url = serializers.URLField(); expires_at = UtcDateTimeField(); original_filename = serializers.CharField()
    file_size = serializers.IntegerField(); uploaded_by_id = serializers.CharField()
    uploaded_at = UtcDateTimeField(); updated_at = UtcDateTimeField()
    sort_order = serializers.IntegerField()


class TrainingRecordSerializer(serializers.Serializer):
    id = serializers.CharField(); course_id = serializers.CharField(); coach_id = serializers.CharField()
    coach_name = serializers.CharField(); member_id = serializers.CharField(); member_name = serializers.CharField()
    venue_id = serializers.CharField(); venue_name = serializers.CharField()
    starts_at = UtcDateTimeField(); ends_at = UtcDateTimeField()
    schedule_status = serializers.ChoiceField(choices=("scheduled", "cancelled"))
    display_status = serializers.ChoiceField(choices=("scheduled", "in_progress", "finished", "cancelled"))
    action_teaching = serializers.CharField(); exercise_rationale = serializers.CharField()
    diet_guidance = serializers.CharField(); completion_notes = serializers.CharField()
    follow_up_advice = serializers.CharField(); created_at = UtcDateTimeField(); updated_at = UtcDateTimeField()
    media = TrainingMediaSerializer(many=True)


def envelope(name, item):
    return type(name, (serializers.Serializer,), {"data": item()})


def list_envelope(name, item):
    return type(name, (serializers.Serializer,), {"data": item(many=True), "meta": PaginationMetaSerializer(), "links": PaginationLinksSerializer()})


TrainingPlanEnvelopeSerializer = envelope("TrainingPlanEnvelopeSerializer", TrainingPlanSerializer)
TrainingPlanListEnvelopeSerializer = list_envelope("TrainingPlanListEnvelopeSerializer", TrainingPlanSerializer)
TrainingRecordEnvelopeSerializer = envelope("TrainingRecordEnvelopeSerializer", TrainingRecordSerializer)
TrainingRecordListEnvelopeSerializer = list_envelope("TrainingRecordListEnvelopeSerializer", TrainingRecordSerializer)
TrainingMediaEnvelopeSerializer = envelope("TrainingMediaEnvelopeSerializer", TrainingMediaSerializer)
TrainingMediaListEnvelopeSerializer = list_envelope("TrainingMediaListEnvelopeSerializer", TrainingMediaSerializer)


class TrainingMediaOrderEnvelopeSerializer(serializers.Serializer):
    data = TrainingMediaSerializer(many=True)


class MediaKnownFailureBodySerializer(serializers.Serializer):
    code = serializers.ChoiceField(choices=("media_persistence_unavailable", "media_storage_unavailable"))
    message = serializers.CharField(); details = serializers.DictField(); request_id = serializers.CharField()


class MediaKnownFailureEnvelopeSerializer(serializers.Serializer):
    error = MediaKnownFailureBodySerializer()


class MediaTooLargeBodySerializer(serializers.Serializer):
    code = serializers.ChoiceField(choices=("media_file_too_large",))
    message = serializers.CharField(); details = serializers.DictField(); request_id = serializers.CharField()


class MediaTooLargeEnvelopeSerializer(serializers.Serializer):
    error = MediaTooLargeBodySerializer()


_DATETIME_FIELD = serializers.DateTimeField(default_timezone=timezone.utc)


def serialize_training_plan(plan) -> dict:
    return {
        "id": str(plan.id),
        "member_id": str(plan.member_id),
        "content": plan.content,
        "created_at": _DATETIME_FIELD.to_representation(plan.created_at),
        "updated_at": _DATETIME_FIELD.to_representation(plan.updated_at),
    }


def serialize_training_record_media(item) -> dict:
    return {
        "id": str(item.id),
        "media_type": item.media_type,
        "access_url": item.access_url,
        "expires_at": _DATETIME_FIELD.to_representation(item.expires_at),
        "original_filename": item.original_filename,
        "file_size": item.file_size,
        "uploaded_by_id": str(item.uploaded_by_id),
        "uploaded_at": _DATETIME_FIELD.to_representation(item.uploaded_at),
        "updated_at": _DATETIME_FIELD.to_representation(item.updated_at),
        "sort_order": item.sort_order,
    }


def serialize_training_record(record) -> dict:
    return {
        "id": str(record.id),
        "course_id": str(record.course_id),
        "coach_id": str(record.coach_id),
        "coach_name": record.coach_name,
        "member_id": str(record.member_id),
        "member_name": record.member_name,
        "venue_id": str(record.venue_id),
        "venue_name": record.venue_name,
        "starts_at": _DATETIME_FIELD.to_representation(record.starts_at),
        "ends_at": _DATETIME_FIELD.to_representation(record.ends_at),
        "schedule_status": record.schedule_status,
        "display_status": record.display_status,
        "action_teaching": record.action_teaching,
        "exercise_rationale": record.exercise_rationale,
        "diet_guidance": record.diet_guidance,
        "completion_notes": record.completion_notes,
        "follow_up_advice": record.follow_up_advice,
        "created_at": _DATETIME_FIELD.to_representation(record.created_at),
        "updated_at": _DATETIME_FIELD.to_representation(record.updated_at),
        "media": [serialize_training_record_media(item) for item in record.media],
    }
