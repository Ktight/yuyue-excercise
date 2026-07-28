"""Read-only endpoints restricted to the authenticated student's own data."""

from rest_framework.exceptions import NotFound
from rest_framework.views import APIView

from apps.training.models import ClassRecord, TrainingPlan
from core.pagination import ContractPageNumberPagination
from core.permissions import IsStudent
from core.responses import success_response

from .serializers import StudentHistoryQuerySerializer
from .services import (
    get_student_profile,
    home_summary,
    plan_summary,
    profile_archive,
    record_detail,
    record_summary,
    student_plans,
    student_records,
)


class StudentBaseView(APIView):
    permission_classes = [IsStudent]

    def profile(self):
        return get_student_profile(self.request.user)


class StudentHomeView(StudentBaseView):
    def get(self, request):
        return success_response(data=home_summary(self.profile()))


class StudentProfileView(StudentBaseView):
    def get(self, request):
        return success_response(data=profile_archive(self.profile()))


class StudentClassRecordListView(StudentBaseView):
    pagination_class = ContractPageNumberPagination

    def get(self, request):
        query = StudentHistoryQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        records = student_records(request.user)
        if query.validated_data.get('date_from'):
            records = records.filter(
                class_date__gte=query.validated_data['date_from']
            )
        if query.validated_data.get('date_to'):
            records = records.filter(
                class_date__lte=query.validated_data['date_to']
            )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(records, request, view=self)
        return paginator.get_paginated_response(
            [record_summary(record) for record in page]
        )


class StudentClassRecordDetailView(StudentBaseView):
    def get(self, request, record_id):
        try:
            record = student_records(request.user).get(pk=record_id)
        except ClassRecord.DoesNotExist:
            raise NotFound('Class record not found.') from None
        return success_response(data=record_detail(record))


class StudentTrainingPlanListView(StudentBaseView):
    def get(self, request):
        plans = student_plans(self.profile())
        return success_response(
            data={'items': [plan_summary(plan) for plan in plans]}
        )


class StudentTrainingPlanDetailView(StudentBaseView):
    def get(self, request, plan_id):
        try:
            plan = student_plans(self.profile()).get(pk=plan_id)
        except TrainingPlan.DoesNotExist:
            raise NotFound('Training plan not found.') from None
        return success_response(data=plan_summary(plan))
