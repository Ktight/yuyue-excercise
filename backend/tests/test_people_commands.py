import pytest
from datetime import timedelta
from django.utils import timezone

from application.commands.people import (
    assign_current_coach,
    create_coach,
    create_member,
    set_coach_status,
    set_member_status,
    unassign_current_coach,
    update_coach,
    update_member_personal,
    update_member_training,
)
from application.errors import ConflictError, PermissionDenied
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.people.models import Coach, Member
from apps.scheduling.models import Course
from apps.venues.models import Venue


pytestmark = pytest.mark.django_db


def make_account(mobile: str, *roles: str, status: str = "active") -> UserAccount:
    account = UserAccount.objects.create(mobile=mobile, status=status)
    for code in roles:
        AccountRole.objects.create(account=account, role=Role.objects.get(code=code))
    return account


def people_fixture():
    owner = make_account("13800001900", "owner")
    coach_account = make_account("13800001901", "coach")
    member_account = make_account("13800001902", "member")
    coach = Coach.objects.create(account=coach_account, name="教练甲")
    member = Member.objects.create(account=member_account, name="会员甲")
    return owner, coach_account, member_account, coach, member


def test_owner_creates_profiles_and_authorized_users_update_them() -> None:
    owner, coach_account, member_account, coach, member = people_fixture()
    created_coach = create_coach(
        actor_account_id=owner.id,
        name=" 教练乙 ",
        mobile="13800001903",
        password="Created-coach-password-42",
    )
    created_member = create_member(actor_account_id=owner.id, name=" 会员乙 ")
    update_coach(actor_account_id=coach_account.id, coach_id=coach.id, bio="简介")
    update_member_personal(actor_account_id=member_account.id, member_id=member.id, contact="本人联系方式")
    assert created_coach.name == "教练乙"
    assert created_coach.account.mobile == "13800001903"
    assert created_member.name == "会员乙"
    coach.refresh_from_db()
    member.refresh_from_db()
    assert coach.bio == "简介"
    assert member.contact == "本人联系方式"


def test_profile_updates_enforce_permissions_without_partial_write() -> None:
    _, coach_account, member_account, coach, member = people_fixture()
    with pytest.raises(PermissionDenied):
        update_coach(actor_account_id=member_account.id, coach_id=coach.id, name="越权")
    with pytest.raises(PermissionDenied):
        update_member_personal(actor_account_id=coach_account.id, member_id=member.id, name="越权")
    coach.refresh_from_db()
    member.refresh_from_db()
    assert coach.name == "教练甲"
    assert member.name == "会员甲"


def test_disabled_profiles_cannot_use_self_update_but_owner_can_manage() -> None:
    owner, coach_account, member_account, coach, member = people_fixture()
    coach.status = Coach.Status.DISABLED
    member.status = Member.Status.DISABLED
    coach.save(update_fields=["status", "updated_at"])
    member.save(update_fields=["status", "updated_at"])

    with pytest.raises(ConflictError) as coach_denied:
        update_coach(
            actor_account_id=coach_account.id,
            coach_id=coach.id,
            bio="停用后本人修改",
        )
    with pytest.raises(ConflictError) as member_denied:
        update_member_personal(
            actor_account_id=member_account.id,
            member_id=member.id,
            contact="停用后本人修改",
        )

    assert coach_denied.value.code == "profile_inactive"
    assert member_denied.value.code == "profile_inactive"
    update_coach(actor_account_id=owner.id, coach_id=coach.id, bio="老板维护")
    update_member_personal(
        actor_account_id=owner.id,
        member_id=member.id,
        contact="老板维护",
    )
    coach.refresh_from_db()
    member.refresh_from_db()
    assert coach.bio == "老板维护"
    assert member.contact == "老板维护"


def test_first_assignment_validates_active_bound_profiles_and_roles() -> None:
    owner, _, _, coach, member = people_fixture()
    assigned = assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=coach.id)
    assert assigned.current_coach_id == coach.id
    assert assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=coach.id).id == member.id

    other = Member.objects.create(name="未绑定会员")
    with pytest.raises(ConflictError) as raised:
        assign_current_coach(actor_account_id=owner.id, member_id=other.id, coach_id=coach.id)
    assert raised.value.code == "profile_account_required"
    assert other.current_coach_id is None


def test_assignment_rejects_inactive_profile_or_bound_account() -> None:
    owner, coach_account, _, coach, member = people_fixture()
    coach.status = Coach.Status.DISABLED
    coach.save(update_fields=["status", "updated_at"])
    with pytest.raises(ConflictError) as inactive_profile:
        assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=coach.id)
    assert inactive_profile.value.code == "profile_inactive"
    coach.status = Coach.Status.ACTIVE
    coach.save(update_fields=["status", "updated_at"])
    coach_account.status = UserAccount.Status.DISABLED
    coach_account.save(update_fields=["status", "updated_at"])
    with pytest.raises(ConflictError) as inactive_account:
        assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=coach.id)
    assert inactive_account.value.code == "profile_account_inactive"


def test_current_coach_updates_training_profile_but_other_coach_cannot() -> None:
    owner, coach_account, _, coach, member = people_fixture()
    other_account = make_account("13800001903", "coach")
    Coach.objects.create(account=other_account, name="教练乙")
    assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=coach.id)
    update_member_training(actor_account_id=coach_account.id, member_id=member.id, training_goal="增肌")
    with pytest.raises(PermissionDenied):
        update_member_training(actor_account_id=other_account.id, member_id=member.id, training_goal="越权")
    with pytest.raises(PermissionDenied):
        update_member_training(actor_account_id=owner.id, member_id=member.id, training_goal="老板越权")
    member.refresh_from_db()
    assert member.training_goal == "增肌"


def test_reassignment_unassignment_and_profile_status_succeed_without_unfinished_courses() -> None:
    owner, _, _, coach, member = people_fixture()
    other_account = make_account("13800001905", "coach")
    other = Coach.objects.create(account=other_account, name="教练乙")
    assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=coach.id)
    changed = assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=other.id)
    assert changed.current_coach_id == other.id
    assert unassign_current_coach(actor_account_id=owner.id, member_id=member.id).current_coach_id is None
    assert set_coach_status(actor_account_id=owner.id, coach_id=coach.id, status="disabled").status == "disabled"
    assert set_member_status(actor_account_id=owner.id, member_id=member.id, status="disabled").status == "disabled"


def test_unfinished_course_blocks_reassignment_and_unassignment_with_stable_error() -> None:
    owner, _, _, coach, member = people_fixture()
    other_account = make_account("13800001904", "coach")
    other = Coach.objects.create(account=other_account, name="教练乙")
    assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=coach.id)
    venue = Venue.objects.create(name="课程馆", address="地址", status="active")
    starts_at = timezone.now() + timedelta(hours=1)
    Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=starts_at, ends_at=starts_at + timedelta(hours=1),
    )
    with pytest.raises(ConflictError) as changed:
        assign_current_coach(actor_account_id=owner.id, member_id=member.id, coach_id=other.id)
    assert changed.value.code == "unfinished_course_exists"
    assert changed.value.details == {
        "operation": "change_member_coach",
        "target_type": "member",
        "target_id": member.id,
    }
    member.refresh_from_db()
    assert member.current_coach_id == coach.id

    with pytest.raises(ConflictError):
        unassign_current_coach(actor_account_id=owner.id, member_id=member.id)
    member.refresh_from_db()
    assert member.current_coach_id == coach.id


def test_unfinished_course_blocks_disabling_involved_profiles_but_not_unrelated_profile() -> None:
    owner, _, _, coach, member = people_fixture()
    venue = Venue.objects.create(name="课程馆", address="地址", status="active")
    starts_at = timezone.now() - timedelta(minutes=30)
    Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=starts_at, ends_at=starts_at + timedelta(hours=1),
    )
    unrelated = Coach.objects.create(name="无课程教练")
    with pytest.raises(ConflictError) as coach_blocked:
        set_coach_status(actor_account_id=owner.id, coach_id=coach.id, status="disabled")
    with pytest.raises(ConflictError) as member_blocked:
        set_member_status(actor_account_id=owner.id, member_id=member.id, status="disabled")
    assert coach_blocked.value.code == "unfinished_course_exists"
    assert member_blocked.value.code == "unfinished_course_exists"
    assert set_coach_status(
        actor_account_id=owner.id,
        coach_id=unrelated.id,
        status="disabled",
    ).status == Coach.Status.DISABLED
    coach.refresh_from_db()
    member.refresh_from_db()
    assert coach.status == Coach.Status.ACTIVE
    assert member.status == Member.Status.ACTIVE


@pytest.mark.parametrize("course_kind", ["finished", "cancelled"])
def test_finished_and_cancelled_courses_do_not_block_profile_disable(course_kind) -> None:
    owner, _, _, coach, member = people_fixture()
    venue = Venue.objects.create(name="历史馆", address="地址", status="active")
    starts_at = timezone.now() - timedelta(hours=2)
    values = {}
    if course_kind == "cancelled":
        values = {
            "schedule_status": Course.ScheduleStatus.CANCELLED,
            "cancelled_at": timezone.now(),
            "cancelled_by": owner,
        }
    Course.objects.create(
        coach=coach, member=member, venue=venue,
        starts_at=starts_at, ends_at=starts_at + timedelta(hours=1), **values,
    )
    assert set_coach_status(
        actor_account_id=owner.id, coach_id=coach.id, status="disabled"
    ).status == Coach.Status.DISABLED
    assert set_member_status(
        actor_account_id=owner.id, member_id=member.id, status="disabled"
    ).status == Member.Status.DISABLED


def test_unassign_is_idempotent_without_current_coach() -> None:
    owner, _, _, _, member = people_fixture()
    assert unassign_current_coach(actor_account_id=owner.id, member_id=member.id).current_coach_id is None
