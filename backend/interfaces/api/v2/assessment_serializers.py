from rest_framework import serializers

from .pagination import PaginatedListSerializer


class V2AssessmentWriteSerializer(serializers.Serializer):
    assess_date = serializers.DateField()
    height = serializers.FloatField(min_value=0.01, required=False, allow_null=True, default=None)
    weight = serializers.FloatField(min_value=0.01, required=False, allow_null=True, default=None)
    posture_spine = serializers.CharField(max_length=100, allow_blank=True, default="")
    posture_pelvis = serializers.CharField(max_length=100, allow_blank=True, default="")
    posture_shoulder = serializers.CharField(max_length=100, allow_blank=True, default="")
    flexibility_score = serializers.IntegerField(min_value=1, max_value=10, required=False, allow_null=True, default=None)
    core_strength_score = serializers.IntegerField(min_value=1, max_value=10, required=False, allow_null=True, default=None)
    photos = serializers.ListField(child=serializers.CharField(max_length=1024), max_length=9, default=list)
    notes = serializers.CharField(allow_blank=True, default="")


class V2AssessmentSerializer(V2AssessmentWriteSerializer):
    id = serializers.CharField(read_only=True)
    student_id = serializers.CharField(read_only=True)
    company_id = serializers.CharField(read_only=True)
    recorder = serializers.DictField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class V2AssessmentListSerializer(PaginatedListSerializer):
    results = V2AssessmentSerializer(many=True)


def serialize_assessment(item) -> dict:
    return {
        "id": str(item.id), "company_id": str(item.company_id), "student_id": str(item.student_id),
        "recorder": {"id": str(item.recorder_id), "name": item.recorder.name},
        "assess_date": item.assess_date.isoformat(),
        "height": item.height, "weight": item.weight, "posture_spine": item.posture_spine,
        "posture_pelvis": item.posture_pelvis, "posture_shoulder": item.posture_shoulder,
        "flexibility_score": item.flexibility_score, "core_strength_score": item.core_strength_score,
        "photos": item.photos, "notes": item.notes,
        "created_at": item.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": item.updated_at.isoformat().replace("+00:00", "Z"),
    }
