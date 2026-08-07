from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from apps.accounts.models import User
from apps.courses.models import CourseSchedule
from core.constants import UserRole
from core.idempotency import run_idempotent
from core.mixins import ContractResponseMixin
from core.permissions import IsTrainer
from core.responses import success_response
from core.throttles import BusinessMutationRateThrottle

from .models import Attendance
from .serializers import (
    AttendanceConfirmationSerializer,
    AttendanceListQuerySerializer,
    AttendanceSerializer,
    AttendanceStatsQuerySerializer,
)
from .services import (
    confirm_attendance,
    get_schedule_attendance_stats,
    get_student_attendance_stats,
    student_check_in,
)


class AttendanceViewSet(ContractResponseMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated]
    throttle_classes = [BusinessMutationRateThrottle]
    queryset = Attendance.objects.select_related(
        'booking',
        'schedule',
        'schedule__course_template',
        'student',
        'checked_by',
        'confirmed_by',
    )

    def get_queryset(self):
        query = AttendanceListQuerySerializer(
            data=self.request.query_params
        )
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        queryset = self._visible_attendances(filters)
        schedule_id = filters.get('schedule_id') or filters.get('schedule')
        if schedule_id:
            queryset = queryset.filter(schedule_id=schedule_id)
        return queryset.order_by('schedule__course_date', 'schedule__start_time', 'id')

    def _visible_attendances(self, filters=None):
        queryset = super().get_queryset().filter(booking__status='booked')
        user = self.request.user
        if user.role == UserRole.SUPER_ADMIN:
            filters = filters or {}
            requested_company = filters.get('company_id')
            if requested_company:
                queryset = queryset.filter(company_id=requested_company)
        else:
            filters = filters or {}
            requested_company = filters.get('company_id')
            if (
                requested_company is not None
                and requested_company != user.company_id
            ):
                raise PermissionDenied('不能筛选其他公司的考勤记录。')
            queryset = queryset.filter(company_id=user.company_id)
        if user.role == UserRole.STUDENT:
            queryset = queryset.filter(student=user)
        elif user.role == UserRole.TRAINER:
            queryset = queryset.filter(schedule__trainer=user)
        elif user.role == UserRole.STORE_MANAGER:
            queryset = queryset.filter(schedule__store_id=user.store_id)
        return queryset

    @staticmethod
    def _require_trainer(user):
        if user.role not in IsTrainer.allowed_roles:
            raise PermissionDenied('该操作仅限训练师及以上角色。')

    @action(detail=True, methods=['post'], url_path='check-in')
    def check_in(self, request, pk=None):
        attendance = self.get_object()
        if request.user.role != UserRole.STUDENT:
            raise PermissionDenied('只有学员本人可以发起签到。')

        def _check_in():
            updated = student_check_in(
                attendance.id,
                request.user,
                company_id=attendance.company_id,
            )
            return success_response(data=self.get_serializer(updated).data)

        return run_idempotent(request, _check_in)

    @action(detail=True, methods=['post'], url_path='confirm')
    def confirm(self, request, pk=None):
        self._require_trainer(request.user)
        attendance = self.get_object()
        serializer = AttendanceConfirmationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        def _confirm():
            updated = confirm_attendance(
                attendance.id,
                request.user,
                company_id=attendance.company_id,
                final_status=serializer.validated_data['status'],
                note=serializer.validated_data.get('note', ''),
            )
            return success_response(data=self.get_serializer(updated).data)

        return run_idempotent(request, _confirm)

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        query = AttendanceStatsQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        student_id = query.validated_data.get('student_id')
        schedule_id = query.validated_data.get('schedule_id')

        user = request.user
        if user.role == UserRole.STUDENT:
            if schedule_id:
                raise PermissionDenied('学员无权查看课程维度考勤统计。')
            if student_id and str(student_id) != str(user.id):
                raise PermissionDenied('学员只能查看自己的考勤统计。')
            student_id = user.id
        else:
            self._require_trainer(user)

        visible_attendances = self._visible_attendances()
        data = {}
        if student_id:
            student = self._get_student(student_id, user)
            data['student_stats'] = get_student_attendance_stats(
                visible_attendances,
                student.id,
            )
        if schedule_id:
            schedule = self._get_schedule(schedule_id, user)
            data['course_stats'] = get_schedule_attendance_stats(
                schedule,
                visible_attendances,
            )
        return success_response(data=data)

    @staticmethod
    def _get_schedule(schedule_id, user):
        queryset = CourseSchedule.objects.all()
        if user.role != UserRole.SUPER_ADMIN:
            queryset = queryset.filter(company_id=user.company_id)
        if user.role == UserRole.TRAINER:
            queryset = queryset.filter(trainer=user)
        elif user.role == UserRole.STORE_MANAGER:
            queryset = queryset.filter(store_id=user.store_id)
        try:
            return queryset.get(pk=schedule_id)
        except (CourseSchedule.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError(
                {'schedule_id': ['排课不存在或不在权限范围内。']}
            ) from None

    @staticmethod
    def _get_student(student_id, user):
        queryset = User.objects.filter(role=UserRole.STUDENT)
        if user.role != UserRole.SUPER_ADMIN:
            queryset = queryset.filter(company_id=user.company_id)
        if user.role == UserRole.TRAINER:
            queryset = queryset.filter(
                course_bookings__schedule__trainer=user,
            ).distinct()
        elif user.role == UserRole.STORE_MANAGER:
            queryset = queryset.filter(store_id=user.store_id)
        try:
            return queryset.get(pk=student_id)
        except (User.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError(
                {'student_id': ['学员不存在或不在权限范围内。']}
            ) from None
