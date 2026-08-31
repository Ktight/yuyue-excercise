from rest_framework import serializers

from .pagination import PaginatedListSerializer

from apps.training.models import ClassRecord, ClassTemplate
from application.queries.v2_training_plans import calculate_plan_progress


class ClassRecordWriteSerializer(serializers.Serializer):
    attendance_id = serializers.IntegerField(min_value=1)
    plan_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    source_template_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    theme = serializers.CharField(max_length=200, trim_whitespace=True, allow_blank=False)
    pose_sequence = serializers.JSONField(required=False)
    trainer_notes = serializers.CharField(required=False, allow_blank=True)
    homework = serializers.CharField(required=False, allow_blank=True)
    completion_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    improvement_tags = serializers.ListField(child=serializers.CharField(trim_whitespace=True, allow_blank=False), required=False)
    next_focus = serializers.CharField(max_length=500, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=ClassRecord.Status.choices, required=False)


class ClassRecordUpdateSerializer(serializers.Serializer):
    plan_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    theme = serializers.CharField(max_length=200, trim_whitespace=True, allow_blank=False, required=False)
    pose_sequence = serializers.JSONField(required=False)
    trainer_notes = serializers.CharField(required=False, allow_blank=True)
    homework = serializers.CharField(required=False, allow_blank=True)
    completion_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, allow_null=True)
    improvement_tags = serializers.ListField(child=serializers.CharField(trim_whitespace=True, allow_blank=False), required=False)
    next_focus = serializers.CharField(max_length=500, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=ClassRecord.Status.choices, required=False)


class BatchClassRecordSerializer(serializers.Serializer):
    schedule_id = serializers.IntegerField(min_value=1)
    common_data = serializers.DictField()
    student_overrides = serializers.DictField(required=False, default=dict)


class ClassMediaSerializer(serializers.Serializer):
    id = serializers.CharField()
    media_type = serializers.CharField()
    original_filename = serializers.CharField()
    file_size = serializers.IntegerField()
    caption = serializers.CharField()
    annotations = serializers.JSONField(allow_null=True)
    sort_order = serializers.IntegerField()
    storage_state = serializers.CharField()
    access_url = serializers.CharField(allow_null=True, required=False)
    thumbnail_access_url = serializers.CharField(allow_null=True, required=False)
    expires_at = serializers.DateTimeField(allow_null=True, required=False)


class ClassMediaUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class ClassMediaUpdateSerializer(serializers.Serializer):
    caption = serializers.CharField(max_length=500, allow_blank=True, required=False)
    annotations = serializers.JSONField(allow_null=True, required=False)
    sort_order = serializers.IntegerField(min_value=0, required=False)


class ClassRecordSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    attendance_id = serializers.CharField()
    attendance_status = serializers.CharField()
    schedule_id = serializers.CharField()
    student_id = serializers.CharField()
    student_name = serializers.CharField()
    trainer_id = serializers.CharField()
    trainer_name = serializers.CharField()
    store_id = serializers.CharField()
    store_name = serializers.CharField()
    plan_id = serializers.CharField(allow_null=True)
    plan = serializers.JSONField(allow_null=True)
    source_template_id = serializers.CharField(allow_null=True)
    class_date = serializers.DateField()
    theme = serializers.CharField()
    session_number = serializers.IntegerField(allow_null=True)
    pose_sequence = serializers.JSONField()
    trainer_notes = serializers.CharField()
    homework = serializers.CharField()
    completion_rating = serializers.IntegerField(allow_null=True)
    improvement_tags = serializers.ListField(child=serializers.CharField())
    next_focus = serializers.CharField()
    status = serializers.CharField()
    media = ClassMediaSerializer(many=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class ClassRecordListSerializer(PaginatedListSerializer):
    results = ClassRecordSerializer(many=True)


class ClassTemplateWriteSerializer(serializers.Serializer):
    company_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    name = serializers.CharField(max_length=120, trim_whitespace=True, allow_blank=False)
    scope = serializers.ChoiceField(choices=ClassTemplate.Scope.choices)
    course_template_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    pose_sequence = serializers.JSONField()
    notes_template = serializers.CharField(required=False, allow_blank=True, default="")


class ClassTemplateUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, trim_whitespace=True, allow_blank=False, required=False)
    course_template_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    pose_sequence = serializers.JSONField(required=False)
    notes_template = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=ClassTemplate.Status.choices, required=False)


class ClassTemplateSerializer(serializers.Serializer):
    id = serializers.CharField()
    company_id = serializers.CharField()
    creator_id = serializers.CharField()
    creator_name = serializers.CharField()
    name = serializers.CharField()
    scope = serializers.CharField()
    course_template_id = serializers.CharField(allow_null=True)
    course_template_name = serializers.CharField(allow_null=True)
    pose_sequence = serializers.JSONField()
    notes_template = serializers.CharField()
    status = serializers.CharField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class ClassTemplateListSerializer(PaginatedListSerializer):
    results = ClassTemplateSerializer(many=True)


def serialize_media(item) -> dict:
    return {
        "id": str(item.id), "media_type": item.media_type,
        "original_filename": item.original_filename, "file_size": item.file_size,
        "caption": item.caption, "annotations": item.annotations,
        "sort_order": item.sort_order, "storage_state": item.storage_state,
    }


def serialize_class_record(record, *, plan_progress=None) -> dict:
    plan = None
    if record.plan_id:
        progress = plan_progress if plan_progress is not None else calculate_plan_progress(record.plan)
        plan = {
            "id": str(record.plan_id),
            "title": record.plan.title,
            "progress_percentage": progress["progress_percentage"],
        }
    return {
        "id": str(record.id), "company_id": str(record.company_id),
        "attendance_id": str(record.attendance_id), "attendance_status": record.attendance.status,
        "schedule_id": str(record.schedule_id), "student_id": str(record.student_id),
        "student_name": record.student.account.name, "trainer_id": str(record.trainer_id),
        "trainer_name": record.trainer.name, "store_id": str(record.store_id),
        "store_name": record.store.name, "plan_id": str(record.plan_id) if record.plan_id else None,
        "plan": plan,
        "source_template_id": str(record.source_template_id) if record.source_template_id else None,
        "class_date": record.class_date.isoformat(), "theme": record.theme,
        "session_number": record.session_number, "pose_sequence": record.pose_sequence,
        "trainer_notes": record.trainer_notes, "homework": record.homework,
        "completion_rating": record.completion_rating, "improvement_tags": record.improvement_tags,
        "next_focus": record.next_focus, "status": record.status,
        "media": [serialize_media(item) for item in record.media.all()],
        "created_at": record.created_at.isoformat(), "updated_at": record.updated_at.isoformat(),
    }


def serialize_class_template(template) -> dict:
    return {
        "id": str(template.id), "company_id": str(template.company_id),
        "creator_id": str(template.creator_id), "creator_name": template.creator.name,
        "name": template.name, "scope": template.scope,
        "course_template_id": str(template.course_template_id) if template.course_template_id else None,
        "course_template_name": template.course_template.name if template.course_template_id else None,
        "pose_sequence": template.pose_sequence, "notes_template": template.notes_template,
        "status": template.status, "created_at": template.created_at.isoformat(),
        "updated_at": template.updated_at.isoformat(),
    }
