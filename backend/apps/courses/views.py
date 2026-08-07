from django.db import IntegrityError
from django.db.models import Count, Exists, F, OuterRef, Q
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.status import HTTP_201_CREATED
from rest_framework.views import APIView

from apps.accounts.throttles import BookingActionRateThrottle
from apps.members.models import StudentProfile
from apps.members.services import validate_member_card
from core.constants import CourseCategory, CourseDifficulty, ResourceStatus, UserRole
from core.exceptions import ConflictError
from core.idempotency import run_idempotent
from core.mixins import ContractResponseMixin
from core.permissions import IsCompanyAdmin, IsStoreManager, IsTrainer
from core.responses import success_response
from core.throttles import BusinessMutationRateThrottle

from .models import CourseBooking, CourseSchedule, CourseTemplate
from .serializers import (
    BookingSerializer,
    BookingListQuerySerializer,
    CourseScheduleCreateSerializer,
    CourseScheduleQuerySerializer,
    CourseScheduleSerializer,
    CourseTemplateCreateSerializer,
    CourseTemplateSerializer,
)
from .services import cancel_booking, create_booking, create_recurring_schedules


class CourseTemplateViewSet(ContractResponseMixin, viewsets.ModelViewSet):
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    throttle_classes = [BusinessMutationRateThrottle]
    queryset = CourseTemplate.objects.all()
    serializer_class = CourseTemplateSerializer

    def get_serializer_class(self):
        if self.action == 'create':
            return CourseTemplateCreateSerializer
        return CourseTemplateSerializer

    def get_permissions(self):
        permission_classes = (
            [IsTrainer]
            if self.action in {'list', 'retrieve'}
            else [IsCompanyAdmin]
        )
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        requested_company = self.request.query_params.get('company_id')
        if requested_company:
            try:
                requested_company = int(requested_company)
            except (TypeError, ValueError):
                raise serializers.ValidationError(
                    {'company_id': ['必须为整数。']}
                ) from None
            if requested_company < 1:
                raise serializers.ValidationError(
                    {'company_id': ['必须大于或等于 1。']}
                )
        if user.role == UserRole.SUPER_ADMIN:
            if requested_company:
                queryset = queryset.filter(company_id=requested_company)
        else:
            if requested_company and requested_company != user.company_id:
                raise PermissionDenied('不能筛选其他公司的课程模板。')
            queryset = queryset.filter(company_id=user.company_id)

        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(description__icontains=search)
            )
        filters = {
            'category': {value for value, _ in CourseCategory.CHOICES},
            'difficulty': {value for value, _ in CourseDifficulty.CHOICES},
            'status': {value for value, _ in ResourceStatus.CHOICES},
        }
        for field, allowed in filters.items():
            value = self.request.query_params.get(field)
            if value:
                if value not in allowed:
                    raise serializers.ValidationError(
                        {field: ['无效的筛选值。']}
                    )
                queryset = queryset.filter(**{field: value})
        ordering = self.request.query_params.get('ordering')
        allowed_ordering = {
            'category', '-category', 'name', '-name',
            'created_at', '-created_at', 'updated_at', '-updated_at',
        }
        if ordering:
            if ordering not in allowed_ordering:
                raise serializers.ValidationError(
                    {'ordering': ['不支持的排序字段。']}
                )
            queryset = queryset.order_by(ordering)
        return queryset

    def perform_create(self, serializer):
        serializer.save()

    def perform_update(self, serializer):
        if serializer.instance.company.status != ResourceStatus.ACTIVE:
            raise serializers.ValidationError(
                {'company': ['公司已停用，不能修改课程模板。']}
            )
        serializer.save()


class CourseScheduleViewSet(ContractResponseMixin, viewsets.ModelViewSet):
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    throttle_classes = [BusinessMutationRateThrottle]
    queryset = CourseSchedule.objects.all()

    def get_serializer_class(self):
        if self.action == 'create':
            return CourseScheduleCreateSerializer
        return CourseScheduleSerializer

    def get_permissions(self):
        if self.action in {'list', 'retrieve', 'book', 'cancel_booking'}:
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = (
                [IsStoreManager] if self.action == 'create' else [IsTrainer]
            )
        return [permission() for permission in permission_classes]

    def get_throttles(self):
        if self.action in {'book', 'cancel_booking'}:
            return [BookingActionRateThrottle()]
        return super().get_throttles()

    def get_queryset(self):
        queryset = super().get_queryset().select_related(
            'course_template',
            'trainer',
            'room',
            'store',
        ).annotate(
            bookings_count=Count(
                'bookings',
                filter=Q(bookings__status='booked'),
            )
        )
        user = self.request.user
        query = CourseScheduleQuerySerializer(data=self.request.query_params)
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        requested_company = filters.get('company_id')
        if user.role == UserRole.SUPER_ADMIN:
            if requested_company:
                queryset = queryset.filter(company_id=requested_company)
        else:
            if requested_company and str(requested_company) != str(user.company_id):
                raise PermissionDenied('不能筛选其他公司的排课。')
            queryset = queryset.filter(company_id=user.company_id)

        if user.role == UserRole.STUDENT:
            try:
                profile = StudentProfile.objects.get(
                    user=user,
                    company_id=user.company_id,
                )
            except StudentProfile.DoesNotExist:
                return queryset.none()
            is_eligible, _ = validate_member_card(profile)
            if not is_eligible:
                return queryset.none()

            now = timezone.localtime()
            local_time = now.time().replace(tzinfo=None)
            existing_booking = CourseBooking.objects.filter(
                schedule_id=OuterRef('pk'),
                student=user,
            )
            time_conflict = CourseBooking.objects.filter(
                student=user,
                status='booked',
                schedule__course_date=OuterRef('course_date'),
                schedule__start_time__lt=OuterRef('end_time'),
                schedule__end_time__gt=OuterRef('start_time'),
            )
            queryset = queryset.annotate(
                has_existing_booking=Exists(existing_booking),
                has_time_conflict=Exists(time_conflict),
            ).filter(
                Q(course_date__gt=now.date())
                | Q(course_date=now.date(), start_time__gt=local_time),
                Q(booking_deadline__isnull=True)
                | Q(booking_deadline__gte=now),
                status='published',
                bookings_count__lt=F('capacity'),
                has_existing_booking=False,
                has_time_conflict=False,
            )

        date_from = filters.get('date_from')
        date_to = filters.get('date_to')
        if date_from:
            queryset = queryset.filter(course_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(course_date__lte=date_to)

        direct_filters = {
            'store_id': filters.get('store_id'),
            'trainer_id': filters.get('trainer_id'),
            'status': filters.get('status'),
        }
        for field, value in direct_filters.items():
            if value is not None:
                queryset = queryset.filter(**{field: value})

        course_type = filters.get('course_type')
        if course_type:
            queryset = queryset.filter(course_template__category=course_type)
        difficulty = filters.get('difficulty')
        if difficulty:
            queryset = queryset.filter(
                course_template__difficulty=difficulty
            )
        search = filters.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(course_template__name__icontains=search)
                | Q(trainer__name__icontains=search)
            )
        ordering = filters['ordering']
        ordering_map = {
            'course_date': ('course_date', 'start_time', 'id'),
            '-course_date': ('-course_date', '-start_time', '-id'),
            'start_time': ('start_time', 'course_date', 'id'),
            '-start_time': ('-start_time', '-course_date', '-id'),
            'created_at': ('created_at', 'id'),
            '-created_at': ('-created_at', '-id'),
        }
        return queryset.order_by(*ordering_map[ordering])

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        company_id = serializer.validated_data['course_template'].company_id

        if serializer.validated_data.get('schedule_mode') == 'recurring':
            base_data = dict(serializer.validated_data)
            end_date = base_data.pop('end_date', None)
            recurring_rule = base_data.pop('recurring_rule')
            base_data.pop('schedule_mode', None)
            base_data['company_id'] = company_id
            created_count = create_recurring_schedules(
                base_data,
                recurring_rule,
                end_date,
            )
            return success_response(
                data={'created_count': created_count},
                status=HTTP_201_CREATED,
            )

        self.perform_create(serializer)
        output = CourseScheduleSerializer(
            serializer.instance,
            context=self.get_serializer_context(),
        )
        return success_response(data=output.data, status=HTTP_201_CREATED)

    def perform_create(self, serializer):
        try:
            serializer.save(
                company_id=serializer.validated_data['course_template'].company_id
            )
        except IntegrityError as exc:
            if 'exclude_overlapping' in str(exc):
                raise ConflictError(message='排课时间与已有排课冲突。') from exc
            raise

    def perform_update(self, serializer):
        try:
            serializer.save()
        except IntegrityError as exc:
            if 'exclude_overlapping' in str(exc):
                raise ConflictError(message='排课时间与已有排课冲突。') from exc
            raise

    @action(detail=True, methods=['post'], url_path='book')
    def book(self, request, pk=None):
        return BookingCreateView.create_response(request, pk)

    @action(
        detail=True,
        methods=['delete'],
        url_path=r'bookings/(?P<booking_id>[^/.]+)',
    )
    def cancel_booking(self, request, pk=None, booking_id=None):
        return BookingCancelView.cancel_response(
            request,
            booking_id,
            schedule_id=pk,
        )


def _booking_student_id(request):
    user = request.user
    if user.role == UserRole.STUDENT:
        requested_student = request.data.get('student_id')
        if requested_student is not None:
            requested_student = serializers.IntegerField(
                min_value=1
            ).run_validation(requested_student)
        if requested_student and requested_student != user.id:
            raise PermissionDenied('学员只能为自己预约。')
        return user.id
    if user.role in IsTrainer.allowed_roles:
        return serializers.IntegerField(
            min_value=1,
            error_messages={'required': '训练师代理预约必须指定学员。'},
        ).run_validation(request.data.get('student_id'))
    raise PermissionDenied('当前用户无预约权限。')


class BookingCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [BookingActionRateThrottle]

    @staticmethod
    def create_response(request, schedule_id):
        if request.user.company_id is None:
            raise serializers.ValidationError(
                {'company': ['当前用户未关联公司。']}
            )

        def _create():
            booking = create_booking(
                schedule_id=schedule_id,
                student_id=_booking_student_id(request),
                company_id=request.user.company_id,
            )
            return success_response(
                data=BookingSerializer(booking).data,
                status=HTTP_201_CREATED,
            )

        return run_idempotent(request, _create)

    def post(self, request, schedule_id, *args, **kwargs):
        return self.create_response(request, schedule_id)


class BookingViewSet(ContractResponseMixin, viewsets.ModelViewSet):
    http_method_names = ['get', 'post', 'delete', 'head', 'options']
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]
    queryset = CourseBooking.objects.select_related(
        'schedule',
        'schedule__course_template',
        'schedule__trainer',
        'schedule__room',
        'student',
    )

    def get_throttles(self):
        if self.action in {'create', 'cancel', 'destroy'}:
            return [BookingActionRateThrottle()]
        return super().get_throttles()

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.role == UserRole.STUDENT:
            queryset = queryset.filter(student=user)
        elif user.role == UserRole.TRAINER:
            queryset = queryset.filter(
                company_id=user.company_id,
                schedule__trainer=user,
            )
        elif user.role in IsTrainer.allowed_roles:
            queryset = queryset.filter(company_id=user.company_id)
        else:
            return queryset.none()

        query = BookingListQuerySerializer(data=self.request.query_params)
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        if filters.get('schedule_id') is not None:
            queryset = queryset.filter(
                schedule_id=filters['schedule_id']
            )
        if filters.get('status'):
            queryset = queryset.filter(status=filters['status'])
        if filters.get('date_from'):
            queryset = queryset.filter(
                schedule__course_date__gte=filters['date_from']
            )
        if filters.get('date_to'):
            queryset = queryset.filter(
                schedule__course_date__lte=filters['date_to']
            )
        ordering_map = {
            'schedule_date': (
                'schedule__course_date',
                'schedule__start_time',
                'id',
            ),
            '-schedule_date': (
                '-schedule__course_date',
                '-schedule__start_time',
                '-id',
            ),
            'created_at': ('created_at', 'id'),
            '-created_at': ('-created_at', '-id'),
        }
        return queryset.order_by(*ordering_map[filters['ordering']])

    def create(self, request, *args, **kwargs):
        schedule_id = serializers.IntegerField(
            min_value=1,
            error_messages={'required': '必须指定排课。'},
        ).run_validation(request.data.get('schedule_id'))
        return BookingCreateView.create_response(request, schedule_id)

    def destroy(self, request, *args, **kwargs):
        """Reject the router's implicit hard-delete route.

        Bookings must go through a cancellation action so membership balances
        and audit state are restored atomically.
        """
        raise MethodNotAllowed('DELETE')

    @action(detail=True, methods=['delete'], url_path='cancel')
    def cancel(self, request, pk=None):
        return BookingCancelView.cancel_response(request, pk)


class BookingCancelView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [BookingActionRateThrottle]

    @staticmethod
    def cancel_response(request, booking_id, schedule_id=None):
        if request.user.company_id is None:
            raise serializers.ValidationError(
                {'company': ['当前用户未关联公司。']}
            )
        booking_id = serializers.IntegerField(
            min_value=1
        ).run_validation(booking_id)
        if schedule_id is not None:
            schedule_id = serializers.IntegerField(
                min_value=1
            ).run_validation(schedule_id)

        def _cancel():
            if request.user.role == UserRole.TRAINER:
                owns_booking = CourseBooking.objects.filter(
                    pk=booking_id,
                    company_id=request.user.company_id,
                    schedule__trainer=request.user,
                ).exists()
                if not owns_booking:
                    raise PermissionDenied('只能取消自己授课排课下的预约。')
            student_id = (
                request.user.id if request.user.role == UserRole.STUDENT else None
            )
            booking = cancel_booking(
                booking_id=booking_id,
                company_id=request.user.company_id,
                student_id=student_id,
                schedule_id=schedule_id,
            )
            return success_response(data=BookingSerializer(booking).data)

        return run_idempotent(request, _cancel)

    def delete(self, request, booking_id, *args, **kwargs):
        return self.cancel_response(request, booking_id)
