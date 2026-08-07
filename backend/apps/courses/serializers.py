from rest_framework import serializers

from apps.companies.models import Company
from core.constants import CourseCategory, CourseDifficulty, UserRole
from core.serializers import RejectUnknownFieldsMixin
from core.tenant_integrity import TenantIntegrityError, assert_same_company

from .models import CourseBooking, CourseSchedule, CourseTemplate
from .schedule_conflicts import assert_schedule_slot_available


def _company_validation_error(exc):
    return serializers.ValidationError(
        getattr(exc, 'errors', None) or {'company': [str(exc.detail)]}
    )


class CourseTemplateSerializer(
    RejectUnknownFieldsMixin,
    serializers.ModelSerializer,
):
    class Meta:
        model = CourseTemplate
        fields = [
            'id',
            'company',
            'name',
            'category',
            'duration_minutes',
            'max_capacity',
            'difficulty',
            'description',
            'cover_image',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['company', 'cover_image', 'created_at', 'updated_at']

    def validate(self, attrs):
        instance = self.instance
        category = attrs.get('category', getattr(instance, 'category', None))
        capacity = attrs.get(
            'max_capacity',
            getattr(instance, 'max_capacity', 1),
        )
        if category == CourseCategory.PRIVATE and capacity != 1:
            raise serializers.ValidationError(
                {'max_capacity': ['私教课最大容量必须为 1。']}
            )

        request = self.context.get('request')
        selected_company = attrs.get('company')
        company_id = (
            selected_company.id
            if selected_company is not None
            else (
                instance.company_id
                if instance is not None
                else getattr(
                    getattr(request, 'user', None),
                    'company_id',
                    None,
                )
            )
        )
        name = attrs.get('name', getattr(instance, 'name', None))
        if company_id and name:
            queryset = CourseTemplate.objects.filter(
                company_id=company_id,
                name=name,
            )
            if instance is not None:
                queryset = queryset.exclude(pk=instance.pk)
            if queryset.exists():
                raise serializers.ValidationError(
                    {'name': ['同一公司内的课程模板名称不能重复。']}
                )
        return attrs


class CourseTemplateCreateSerializer(CourseTemplateSerializer):
    company_id = serializers.PrimaryKeyRelatedField(
        source='company',
        queryset=Company.objects.all(),
        required=False,
        write_only=True,
    )

    class Meta(CourseTemplateSerializer.Meta):
        fields = CourseTemplateSerializer.Meta.fields + ['company_id']
        # The base model uniqueness rule is enforced explicitly in
        # CourseTemplateSerializer.validate().  Keeping DRF's generated
        # UniqueTogetherValidator here would make the write-only company_id
        # field required before company-admin requests can derive their
        # company from the authenticated user.
        validators = []

    def validate(self, attrs):
        request_user = self.context['request'].user
        selected_company = attrs.get('company')
        if request_user.role == UserRole.SUPER_ADMIN:
            if selected_company is None:
                raise serializers.ValidationError(
                    {
                        'company_id': [
                            '超级管理员创建课程模板时必须指定公司。'
                        ]
                    }
                )
        else:
            if request_user.company_id is None:
                raise serializers.ValidationError(
                    {'company_id': ['当前操作者未关联公司。']}
                )
            if (
                selected_company is not None
                and selected_company.id != request_user.company_id
            ):
                raise serializers.ValidationError(
                    {'company_id': ['不能为其他公司创建课程模板。']}
                )
            attrs['company'] = request_user.company
        return super().validate(attrs)


class CourseScheduleSerializer(
    RejectUnknownFieldsMixin,
    serializers.ModelSerializer,
):
    bookings_count = serializers.IntegerField(read_only=True, default=0)
    remaining_capacity = serializers.SerializerMethodField()
    course_template_name = serializers.CharField(
        source='course_template.name',
        read_only=True,
    )
    trainer_name = serializers.CharField(source='trainer.name', read_only=True)
    room_name = serializers.CharField(source='room.name', read_only=True)

    class Meta:
        model = CourseSchedule
        fields = [
            'id',
            'company',
            'store',
            'room',
            'course_template',
            'trainer',
            'course_date',
            'start_time',
            'end_time',
            'capacity',
            'booking_deadline',
            'schedule_mode',
            'recurring_rule',
            'status',
            'created_at',
            'updated_at',
            'bookings_count',
            'remaining_capacity',
            'course_template_name',
            'trainer_name',
            'room_name',
        ]
        read_only_fields = [
            'company',
            'created_at',
            'updated_at',
            'bookings_count',
            'remaining_capacity',
            'course_template_name',
            'trainer_name',
            'room_name',
        ]

    @staticmethod
    def get_remaining_capacity(instance):
        bookings_count = getattr(instance, 'bookings_count', 0)
        return max(instance.capacity - bookings_count, 0)

    def validate(self, attrs):
        instance = self.instance
        if instance is None:
            return attrs

        store = attrs.get('store', instance.store)
        room = attrs.get('room', instance.room)
        course_template = attrs.get(
            'course_template',
            instance.course_template,
        )
        trainer = attrs.get('trainer', instance.trainer)
        start_time = attrs.get('start_time', instance.start_time)
        end_time = attrs.get('end_time', instance.end_time)

        if start_time >= end_time:
            raise serializers.ValidationError(
                {'end_time': ['结束时间必须晚于开始时间。']}
            )
        if room.store_id != store.id:
            raise serializers.ValidationError(
                {'room': ['教室必须属于所选门店。']}
            )
        try:
            assert_same_company(
                instance.company_id,
                store=store,
                room=room,
                course_template=course_template,
                trainer=trainer,
            )
        except TenantIntegrityError as exc:
            raise _company_validation_error(exc) from exc
        if trainer.role != UserRole.TRAINER:
            raise serializers.ValidationError(
                {'trainer': ['排课教练必须具有训练师角色。']}
            )
        if 'capacity' in attrs:
            booked_count = instance.bookings.filter(status='booked').count()
            if attrs['capacity'] < booked_count:
                raise serializers.ValidationError(
                    {
                        'capacity': [
                            '容量不能小于当前有效预约人数。'
                        ]
                    }
                )

        effective_status = attrs.get('status', instance.status)
        if effective_status == 'published':
            assert_schedule_slot_available(
                room=room,
                trainer=trainer,
                course_date=attrs.get('course_date', instance.course_date),
                start_time=start_time,
                end_time=end_time,
                exclude_id=instance.pk,
            )

        return attrs


class CourseScheduleCreateSerializer(
    RejectUnknownFieldsMixin,
    serializers.ModelSerializer,
):
    end_date = serializers.DateField(write_only=True, required=False)

    class Meta:
        model = CourseSchedule
        validators = []
        fields = [
            'store',
            'room',
            'course_template',
            'trainer',
            'course_date',
            'start_time',
            'end_time',
            'capacity',
            'booking_deadline',
            'schedule_mode',
            'recurring_rule',
            'end_date',
            'status',
        ]

    def validate(self, attrs):
        if attrs['start_time'] >= attrs['end_time']:
            raise serializers.ValidationError(
                {'end_time': ['结束时间必须晚于开始时间。']}
            )

        request = self.context.get('request')
        request_user = getattr(request, 'user', None)
        company_id = attrs['course_template'].company_id
        try:
            assert_same_company(
                company_id,
                store=attrs['store'],
                room=attrs['room'],
                course_template=attrs['course_template'],
                trainer=attrs['trainer'],
            )
        except TenantIntegrityError as exc:
            raise _company_validation_error(exc) from exc
        if (
            request_user is not None
            and request_user.role != UserRole.SUPER_ADMIN
            and request_user.company_id != company_id
        ):
            raise serializers.ValidationError(
                {'company': ['不能为其他公司创建排课。']}
            )
        if attrs['room'].store_id != attrs['store'].id:
            raise serializers.ValidationError(
                {'room': ['教室必须属于所选门店。']}
            )

        if attrs['trainer'].role != UserRole.TRAINER:
            raise serializers.ValidationError(
                {'trainer': ['排课教练必须具有训练师角色。']}
            )

        if attrs.get('schedule_mode') == 'recurring':
            rule = attrs.get('recurring_rule')
            if not isinstance(rule, dict):
                raise serializers.ValidationError(
                    {'recurring_rule': ['周期排课必须提供重复规则。']}
                )
            weekdays = rule.get('weekdays')
            weeks = rule.get('weeks')
            if (
                not isinstance(weekdays, list)
                or not weekdays
                or any(type(day) is not int or day < 1 or day > 7 for day in weekdays)
            ):
                raise serializers.ValidationError(
                    {'recurring_rule': ['weekdays 必须是 1 至 7 的非空整数列表。']}
                )
            if type(weeks) is not int or weeks < 1 or weeks > 52:
                raise serializers.ValidationError(
                    {'recurring_rule': ['weeks 必须是 1 至 52 的整数。']}
                )
            end_date = attrs.get('end_date')
            if end_date is not None and end_date < attrs['course_date']:
                raise serializers.ValidationError(
                    {'end_date': ['截止日期不能早于起始日期。']}
                )
        elif attrs.get('recurring_rule') is not None or attrs.get('end_date') is not None:
            raise serializers.ValidationError(
                {'recurring_rule': ['单次排课不能提供周期规则。']}
            )

        if attrs.get('status', 'published') == 'published':
            assert_schedule_slot_available(
                room=attrs['room'],
                trainer=attrs['trainer'],
                course_date=attrs['course_date'],
                start_time=attrs['start_time'],
                end_time=attrs['end_time'],
            )

        return attrs


class CourseScheduleQuerySerializer(serializers.Serializer):
    company_id = serializers.IntegerField(
        required=False,
        min_value=1,
    )
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    store_id = serializers.IntegerField(required=False, min_value=1)
    trainer_id = serializers.IntegerField(required=False, min_value=1)
    status = serializers.ChoiceField(
        required=False,
        choices=CourseSchedule.STATUS_CHOICES,
    )
    course_type = serializers.ChoiceField(
        required=False,
        choices=CourseCategory.CHOICES,
    )
    difficulty = serializers.ChoiceField(
        required=False,
        choices=CourseDifficulty.CHOICES,
    )
    search = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        trim_whitespace=True,
    )
    ordering = serializers.ChoiceField(
        required=False,
        default='course_date',
        choices=[
            'course_date',
            '-course_date',
            'start_time',
            '-start_time',
            'created_at',
            '-created_at',
        ],
    )

    def validate(self, attrs):
        if (
            attrs.get('date_from')
            and attrs.get('date_to')
            and attrs['date_from'] > attrs['date_to']
        ):
            raise serializers.ValidationError(
                {'date_to': ['结束日期不能早于开始日期。']}
            )
        return attrs


class BookingListQuerySerializer(serializers.Serializer):
    schedule_id = serializers.IntegerField(required=False, min_value=1)
    status = serializers.ChoiceField(
        required=False,
        choices=CourseBooking.STATUS_CHOICES,
    )
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    ordering = serializers.ChoiceField(
        required=False,
        default='-schedule_date',
        choices=[
            'schedule_date',
            '-schedule_date',
            'created_at',
            '-created_at',
        ],
    )

    def validate(self, attrs):
        if (
            attrs.get('date_from')
            and attrs.get('date_to')
            and attrs['date_from'] > attrs['date_to']
        ):
            raise serializers.ValidationError(
                {'date_to': ['结束日期不能早于开始日期。']}
            )
        return attrs


class BookingScheduleBriefSerializer(serializers.ModelSerializer):
    course_template_name = serializers.CharField(source='course_template.name')
    trainer_name = serializers.CharField(source='trainer.name')
    room_name = serializers.CharField(source='room.name')

    class Meta:
        model = CourseSchedule
        fields = [
            'id',
            'course_template_name',
            'trainer_name',
            'room_name',
            'course_date',
            'start_time',
            'end_time',
            'status',
        ]
        read_only_fields = fields


class BookingStudentBriefSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)


class BookingSerializer(
    RejectUnknownFieldsMixin,
    serializers.ModelSerializer,
):
    schedule = BookingScheduleBriefSerializer(read_only=True)
    student = BookingStudentBriefSerializer(read_only=True)
    schedule_id = serializers.IntegerField(write_only=True, required=False)
    student_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = CourseBooking
        fields = [
            'id',
            'company',
            'schedule',
            'schedule_id',
            'student',
            'student_id',
            'booking_time',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'company',
            'schedule',
            'student',
            'booking_time',
            'status',
            'created_at',
            'updated_at',
        ]
