from dataclasses import dataclass
from datetime import datetime

from django.utils import timezone


@dataclass(frozen=True)
class TrainingRecordContent:
    action_teaching: str
    exercise_rationale: str
    diet_guidance: str
    completion_notes: str
    follow_up_advice: str


def training_plan_content_is_present(content: str) -> bool:
    return bool(content.strip())


def media_storage_operation_is_due(
    *, state: str, next_attempt_at: datetime | None, now: datetime
) -> bool:
    if not timezone.is_aware(now):
        return False
    if next_attempt_at is not None and not timezone.is_aware(next_attempt_at):
        return False
    if state == "pending":
        return next_attempt_at is None or next_attempt_at <= now
    if state == "processing":
        return next_attempt_at is not None and next_attempt_at <= now
    return False


def normalize_training_record_content(
    *,
    action_teaching: str,
    exercise_rationale: str,
    diet_guidance: str,
    completion_notes: str,
    follow_up_advice: str,
) -> TrainingRecordContent:
    content = TrainingRecordContent(
        action_teaching=action_teaching.strip(),
        exercise_rationale=exercise_rationale.strip(),
        diet_guidance=diet_guidance.strip(),
        completion_notes=completion_notes.strip(),
        follow_up_advice=follow_up_advice.strip(),
    )
    if not any(
        (
            content.action_teaching,
            content.exercise_rationale,
            content.diet_guidance,
        )
    ):
        raise ValueError("at least one teaching content field is required")
    return content
