from rest_framework import serializers

from .pagination import PaginatedListSerializer

from apps.analytics.models import AlertReceipt


class DashboardQuerySerializer(serializers.Serializer):
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)


class PeriodSerializer(serializers.Serializer):
    start_date = serializers.DateField()
    end_date = serializers.DateField()


class AttendanceMetricSerializer(serializers.Serializer):
    present = serializers.IntegerField(min_value=0)
    late = serializers.IntegerField(min_value=0)
    absent = serializers.IntegerField(min_value=0)
    leave = serializers.IntegerField(min_value=0)
    total = serializers.IntegerField(min_value=0)
    attendance_rate = serializers.FloatField(allow_null=True, min_value=0, max_value=100)


class ManagementSummarySerializer(serializers.Serializer):
    student_total = serializers.IntegerField(min_value=0)
    active_student_count = serializers.IntegerField(min_value=0)
    new_student_count = serializers.IntegerField(min_value=0)
    course_count = serializers.IntegerField(min_value=0)
    booking_count = serializers.IntegerField(min_value=0)
    attendance = AttendanceMetricSerializer()


class MonthCountSerializer(serializers.Serializer):
    month = serializers.RegexField(r"^\d{4}-\d{2}$")
    count = serializers.IntegerField(min_value=0)


class StoreMetricSerializer(serializers.Serializer):
    store_id = serializers.CharField()
    company_id = serializers.CharField()
    name = serializers.CharField()
    course_count = serializers.IntegerField(min_value=0)
    booking_count = serializers.IntegerField(min_value=0)
    attendance_rate = serializers.FloatField(allow_null=True, min_value=0, max_value=100)
    occupied_minutes = serializers.IntegerField(min_value=0)
    available_room_minutes = serializers.IntegerField(min_value=0)
    utilization_rate = serializers.FloatField(allow_null=True, min_value=0)


class TrainerRankingSerializer(serializers.Serializer):
    trainer_id = serializers.CharField()
    name = serializers.CharField()
    course_count = serializers.IntegerField(min_value=0)
    service_student_count = serializers.IntegerField(min_value=0)
    average_rating = serializers.FloatField(allow_null=True, min_value=1, max_value=5)


class MembershipConsumptionSerializer(serializers.Serializer):
    count_units = serializers.IntegerField()
    stored_value_cents = serializers.IntegerField()


class ManagementDashboardSerializer(serializers.Serializer):
    kind = serializers.CharField()
    role = serializers.CharField()
    scope = serializers.JSONField()
    period = PeriodSerializer()
    summary = ManagementSummarySerializer()
    new_students_by_month = MonthCountSerializer(many=True)
    stores = StoreMetricSerializer(many=True)
    trainer_ranking = TrainerRankingSerializer(many=True)
    membership_consumption = MembershipConsumptionSerializer()


class RatingPointSerializer(serializers.Serializer):
    week_start = serializers.DateField()
    average_rating = serializers.FloatField(min_value=1, max_value=5)


class StudentAttendanceRowSerializer(serializers.Serializer):
    student_id = serializers.CharField()
    name = serializers.CharField()
    attendance_rate = serializers.FloatField(allow_null=True, min_value=0, max_value=100)
    attendance_total = serializers.IntegerField(min_value=0)


class TodayCourseSerializer(serializers.Serializer):
    schedule_id = serializers.CharField()
    name = serializers.CharField()
    store_id = serializers.CharField()
    store_name = serializers.CharField()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    status = serializers.CharField()


class RecentRecordSerializer(serializers.Serializer):
    record_id = serializers.CharField()
    student_id = serializers.CharField()
    student_name = serializers.CharField()
    class_date = serializers.DateField()
    theme = serializers.CharField()
    completion_rating = serializers.IntegerField(allow_null=True, min_value=1, max_value=5)


class TrainerSummarySerializer(serializers.Serializer):
    course_count = serializers.IntegerField(min_value=0)
    service_student_count = serializers.IntegerField(min_value=0)
    average_rating = serializers.FloatField(allow_null=True, min_value=1, max_value=5)
    responsible_student_count = serializers.IntegerField(min_value=0)


class TrainerDashboardSerializer(serializers.Serializer):
    kind = serializers.CharField()
    role = serializers.CharField()
    scope = serializers.JSONField()
    period = PeriodSerializer()
    summary = TrainerSummarySerializer()
    rating_trend = RatingPointSerializer(many=True)
    student_attendance = StudentAttendanceRowSerializer(many=True)
    today_courses = TodayCourseSerializer(many=True)
    recent_records = RecentRecordSerializer(many=True)


class StudentSummarySerializer(serializers.Serializer):
    completed_record_count = serializers.IntegerField(min_value=0)
    average_rating = serializers.FloatField(allow_null=True, min_value=1, max_value=5)
    attendance = AttendanceMetricSerializer()


class StudentDashboardSerializer(serializers.Serializer):
    kind = serializers.CharField()
    role = serializers.CharField()
    scope = serializers.JSONField()
    period = PeriodSerializer()
    summary = StudentSummarySerializer()
    rating_trend = RatingPointSerializer(many=True)
    next_booking = serializers.JSONField(allow_null=True)
    active_plan = serializers.JSONField(allow_null=True)


class AlertSubjectSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=["student", "training_plan", "class_record"])
    id = serializers.CharField()


class AlertSerializer(serializers.Serializer):
    key = serializers.CharField(max_length=255)
    type = serializers.ChoiceField(choices=[
        "membership_expiring", "student_inactive", "plan_expiring", "class_record_draft",
    ])
    severity = serializers.ChoiceField(choices=["warning", "danger", "info"])
    subject = AlertSubjectSerializer()
    trigger_window = serializers.CharField()
    message = serializers.CharField()
    link = serializers.CharField()
    disposition = serializers.ChoiceField(choices=["unread", "read"])


class AlertListSerializer(PaginatedListSerializer):
    results = AlertSerializer(many=True)
    unread_count = serializers.IntegerField(min_value=0)


class AlertReceiptSerializer(serializers.Serializer):
    alert_key = serializers.CharField(max_length=255)
    status = serializers.ChoiceField(choices=AlertReceipt.Status.choices)
    disposed_at = serializers.DateTimeField()


class AlertReadAllSerializer(AlertListSerializer):
    updated_count = serializers.IntegerField(min_value=0)
