"""Schedule slot overlap detection for rooms and trainers."""

from core.exceptions import ConflictError

from .models import CourseSchedule


def _active_overlap_queryset(
    *,
    course_date,
    start_time,
    end_time,
    exclude_id=None,
):
    queryset = CourseSchedule.objects.filter(
        course_date=course_date,
        status='published',
        start_time__lt=end_time,
        end_time__gt=start_time,
    )
    if exclude_id is not None:
        queryset = queryset.exclude(pk=exclude_id)
    return queryset


def find_schedule_conflicts(
    *,
    room,
    trainer,
    course_date,
    start_time,
    end_time,
    exclude_id=None,
):
    """Return booleans indicating room and trainer overlap on the same date."""
    queryset = _active_overlap_queryset(
        course_date=course_date,
        start_time=start_time,
        end_time=end_time,
        exclude_id=exclude_id,
    )
    return (
        queryset.filter(room=room).exists(),
        queryset.filter(trainer=trainer).exists(),
    )


def assert_schedule_slot_available(
    *,
    room,
    trainer,
    course_date,
    start_time,
    end_time,
    exclude_id=None,
):
    """Raise ConflictError when a published schedule overlaps the slot."""
    room_conflict, trainer_conflict = find_schedule_conflicts(
        room=room,
        trainer=trainer,
        course_date=course_date,
        start_time=start_time,
        end_time=end_time,
        exclude_id=exclude_id,
    )
    if room_conflict:
        raise ConflictError(
            message='场地在该时间段已有排课。',
            errors={'room': ['场地排课时间冲突。']},
        )
    if trainer_conflict:
        raise ConflictError(
            message='训练师在该时间段已有排课。',
            errors={'trainer': ['训练师排课时间冲突。']},
        )


def recurring_dates_conflict(
    *,
    room,
    trainer,
    course_dates,
    start_time,
    end_time,
):
    """Return the first course date that overlaps an existing published schedule."""
    for course_date in course_dates:
        room_conflict, trainer_conflict = find_schedule_conflicts(
            room=room,
            trainer=trainer,
            course_date=course_date,
            start_time=start_time,
            end_time=end_time,
        )
        if room_conflict or trainer_conflict:
            return course_date, room_conflict, trainer_conflict
    return None, False, False
