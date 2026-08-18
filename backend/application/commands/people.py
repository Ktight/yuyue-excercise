from collections.abc import Iterable

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from application.errors import ConflictError, NotFoundError, PermissionDenied, ValidationError
from application.pre_course_guard import require_unfinished_course_selector
from apps.accounts.models import AccountRole, Role, UserAccount
from apps.accounts.policies import account_is_active
from apps.accounts.selectors import locked_accounts, locked_roles
from apps.people.models import Coach, Member
from apps.people.policies import can_update_coach_profile, can_update_member_personal_profile
from apps.people.selectors import locked_coaches, locked_members


def _locked_accounts(*account_ids: int | None) -> dict[int, UserAccount]:
    return {
        account.id: account
        for account in locked_accounts(
            account_ids={
                account_id for account_id in account_ids if account_id is not None
            }
        )
    }


def _locked_roles(*codes: str) -> None:
    locked_roles(codes=codes)


def _role_codes(account: UserAccount) -> set[str]:
    return set(account.roles.values_list("code", flat=True))


def _active_actor(accounts: dict[int, UserAccount], actor_account_id: int) -> UserAccount:
    actor = accounts.get(actor_account_id)
    if actor is None or not account_is_active(status=actor.status):
        raise PermissionDenied()
    return actor


def _owner(accounts: dict[int, UserAccount], actor_account_id: int) -> UserAccount:
    actor = _active_actor(accounts, actor_account_id)
    if Role.Code.OWNER not in _role_codes(actor):
        raise PermissionDenied()
    return actor


def _profile(model, profile_id: int):
    profiles = (
        locked_coaches(coach_ids=[profile_id])
        if model is Coach
        else locked_members(member_ids=[profile_id])
    )
    if not profiles:
        resource = "coach" if model is Coach else "member"
        raise NotFoundError(details={"resource": resource, "id": profile_id}) from None
    return profiles[0]


def _validate_status(model, status: str) -> None:
    if status not in model.Status.values:
        raise ValidationError(details={"field": "status", "code": "invalid_choice"})


def _is_mobile_unique_conflict(exc: IntegrityError) -> bool:
    cause = exc.__cause__
    constraint_name = getattr(getattr(cause, "diag", None), "constraint_name", None)
    if constraint_name == "accounts_useraccount_mobile_key":
        return True
    return str(exc) == "UNIQUE constraint failed: accounts_useraccount.mobile"


def _validate_account_password(account: UserAccount, password: str) -> None:
    try:
        validate_password(password, user=account)
    except DjangoValidationError as exc:
        raise ValidationError(
            details={
                "fields": {
                    "password": [
                        {"code": "invalid_password", "message": message}
                        for message in exc.messages
                    ]
                }
            }
        ) from None


@transaction.atomic
def create_coach(
    *,
    actor_account_id: int,
    name: str,
    mobile: str,
    password: str,
    avatar: str = "",
    contact: str = "",
    bio: str = "",
) -> Coach:
    accounts = _locked_accounts(actor_account_id)
    roles = locked_roles(codes=[Role.Code.OWNER, Role.Code.COACH])
    _owner(accounts, actor_account_id)
    if not name.strip():
        raise ValidationError(details={"field": "name", "code": "required"})
    normalized_mobile = mobile.strip()
    if not normalized_mobile:
        raise ValidationError(details={"field": "mobile", "code": "required"})
    coach_role = next((role for role in roles if role.code == Role.Code.COACH), None)
    if coach_role is None:
        raise NotFoundError(details={"resource": "role", "code": Role.Code.COACH})

    account = UserAccount(mobile=normalized_mobile, status=UserAccount.Status.ACTIVE)
    _validate_account_password(account, password)
    account.set_password(password)
    try:
        with transaction.atomic():
            account.save()
    except IntegrityError as exc:
        if not _is_mobile_unique_conflict(exc):
            raise
        raise ConflictError(code="account_mobile_conflict", message="手机号已被使用。") from None
    AccountRole.objects.create(account=account, role=coach_role)
    return Coach.objects.create(
        account=account,
        name=name.strip(),
        avatar=avatar,
        contact=contact.strip() or normalized_mobile,
        bio=bio,
    )


@transaction.atomic
def reset_coach_password(*, actor_account_id: int, coach_id: int, password: str) -> None:
    account_id = Coach.objects.filter(id=coach_id).values_list("account_id", flat=True).first()
    accounts = _locked_accounts(actor_account_id, account_id)
    _locked_roles(Role.Code.OWNER)
    _owner(accounts, actor_account_id)
    coach = _profile(Coach, coach_id)
    if coach.account_id != account_id:
        raise ConflictError(code="profile_binding_changed", message="档案绑定关系已变化。")
    if account_id is None:
        raise ConflictError(code="profile_account_required", message="教练尚未绑定登录账号。")
    account = accounts.get(account_id)
    if account is None:
        raise ConflictError(code="profile_account_required", message="教练尚未绑定登录账号。")
    _validate_account_password(account, password)
    account.set_password(password)
    account.save(update_fields=["password", "updated_at"])


@transaction.atomic
def delete_coach(*, actor_account_id: int, coach_id: int) -> None:
    account_id = Coach.objects.filter(id=coach_id).values_list("account_id", flat=True).first()
    accounts = _locked_accounts(actor_account_id, account_id)
    _locked_roles(Role.Code.OWNER, Role.Code.COACH)
    _owner(accounts, actor_account_id)
    coach = _profile(Coach, coach_id)
    if coach.account_id != account_id:
        raise ConflictError(code="profile_binding_changed", message="档案绑定关系已变化。")

    account = accounts.get(account_id) if account_id is not None else None
    if account is not None and _role_codes(account) != {Role.Code.COACH}:
        raise ConflictError(
            code="profile_delete_blocked",
            message="该登录账号还承担其他角色，不能删除教练档案。",
        )
    try:
        with transaction.atomic():
            coach.delete()
            if account is not None:
                AccountRole.objects.filter(account=account).delete()
                account.delete()
    except ProtectedError:
        raise ConflictError(
            code="profile_delete_blocked",
            message="该教练已有会员、课程或历史记录，只能停用，不能删除。",
        ) from None


@transaction.atomic
def delete_member(*, actor_account_id: int, member_id: int) -> None:
    account_id = Member.objects.filter(id=member_id).values_list("account_id", flat=True).first()
    accounts = _locked_accounts(actor_account_id, account_id)
    _locked_roles(Role.Code.OWNER, Role.Code.MEMBER)
    _owner(accounts, actor_account_id)
    member = _profile(Member, member_id)
    if member.account_id != account_id:
        raise ConflictError(code="profile_binding_changed", message="档案绑定关系已变化。")

    account = accounts.get(account_id) if account_id is not None else None
    if account is not None and _role_codes(account) != {Role.Code.MEMBER}:
        raise ConflictError(
            code="profile_delete_blocked",
            message="该登录账号还承担其他角色，不能删除会员档案。",
        )
    try:
        with transaction.atomic():
            member.delete()
            if account is not None:
                AccountRole.objects.filter(account=account).delete()
                account.delete()
    except ProtectedError:
        raise ConflictError(
            code="profile_delete_blocked",
            message="该会员已有课程、训练计划或历史记录，只能停用，不能删除。",
        ) from None


@transaction.atomic
def create_member(*, actor_account_id: int, name: str, avatar: str = "", contact: str = "", training_goal: str = "", current_condition: str = "", precautions: str = "") -> Member:
    accounts = _locked_accounts(actor_account_id)
    _locked_roles(Role.Code.OWNER)
    _owner(accounts, actor_account_id)
    if not name.strip():
        raise ValidationError(details={"field": "name", "code": "required"})
    return Member.objects.create(
        name=name.strip(), avatar=avatar, contact=contact,
        training_goal=training_goal, current_condition=current_condition,
        precautions=precautions,
    )


@transaction.atomic
def update_coach(*, actor_account_id: int, coach_id: int, name: str | None = None, avatar: str | None = None, contact: str | None = None, bio: str | None = None) -> Coach:
    account_id = Coach.objects.filter(id=coach_id).values_list("account_id", flat=True).first()
    accounts = _locked_accounts(actor_account_id, account_id)
    _locked_roles(Role.Code.OWNER, Role.Code.COACH)
    actor = _active_actor(accounts, actor_account_id)
    coach = _profile(Coach, coach_id)
    if coach.account_id != account_id:
        raise ConflictError(code="profile_binding_changed", message="档案绑定关系已变化。")
    roles = _role_codes(actor)
    if not can_update_coach_profile(role_codes=roles, is_own_profile=coach.account_id == actor.id):
        raise PermissionDenied()
    if Role.Code.OWNER not in roles and coach.status != Coach.Status.ACTIVE:
        raise ConflictError(code="profile_inactive", message="人员档案当前不可用。")
    values = {"name": name, "avatar": avatar, "contact": contact, "bio": bio}
    if name is not None and not name.strip():
        raise ValidationError(details={"field": "name", "code": "required"})
    changed = []
    for field, value in values.items():
        if value is not None:
            setattr(coach, field, value.strip() if field == "name" else value)
            changed.append(field)
    if changed:
        coach.save(update_fields=[*changed, "updated_at"])
    return coach


@transaction.atomic
def update_member_personal(*, actor_account_id: int, member_id: int, name: str | None = None, avatar: str | None = None, contact: str | None = None) -> Member:
    account_id = Member.objects.filter(id=member_id).values_list("account_id", flat=True).first()
    accounts = _locked_accounts(actor_account_id, account_id)
    _locked_roles(Role.Code.OWNER, Role.Code.MEMBER)
    actor = _active_actor(accounts, actor_account_id)
    member = _profile(Member, member_id)
    if member.account_id != account_id:
        raise ConflictError(code="profile_binding_changed", message="档案绑定关系已变化。")
    roles = _role_codes(actor)
    if not can_update_member_personal_profile(role_codes=roles, is_own_profile=member.account_id == actor.id):
        raise PermissionDenied()
    if Role.Code.OWNER not in roles and member.status != Member.Status.ACTIVE:
        raise ConflictError(code="profile_inactive", message="人员档案当前不可用。")
    values = {"name": name, "avatar": avatar, "contact": contact}
    if name is not None and not name.strip():
        raise ValidationError(details={"field": "name", "code": "required"})
    changed = []
    for field, value in values.items():
        if value is not None:
            setattr(member, field, value.strip() if field == "name" else value)
            changed.append(field)
    if changed:
        member.save(update_fields=[*changed, "updated_at"])
    return member


@transaction.atomic
def update_member_training(*, actor_account_id: int, member_id: int, training_goal: str | None = None, current_condition: str | None = None, precautions: str | None = None) -> Member:
    snapshot = Member.objects.filter(id=member_id).values("account_id", "current_coach_id").first()
    coach_account_id = None
    if snapshot and snapshot["current_coach_id"]:
        coach_account_id = Coach.objects.filter(id=snapshot["current_coach_id"]).values_list("account_id", flat=True).first()
    accounts = _locked_accounts(actor_account_id, snapshot["account_id"] if snapshot else None, coach_account_id)
    _locked_roles(Role.Code.COACH)
    actor = _active_actor(accounts, actor_account_id)
    coach_ids: Iterable[int] = [snapshot["current_coach_id"]] if snapshot and snapshot["current_coach_id"] else []
    coaches = {
        coach.id: coach for coach in locked_coaches(coach_ids=coach_ids)
    }
    member = _profile(Member, member_id)
    if snapshot is None or member.current_coach_id != snapshot["current_coach_id"]:
        raise ConflictError(code="member_assignment_changed", message="会员当前教练已变化。")
    roles = _role_codes(actor)
    coach = coaches.get(member.current_coach_id)
    if Role.Code.COACH not in roles or coach is None or coach.account_id != actor.id:
        raise PermissionDenied()
    if coach.status != Coach.Status.ACTIVE or member.status != Member.Status.ACTIVE:
        raise ConflictError(code="profile_inactive", message="人员档案当前不可用。")
    changed = []
    for field, value in {"training_goal": training_goal, "current_condition": current_condition, "precautions": precautions}.items():
        if value is not None:
            setattr(member, field, value)
            changed.append(field)
    if changed:
        member.save(update_fields=[*changed, "updated_at"])
    return member


def _set_profile_status(*, actor_account_id: int, model, profile_id: int, status: str):
    account_id = model.objects.filter(id=profile_id).values_list("account_id", flat=True).first()
    accounts = _locked_accounts(actor_account_id, account_id)
    _locked_roles(Role.Code.OWNER)
    _owner(accounts, actor_account_id)
    profile = _profile(model, profile_id)
    _validate_status(model, status)
    if profile.status == status:
        raise ConflictError(code="profile_status_unchanged", message="档案已经是请求的状态。")
    if status == model.Status.DISABLED:
        require_unfinished_course_selector(
            operation=f"disable_{model._meta.model_name}",
            target_type=model._meta.model_name,
            target_id=profile.id,
        )
    profile.status = status
    profile.save(update_fields=["status", "updated_at"])
    return profile


@transaction.atomic
def set_coach_status(*, actor_account_id: int, coach_id: int, status: str) -> Coach:
    return _set_profile_status(actor_account_id=actor_account_id, model=Coach, profile_id=coach_id, status=status)


@transaction.atomic
def set_member_status(*, actor_account_id: int, member_id: int, status: str) -> Member:
    return _set_profile_status(actor_account_id=actor_account_id, model=Member, profile_id=member_id, status=status)


@transaction.atomic
def assign_current_coach(*, actor_account_id: int, member_id: int, coach_id: int) -> Member:
    snapshot = Member.objects.filter(id=member_id).values("account_id", "current_coach_id").first()
    coach_ids = sorted({coach_id, *([snapshot["current_coach_id"]] if snapshot and snapshot["current_coach_id"] else [])})
    coach_accounts = list(Coach.objects.filter(id__in=coach_ids).values_list("account_id", flat=True))
    accounts = _locked_accounts(actor_account_id, snapshot["account_id"] if snapshot else None, *coach_accounts)
    _locked_roles(Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER)
    _owner(accounts, actor_account_id)
    coaches = {
        coach.id: coach for coach in locked_coaches(coach_ids=coach_ids)
    }
    member = _profile(Member, member_id)
    coach = coaches.get(coach_id)
    if coach is None:
        raise NotFoundError(details={"resource": "coach", "id": coach_id})
    old_id = snapshot["current_coach_id"] if snapshot else None
    if member.current_coach_id != old_id:
        raise ConflictError(code="member_assignment_changed", message="会员当前教练已变化。")
    if member.status != Member.Status.ACTIVE or coach.status != Coach.Status.ACTIVE:
        raise ConflictError(code="profile_inactive", message="人员档案当前不可用。")
    if member.account_id is None or coach.account_id is None:
        raise ConflictError(code="profile_account_required", message="人员档案必须先绑定账号。")
    member_account = accounts.get(member.account_id)
    coach_account = accounts.get(coach.account_id)
    if member_account is None or coach_account is None or not member_account.is_active or not coach_account.is_active:
        raise ConflictError(code="profile_account_inactive", message="人员档案绑定账号当前不可用。")
    if Role.Code.MEMBER not in _role_codes(member_account) or Role.Code.COACH not in _role_codes(coach_account):
        raise ConflictError(code="profile_role_required", message="人员档案绑定账号缺少对应角色。")
    if old_id == coach_id:
        return member
    if old_id is not None:
        require_unfinished_course_selector(
            operation="change_member_coach",
            target_type="member",
            target_id=member.id,
        )
    member.current_coach = coach
    member.save(update_fields=["current_coach", "updated_at"])
    return member


@transaction.atomic
def unassign_current_coach(*, actor_account_id: int, member_id: int) -> Member:
    snapshot = Member.objects.filter(id=member_id).values("account_id", "current_coach_id").first()
    old_id = snapshot["current_coach_id"] if snapshot else None
    coach_account_id = Coach.objects.filter(id=old_id).values_list("account_id", flat=True).first() if old_id else None
    accounts = _locked_accounts(actor_account_id, snapshot["account_id"] if snapshot else None, coach_account_id)
    _locked_roles(Role.Code.OWNER, Role.Code.COACH, Role.Code.MEMBER)
    _owner(accounts, actor_account_id)
    if old_id:
        locked_coaches(coach_ids=[old_id])
    member = _profile(Member, member_id)
    if member.current_coach_id != old_id:
        raise ConflictError(code="member_assignment_changed", message="会员当前教练已变化。")
    if old_id is None:
        return member
    if member.status != Member.Status.ACTIVE:
        raise ConflictError(code="profile_inactive", message="人员档案当前不可用。")
    require_unfinished_course_selector(
        operation="unassign_member_coach",
        target_type="member",
        target_id=member.id,
    )
    member.current_coach = None
    member.save(update_fields=["current_coach", "updated_at"])
    return member
