from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from math import ceil

from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncWeek

from application.errors import PermissionDenied
from apps.accounts.models import UserAccount
from apps.training.models import ClassRecord, TrainingPlan


def training_plan_queryset():
    return TrainingPlan.objects.filter(
        model_version=TrainingPlan.ModelVersion.V2,
    ).select_related(
        "company", "student__account", "student__home_store",
        "student__primary_trainer", "trainer",
    )


def visible_training_plans(actor: UserAccount):
    queryset = training_plan_queryset()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return queryset
    queryset = queryset.filter(company_id=actor.company_id)
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        return queryset
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        return queryset.filter(student__home_store_id=actor.primary_store_id)
    if actor.platform_role == UserAccount.PlatformRole.TRAINER:
        return queryset.filter(
            Q(student__primary_trainer_id=actor.id) | Q(trainer_id=actor.id),
        ).distinct()
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        return queryset.filter(student__account_id=actor.id)
    raise PermissionDenied()


def linked_class_records_page(*, plan, actor: UserAccount, limit: int, offset: int):
    records = ClassRecord.objects.filter(plan=plan).order_by(
        "class_date", "session_number", "id",
    )
    if actor.platform_role == UserAccount.PlatformRole.STUDENT:
        records = records.filter(status=ClassRecord.Status.COMPLETED)
    total = records.count()
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "results": [
            {
                "id": str(item.id),
                "class_date": item.class_date.isoformat(),
                "theme": item.theme,
                "session_number": item.session_number,
                "completion_rating": item.completion_rating,
                "status": item.status,
            }
            for item in records[offset:offset + limit]
        ],
    }


def _progress_payload(
    plan: TrainingPlan,
    *,
    completed_count: int,
    average,
    trend_rows,
) -> dict:
    days = (plan.end_date - plan.start_date).days + 1
    target_sessions = ceil(days / 7) * plan.target_frequency_per_week
    percentage = Decimal("0.0") if target_sessions == 0 else min(
        Decimal("100.0"),
        (Decimal(completed_count) * Decimal(100) / Decimal(target_sessions)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP,
        ),
    )
    return {
        "target_sessions": target_sessions,
        "completed_sessions": completed_count,
        "progress_percentage": float(percentage),
        "average_rating": None if average is None else round(float(average), 2),
        "rating_trend": [
            {
                "week_start": row["week"].date().isoformat()
                if hasattr(row["week"], "date")
                else row["week"].isoformat(),
                "completed_sessions": row["completed_sessions"],
                "average_rating": None
                if row["average_rating"] is None
                else round(float(row["average_rating"]), 2),
            }
            for row in trend_rows
        ],
    }


def calculate_plan_progress(plan: TrainingPlan) -> dict:
    completed = plan.class_records.filter(status=ClassRecord.Status.COMPLETED)
    summary = completed.aggregate(
        completed_count=Count("id"),
        average=Avg("completion_rating"),
    )
    trend_rows = completed.annotate(week=TruncWeek("class_date")).values("week").annotate(
        completed_sessions=Count("id"), average_rating=Avg("completion_rating"),
    ).order_by("week")
    return _progress_payload(
        plan,
        completed_count=summary["completed_count"],
        average=summary["average"],
        trend_rows=trend_rows,
    )


def calculate_plan_progress_batch(plans) -> dict[int, dict]:
    plan_items = list(plans)
    plan_ids = [plan.id for plan in plan_items]
    if not plan_ids:
        return {}
    summaries = {
        row["plan_id"]: row
        for row in ClassRecord.objects.filter(
            plan_id__in=plan_ids,
            status=ClassRecord.Status.COMPLETED,
        ).values("plan_id").annotate(
            completed_count=Count("id"),
            average=Avg("completion_rating"),
        )
    }
    trends: dict[int, list] = {plan_id: [] for plan_id in plan_ids}
    for row in ClassRecord.objects.filter(
        plan_id__in=plan_ids,
        status=ClassRecord.Status.COMPLETED,
    ).annotate(week=TruncWeek("class_date")).values("plan_id", "week").annotate(
        completed_sessions=Count("id"),
        average_rating=Avg("completion_rating"),
    ).order_by("plan_id", "week"):
        trends[row["plan_id"]].append(row)
    return {
        plan.id: _progress_payload(
            plan,
            completed_count=summaries.get(plan.id, {}).get("completed_count", 0),
            average=summaries.get(plan.id, {}).get("average"),
            trend_rows=trends[plan.id],
        )
        for plan in plan_items
    }
