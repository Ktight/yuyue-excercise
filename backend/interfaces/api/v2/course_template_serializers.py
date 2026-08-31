from rest_framework import serializers

from .pagination import PaginatedListSerializer

from apps.scheduling.models import CourseTemplate


class V2CourseTemplateWriteSerializer(serializers.Serializer):
    company_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    name = serializers.CharField(max_length=120, allow_blank=False)
    category = serializers.ChoiceField(choices=CourseTemplate.Category.choices)
    default_duration_minutes = serializers.IntegerField(min_value=1)
    default_capacity = serializers.IntegerField(min_value=1)
    difficulty = serializers.ChoiceField(choices=CourseTemplate.Difficulty.choices)
    description = serializers.CharField(allow_blank=True, default="")
    cover = serializers.CharField(max_length=1024, allow_blank=True, default="")
    count_cost = serializers.IntegerField(min_value=1)
    stored_value_cost = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=CourseTemplate.Status.choices, default=CourseTemplate.Status.ACTIVE)


class V2CourseTemplateSerializer(V2CourseTemplateWriteSerializer):
    id = serializers.CharField(read_only=True)
    company_id = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class V2CourseTemplateListSerializer(PaginatedListSerializer):
    results = V2CourseTemplateSerializer(many=True)


class V2CourseTemplateUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, allow_blank=False, required=False)
    category = serializers.ChoiceField(choices=CourseTemplate.Category.choices, required=False)
    default_duration_minutes = serializers.IntegerField(min_value=1, required=False)
    default_capacity = serializers.IntegerField(min_value=1, required=False)
    difficulty = serializers.ChoiceField(choices=CourseTemplate.Difficulty.choices, required=False)
    description = serializers.CharField(allow_blank=True, required=False)
    cover = serializers.CharField(max_length=1024, allow_blank=True, required=False)
    count_cost = serializers.IntegerField(min_value=1, required=False)
    stored_value_cost = serializers.IntegerField(min_value=1, required=False)
    status = serializers.ChoiceField(choices=CourseTemplate.Status.choices, required=False)


def serialize_course_template(template: CourseTemplate) -> dict:
    return {
        "id": str(template.id), "company_id": str(template.company_id), "name": template.name,
        "category": template.category, "default_duration_minutes": template.default_duration_minutes,
        "default_capacity": template.default_capacity, "difficulty": template.difficulty,
        "description": template.description, "cover": template.cover,
        "count_cost": template.count_cost, "stored_value_cost": template.stored_value_cost,
        "status": template.status,
        "created_at": template.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": template.updated_at.isoformat().replace("+00:00", "Z"),
    }
