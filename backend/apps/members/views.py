from datetime import timedelta
from uuid import uuid4

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound

from core.constants import MemberCardType, UserRole
from core.idempotency import extract_idempotency_key, run_idempotent
from core.mixins import ContractResponseMixin
from core.permissions import IsCompanyAdmin, IsStoreManager, IsTrainer
from core.responses import success_response
from core.throttles import BusinessMutationRateThrottle

from .models import BodyAssessment, StudentProfile
from .services import apply_membership_balance_change
from .serializers import (
    BodyAssessmentListQuerySerializer,
    BodyAssessmentSerializer,
    BodyAssessmentTrendQuerySerializer,
    MembershipSerializer,
    MembershipUpdateSerializer,
    StudentListQuerySerializer,
    StudentProfileCreateSerializer,
    StudentProfileSerializer,
)


def visible_students_for(user):
    queryset = StudentProfile.objects.select_related(
        'user', 'home_store', 'primary_trainer', 'company'
    ).prefetch_related('assessments')
    if user.role == UserRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=user.company_id)
    if user.role == UserRole.STORE_MANAGER:
        return queryset.filter(home_store_id=user.store_id)
    if user.role == UserRole.TRAINER:
        # Historical class visibility will be added when attendance/training
        # models expose a student-to-trainer relation.
        return queryset.filter(primary_trainer=user)
    return queryset


class StudentProfileViewSet(ContractResponseMixin, viewsets.ModelViewSet):
    http_method_names = ['get', 'post', 'patch', 'head', 'options']
    throttle_classes = [BusinessMutationRateThrottle]
    queryset = StudentProfile.objects.all()
    permission_classes = [IsTrainer]

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsCompanyAdmin()]
        if self.action == 'membership' and self.request.method == 'PATCH':
            return [IsStoreManager()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'create':
            return StudentProfileCreateSerializer
        return StudentProfileSerializer

    def get_queryset(self):
        queryset = visible_students_for(self.request.user).select_related(
            'user',
            'home_store',
            'home_store__company',
            'primary_trainer',
            'company',
        ).prefetch_related('assessments')
        query = StudentListQuerySerializer(data=self.request.query_params)
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        search = self.request.query_params.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(user__name__icontains=search)
                | Q(user__phone__icontains=search)
                | Q(display_name__icontains=search)
                | Q(phone_normalized__icontains=search)
            )

        today = timezone.localdate()
        account_status = filters.get('status')
        if account_status:
            if account_status == 'active':
                queryset = queryset.filter(user__is_active=True)
            else:
                queryset = queryset.filter(
                    Q(user__is_active=False) | Q(user__isnull=True)
                )

        card_status = (
            filters.get('membership_status')
            or filters.get('member_card_status')
        )
        if card_status == 'expired':
            queryset = queryset.filter(member_card_expire__lt=today)
        elif card_status == 'valid':
            queryset = queryset.filter(
                member_card_start__lte=today,
                member_card_expire__gte=today,
                member_card_active=True,
            ).exclude(
                member_card_type__in=[MemberCardType.COUNT, MemberCardType.STORED],
                member_card_balance__lte=0,
            )
        elif card_status == 'insufficient':
            queryset = queryset.filter(
                member_card_type__in=[MemberCardType.COUNT, MemberCardType.STORED],
                member_card_balance__lte=0,
            )

        store_id = filters.get('store_id')
        if store_id is not None:
            queryset = queryset.filter(home_store_id=store_id)
        trainer_id = filters.get('trainer_id')
        if trainer_id is not None:
            queryset = queryset.filter(primary_trainer_id=trainer_id)

        expiring_days = filters.get('expiring_days')
        if expiring_days is not None:
            queryset = queryset.filter(
                member_card_expire__gte=today,
                member_card_expire__lte=(
                    today + timedelta(days=expiring_days)
                ),
            )
        ordering = filters['ordering']
        return queryset.order_by(ordering).distinct()

    @action(detail=True, methods=['get', 'patch'])
    def membership(self, request, *args, **kwargs):
        profile = self.get_object()
        if request.method != 'PATCH':
            return success_response(
                data=MembershipSerializer.from_profile(profile)
            )

        def _update():
            serializer = MembershipUpdateSerializer(
                data=request.data,
                context={'profile': profile},
            )
            serializer.is_valid(raise_exception=True)
            data = serializer.validated_data
            with transaction.atomic():
                locked = StudentProfile.objects.select_for_update().get(
                    pk=profile.pk
                )
                locked.member_card_type = data.get(
                    'card_type', locked.member_card_type
                )
                locked.member_card_start = data.get(
                    'starts_on', locked.member_card_start
                )
                locked.member_card_expire = data.get(
                    'expires_on', locked.member_card_expire
                )
                desired_balance = locked.member_card_balance
                if 'remaining_count' in data:
                    desired_balance = data['remaining_count']
                if 'balance_minor' in data:
                    desired_balance = data['balance_minor']
                locked.member_card_active = data.get(
                    'active', locked.member_card_active
                )
                locked.save(
                    update_fields=[
                        'member_card_type',
                        'member_card_start',
                        'member_card_expire',
                        'member_card_active',
                        'updated_at',
                    ]
                )
                delta = desired_balance - locked.member_card_balance
                if delta:
                    header_key = extract_idempotency_key(request)
                    if header_key:
                        ledger_key = f'manual:{locked.id}:{header_key}'
                    else:
                        request_id = getattr(request, 'request_id', '') or uuid4()
                        ledger_key = f'manual:{locked.id}:{request_id}'
                    apply_membership_balance_change(
                        locked,
                        delta=delta,
                        kind='manual_adjustment',
                        idempotency_key=ledger_key,
                        source_type='membership_api',
                        source_id=locked.id,
                        actor=request.user,
                    )
                locked.refresh_from_db()
                return success_response(
                    data=MembershipSerializer.from_profile(locked)
                )

        return run_idempotent(request, _update)

    @action(detail=True, methods=['get'])
    def eligibility(self, request, *args, **kwargs):
        from .services import get_student_eligibility

        return success_response(
            data=get_student_eligibility(self.get_object())
        )

    @action(detail=True, methods=['get'], url_path='body-assessment-trend')
    def body_assessment_trend(self, request, *args, **kwargs):
        profile = self.get_object()
        query = BodyAssessmentTrendQuerySerializer(
            data=request.query_params
        )
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        metric = filters['metric']
        assessments = profile.assessments.order_by('assess_date', 'id')
        date_from = filters.get('date_from')
        date_to = filters.get('date_to')
        if date_from:
            assessments = assessments.filter(assess_date__gte=date_from)
        if date_to:
            assessments = assessments.filter(assess_date__lte=date_to)
        points = [
            {
                'assessment_id': assessment.id,
                'assess_date': assessment.assess_date,
                'value': getattr(assessment, metric),
            }
            for assessment in assessments
            if getattr(assessment, metric) is not None
        ]
        return success_response(data={
            'student_id': profile.id,
            'metric': metric,
            'unit': {
                'height': 'cm',
                'weight': 'kg',
                'flexibility_score': 'score_1_10',
                'core_strength_score': 'score_1_10',
            }[metric],
            'has_trend': len(points) >= 2,
            'points': points,
        })


class BodyAssessmentViewSet(ContractResponseMixin, viewsets.ModelViewSet):
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    throttle_classes = [BusinessMutationRateThrottle]
    serializer_class = BodyAssessmentSerializer
    permission_classes = [IsTrainer]

    def get_permissions(self):
        if self.action == 'destroy':
            return [IsCompanyAdmin()]
        return super().get_permissions()

    def get_student(self, student_id=None):
        student_id = student_id or self.kwargs.get('student_pk')
        try:
            return visible_students_for(self.request.user).get(
                pk=student_id
            )
        except (StudentProfile.DoesNotExist, ValueError, TypeError):
            raise NotFound('学员不存在或不在可访问范围内。') from None

    def get_queryset(self):
        if self.kwargs.get('student_pk'):
            # A nested collection is still a resource access: an inaccessible
            # parent must be hidden as 404 instead of leaking an empty list.
            self.get_student(self.kwargs['student_pk'])
        queryset = BodyAssessment.objects.filter(
            student__in=visible_students_for(self.request.user)
        ).select_related('student', 'student__user')
        query = BodyAssessmentListQuerySerializer(
            data=self.request.query_params
        )
        query.is_valid(raise_exception=True)
        filters = query.validated_data
        student_id = (
            self.kwargs.get('student_pk')
            or filters.get('student_id')
        )
        if student_id:
            queryset = queryset.filter(student_id=student_id)
        ordering = filters['ordering']
        return queryset.order_by(ordering, '-id')

    def perform_create(self, serializer):
        student_id = self.kwargs.get('student_pk') or self.request.data.get('student')
        if student_id is None:
            raise serializers.ValidationError(
                {'student': ['必须指定学员。']}
            )
        serializer.save(student=self.get_student(student_id))
