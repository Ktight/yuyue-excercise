"""Safe student-facing projections over existing domain models."""

from datetime import datetime

from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from rest_framework.exceptions import NotFound

from apps.attendance.models import Attendance
from apps.courses.models import CourseBooking
from apps.feedback.models import StudentFeedback
from apps.members.models import StudentProfile
from apps.training.models import ClassRecord, TrainingPlan
from apps.training.services import calculate_plan_progress
from core.constants import AttendanceStatus, MemberCardType


def get_student_profile(user):
    try:
        return (
            StudentProfile.objects.select_related(
                'user',
                'home_store',
                'primary_trainer',
            )
            .get(user=user, company_id=user.company_id)
        )
    except StudentProfile.DoesNotExist:
        raise NotFound('Student profile not found.') from None


def student_records(user):
    feedback = StudentFeedback.objects.filter(
        class_record_id=OuterRef('pk'),
        student=user,
        company_id=user.company_id,
    )
    return (
        ClassRecord.objects.filter(
            company_id=user.company_id,
            student=user,
            status='completed',
        )
        .select_related('trainer')
        .prefetch_related('media')
        .annotate(has_student_feedback=Exists(feedback))
        .order_by('-class_date', '-created_at', '-id')
    )


def student_plans(profile):
    return (
        TrainingPlan.objects.filter(
            company_id=profile.company_id,
            student=profile,
        )
        .select_related('trainer')
        .order_by('-start_date', '-created_at', '-id')
    )


def record_summary(record):
    return {
        'id': record.id,
        'class_date': record.class_date.isoformat(),
        'theme': record.theme,
        'trainer_name': record.trainer.name,
        'session_number': record.session_number,
        'completion_rating': record.completion_rating,
        'improvement_tags': record.improvement_tags or [],
        'homework': record.homework,
        'has_feedback': bool(record.has_student_feedback),
    }


def _pose_items(pose_sequence):
    if not isinstance(pose_sequence, dict):
        return []
    result = []
    for section in ('warmup', 'main', 'cooldown'):
        poses = pose_sequence.get(section, [])
        if not isinstance(poses, list):
            continue
        for pose in poses:
            if not isinstance(pose, dict):
                continue
            duration = pose.get('duration_minutes', pose.get('duration', 0))
            if not isinstance(duration, (int, float)) or duration < 0:
                duration = 0
            result.append(
                {
                    'name': str(pose.get('name', '')),
                    'duration_minutes': duration,
                    'notes': str(pose.get('notes', '')),
                }
            )
    return result


def record_detail(record):
    result = record_summary(record)
    result.update(
        {
            # The model has no student-visible/internal visibility flag.
            # Never expose the internal trainer_notes field by default.
            'trainer_notes': '',
            'next_focus': record.next_focus,
            'poses': _pose_items(record.pose_sequence),
            'media': [
                {
                    'id': media.id,
                    'media_type': media.media_type,
                    'file_url': media.file_url,
                    'thumbnail_url': media.thumbnail_url,
                    'caption': media.caption,
                }
                for media in sorted(
                    record.media.all(),
                    key=lambda item: (item.sort_order, item.id),
                )
            ],
        }
    )
    return result


def plan_summary(plan):
    progress = calculate_plan_progress(plan)
    return {
        'id': plan.id,
        'title': plan.title,
        'trainer_name': plan.trainer.name,
        'status': plan.status,
        'start_date': plan.start_date.isoformat(),
        'end_date': plan.end_date.isoformat(),
        'target_frequency_per_week': plan.target_frequency_per_week,
        'completed_sessions_count': progress['completed'],
        'progress_percentage': progress['percentage'],
        'goal_description': plan.goal_description,
        'focus_tags': plan.focus_tags or [],
    }


def _membership(profile):
    today = timezone.localdate()
    if (
        profile.member_card_start is None
        or profile.member_card_expire is None
    ):
        status = 'frozen'
    elif not profile.member_card_active:
        status = 'frozen'
    elif profile.member_card_expire < today:
        status = 'expired'
    elif (
        profile.member_card_type == MemberCardType.COUNT
        and profile.member_card_balance <= 0
    ):
        status = 'frozen'
    else:
        status = 'active'
    return {
        'type_label': profile.get_member_card_type_display(),
        'status': status,
        'expires_at': (
            profile.member_card_expire.isoformat()
            if profile.member_card_expire
            else None
        ),
        'remaining_sessions': (
            max(profile.member_card_balance, 0)
            if profile.member_card_type == MemberCardType.COUNT
            else None
        ),
        'balance_cents': (
            max(profile.member_card_balance, 0)
            if profile.member_card_type == MemberCardType.STORED
            else None
        ),
    }


def profile_archive(profile):
    assessment = profile.assessments.order_by(
        '-assess_date', '-created_at', '-id'
    ).first()
    latest_assessment = None
    if assessment:
        latest_assessment = {
            'assessed_at': assessment.assess_date.isoformat(),
            'weight_kg': assessment.weight,
            # No corresponding model field exists; do not infer health data.
            'body_fat_percentage': None,
            'flexibility_score': assessment.flexibility_score,
        }
    return {
        'student_name': profile.user.name,
        'phone': profile.user.phone,
        'avatar_url': profile.user.avatar,
        'store_name': profile.home_store.name if profile.home_store else '',
        'trainer_name': (
            profile.primary_trainer.name if profile.primary_trainer else ''
        ),
        'joined_at': timezone.localtime(profile.user.created_at).date().isoformat(),
        'training_goals': (
            [profile.training_goal] if profile.training_goal.strip() else []
        ),
        'membership': _membership(profile),
        'latest_assessment': latest_assessment,
    }


def _next_class(user):
    now = timezone.localtime()
    booking = (
        CourseBooking.objects.filter(
            company_id=user.company_id,
            student=user,
            status='booked',
            schedule__status='published',
        )
        .filter(
            Q(schedule__course_date__gt=now.date())
            | Q(
                schedule__course_date=now.date(),
                schedule__start_time__gte=now.time().replace(tzinfo=None),
            )
        )
        .select_related(
            'schedule__course_template',
            'schedule__trainer',
            'schedule__room',
        )
        .order_by('schedule__course_date', 'schedule__start_time', 'id')
        .first()
    )
    if booking is None:
        return None
    schedule = booking.schedule
    start_at = timezone.make_aware(
        datetime.combine(schedule.course_date, schedule.start_time),
        timezone.get_current_timezone(),
    )
    return {
        'schedule_id': schedule.id,
        'course_name': schedule.course_template.name,
        'trainer_name': schedule.trainer.name,
        'room_name': schedule.room.name,
        'start_at': start_at.isoformat(),
    }


def _attendance_stats(user):
    statuses = list(
        Attendance.objects.filter(
            company_id=user.company_id,
            student=user,
            booking__status='booked',
            schedule__course_date__lte=timezone.localdate(),
        )
        .order_by('-schedule__course_date', '-schedule__start_time', '-id')
        .values_list('status', 'schedule__course_date')
    )
    attended = {AttendanceStatus.PRESENT, AttendanceStatus.LATE}
    rate = round(
        sum(status in attended for status, _ in statuses) / len(statuses),
        4,
    ) if statuses else 0
    streak_dates = []
    for status, course_date in statuses:
        if status not in attended:
            break
        if course_date not in streak_dates:
            streak_dates.append(course_date)
    return rate, len(streak_dates)


def home_summary(profile):
    records = student_records(profile.user)
    plans = student_plans(profile)
    active_plan = plans.filter(status='active').first()
    recent_record = records.first()
    attendance_rate, current_streak_days = _attendance_stats(profile.user)
    return {
        'generated_at': timezone.now().isoformat(),
        'student_name': profile.user.name,
        'next_class': _next_class(profile.user),
        'stats': {
            'completed_sessions': records.count(),
            'attendance_rate': attendance_rate,
            'current_streak_days': current_streak_days,
            'active_plan_count': plans.filter(status='active').count(),
        },
        'active_plan': plan_summary(active_plan) if active_plan else None,
        'recent_record': (
            record_summary(recent_record) if recent_record else None
        ),
    }
