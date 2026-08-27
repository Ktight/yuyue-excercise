from django.utils import timezone

from application.errors import ConflictError
from apps.scheduling.selectors import has_unfinished_course


def require_unfinished_course_selector(
    *, operation: str, target_type: str, target_id: int
) -> None:
    """Reject a locked-object change while its real Course facts are unfinished."""

    resource_ids = {
        "coach": {"coach_id": target_id},
        "member": {"member_id": target_id},
        "venue": {"venue_id": target_id},
    }
    try:
        selector_args = resource_ids[target_type]
    except KeyError:
        raise ValueError(f"unsupported course guard target: {target_type}") from None
    if has_unfinished_course(now=timezone.now(), **selector_args):
        raise ConflictError(
            code="unfinished_course_exists",
            message="目标仍有关联的未结束课程。",
            details={
                "operation": operation,
                "target_type": target_type,
                "target_id": target_id,
            },
        )
