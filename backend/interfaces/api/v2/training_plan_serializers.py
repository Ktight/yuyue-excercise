from rest_framework import serializers

from .pagination import PaginatedListSerializer
from drf_spectacular.utils import extend_schema_serializer

from apps.training.models import TrainingPlan


class TrainingPlanCreateSerializer(serializers.Serializer):
    student_id = serializers.IntegerField(min_value=1)
    title = serializers.CharField(max_length=200, trim_whitespace=True, allow_blank=False)
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    target_frequency_per_week = serializers.IntegerField(min_value=1)
    goal_description = serializers.CharField(trim_whitespace=True, allow_blank=False)
    focus_tags = serializers.ListField(
        child=serializers.CharField(trim_whitespace=True, allow_blank=False), required=False, default=list,
    )


class TrainingPlanUpdateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, trim_whitespace=True, allow_blank=False, required=False)
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    target_frequency_per_week = serializers.IntegerField(min_value=1, required=False)
    goal_description = serializers.CharField(trim_whitespace=True, allow_blank=False, required=False)
    focus_tags = serializers.ListField(
        child=serializers.CharField(trim_whitespace=True, allow_blank=False), required=False,
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("至少提供一个修改字段。")
        return attrs


class LinkedClassRecordSummarySerializer(serializers.Serializer):
    id = serializers.CharField()
    class_date = serializers.DateField()
    theme = serializers.CharField()
    session_number = serializers.IntegerField()
    completion_rating = serializers.IntegerField(allow_null=True)
    status = serializers.CharField()


class LinkedClassRecordPageSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    limit = serializers.IntegerField()
    offset = serializers.IntegerField()
    results = LinkedClassRecordSummarySerializer(many=True)


class TrainingPlanProgressSerializer(serializers.Serializer):
    target_sessions = serializers.IntegerField()
    completed_sessions = serializers.IntegerField()
    progress_percentage = serializers.FloatField()
    average_rating = serializers.FloatField(allow_null=True)
    rating_trend = serializers.JSONField()


@extend_schema_serializer(component_name="V2TrainingPlan")
class TrainingPlanSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    student_id = serializers.CharField()
    student_name = serializers.CharField()
    trainer_id = serializers.CharField()
    trainer_name = serializers.CharField()
    title = serializers.CharField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    target_frequency_per_week = serializers.IntegerField()
    goal_description = serializers.CharField()
    focus_tags = serializers.ListField(child=serializers.CharField())
    next_session_number = serializers.IntegerField()
    status = serializers.ChoiceField(choices=TrainingPlan.Status.choices)
    progress = TrainingPlanProgressSerializer()
    linked_records = LinkedClassRecordPageSerializer(required=False)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class TrainingPlanListSerializer(PaginatedListSerializer):
    results = TrainingPlanSerializer(many=True)
