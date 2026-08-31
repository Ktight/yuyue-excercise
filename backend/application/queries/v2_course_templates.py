"""Course-template read scope."""

from application.errors import PermissionDenied
from apps.accounts.models import UserAccount
from apps.scheduling.models import CourseTemplate


def visible_course_templates(actor: UserAccount):
    templates = CourseTemplate.objects.all()
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return templates
    if actor.platform_role in {
        UserAccount.PlatformRole.COMPANY_ADMIN,
        UserAccount.PlatformRole.STORE_MANAGER,
        UserAccount.PlatformRole.TRAINER,
        UserAccount.PlatformRole.STUDENT,
    }:
        templates = templates.filter(company_id=actor.company_id)
        if actor.platform_role in {
            UserAccount.PlatformRole.TRAINER,
            UserAccount.PlatformRole.STUDENT,
        }:
            templates = templates.filter(status=CourseTemplate.Status.ACTIVE)
        return templates
    raise PermissionDenied()
