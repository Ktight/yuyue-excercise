from rest_framework import serializers

from core.constants import AttendanceStatus

from .models import Attendance


class AttendanceListQuerySerializer(serializers.Serializer):
    company_id = serializers.IntegerField(required=False, min_value=1)
    schedule_id = serializers.IntegerField(required=False, min_value=1)
    schedule = serializers.IntegerField(required=False, min_value=1)

    def validate(self, attrs):
        if (
            attrs.get('schedule_id')
            and attrs.get('schedule')
            and attrs['schedule_id'] != attrs['schedule']
        ):
            raise serializers.ValidationError(
                {'schedule': ['不能与 schedule_id 冲突。']}
            )
        return attrs


class AttendanceStatsQuerySerializer(serializers.Serializer):
    student_id = serializers.IntegerField(required=False, min_value=1)
    schedule_id = serializers.IntegerField(required=False, min_value=1)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                {
                    'non_field_errors': [
                        '必须提供 student_id 或 schedule_id。'
                    ]
                }
            )
        return attrs


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.name', read_only=True)
    schedule_name = serializers.SerializerMethodField()
    checked_by_name = serializers.CharField(
        source='checked_by.name',
        read_only=True,
        allow_null=True,
    )
    confirmed_by_name = serializers.CharField(
        source='confirmed_by.name',
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Attendance
        fields = [
            'id',
            'company',
            'booking',
            'schedule',
            'student',
            'student_name',
            'schedule_name',
            'check_in_time',
            'status',
            'checked_by',
            'checked_by_name',
            'confirmed_at',
            'confirmed_by',
            'confirmed_by_name',
            'confirmation_note',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    @staticmethod
    def get_schedule_name(instance):
        return str(instance.schedule)


class AttendanceConfirmationSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=(
            AttendanceStatus.PRESENT,
            AttendanceStatus.LATE,
            AttendanceStatus.LEAVE,
            AttendanceStatus.ABSENT,
        )
    )
    note = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        trim_whitespace=True,
    )

    def validate(self, attrs):
        if (
            attrs['status'] in {AttendanceStatus.LEAVE, AttendanceStatus.ABSENT}
            and not attrs.get('note', '').strip()
        ):
            raise serializers.ValidationError(
                {'note': ['确认请假或缺勤时必须填写原因。']}
            )
        return attrs
