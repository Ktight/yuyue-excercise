from rest_framework import serializers

from .pagination import PaginatedListSerializer
from drf_spectacular.utils import extend_schema_serializer

from apps.feedback.models import StageReport, StudentFeedback


class StudentFeedbackCreateSerializer(serializers.Serializer):
    class_record_id = serializers.IntegerField(min_value=1)
    feeling = serializers.ChoiceField(choices=StudentFeedback.Feeling.choices)
    improvement_note = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    comment = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    photos = serializers.ListField(
        child=serializers.CharField(trim_whitespace=True, allow_blank=False),
        required=False,
        default=list,
        max_length=9,
    )


class StudentFeedbackUpdateSerializer(serializers.Serializer):
    feeling = serializers.ChoiceField(choices=StudentFeedback.Feeling.choices, required=False)
    improvement_note = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    comment = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    photos = serializers.ListField(
        child=serializers.CharField(trim_whitespace=True, allow_blank=False),
        required=False,
        max_length=9,
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("至少提供一个修改字段。")
        return attrs


@extend_schema_serializer(component_name="V2StudentFeedback")
class StudentFeedbackSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    class_record_id = serializers.CharField()
    class_record = serializers.JSONField()
    student_id = serializers.CharField()
    student = serializers.JSONField()
    feeling = serializers.ChoiceField(choices=StudentFeedback.Feeling.choices)
    improvement_note = serializers.CharField()
    comment = serializers.CharField()
    photos = serializers.ListField(child=serializers.CharField())
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class StudentFeedbackListSerializer(PaginatedListSerializer):
    results = StudentFeedbackSerializer(many=True)


class StageReportCreateSerializer(serializers.Serializer):
    student_id = serializers.IntegerField(min_value=1)
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    trainer_comment = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    next_stage_advice = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)


class StageReportUpdateSerializer(serializers.Serializer):
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    trainer_comment = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)
    next_stage_advice = serializers.CharField(required=False, allow_blank=True, trim_whitespace=True)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("至少提供一个修改字段。")
        return attrs


class StageReportPreviewQuerySerializer(serializers.Serializer):
    student_id = serializers.IntegerField(min_value=1)
    start_date = serializers.DateField()
    end_date = serializers.DateField()


class StageReportSnapshotSerializer(serializers.Serializer):
    schema_version = serializers.IntegerField()
    generated_at = serializers.DateTimeField()
    period = serializers.JSONField()
    total_sessions = serializers.IntegerField()
    attendance = serializers.JSONField()
    rating_trend = serializers.JSONField()
    assessment_comparison = serializers.JSONField()
    feedback_distribution = serializers.JSONField()
    trainer_comment_summary = serializers.JSONField()
    student_feedback_summary = serializers.JSONField()


@extend_schema_serializer(component_name="V2StageReport")
class StageReportSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    student_id = serializers.CharField()
    student = serializers.JSONField()
    generated_by_id = serializers.CharField()
    generated_by = serializers.JSONField()
    version = serializers.IntegerField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    snapshot = StageReportSnapshotSerializer()
    trainer_comment = serializers.CharField()
    next_stage_advice = serializers.CharField()
    status = serializers.ChoiceField(choices=StageReport.Status.choices)
    published_at = serializers.DateTimeField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class StageReportListSerializer(PaginatedListSerializer):
    results = StageReportSerializer(many=True)
