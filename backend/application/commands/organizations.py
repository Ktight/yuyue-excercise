from datetime import date
import uuid

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone

from application.errors import ConflictError, PermissionDenied, ValidationError
from application.integrity import matches_constraint
from apps.accounts.models import UserAccount
from apps.venues.models import Company, Room, Store


def _active_actor(actor_account_id: int) -> UserAccount:
    actor = UserAccount.objects.select_for_update().filter(id=actor_account_id).first()
    if actor is None or actor.status != UserAccount.Status.ACTIVE:
        raise PermissionDenied()
    return actor


def _model_validation(exc: DjangoValidationError) -> ValidationError:
    fields = {
        field: [{"code": "invalid", "message": message} for message in messages]
        for field, messages in exc.message_dict.items()
    }
    return ValidationError(details={"fields": fields})


@transaction.atomic
def create_company(
    *,
    actor_account_id: int,
    name: str,
    contact_name: str,
    contact_mobile: str,
    contract_starts_on: date,
    contract_ends_on: date,
    registration_slug: str | None = None,
) -> Company:
    actor = _active_actor(actor_account_id)
    if actor.platform_role != UserAccount.PlatformRole.SUPER_ADMIN:
        raise PermissionDenied()
    company = Company(
        name=name.strip(),
        registration_slug=(registration_slug or f"company-{uuid.uuid4().hex[:16]}").strip().lower(),
        contact_name=contact_name.strip(),
        contact_mobile=contact_mobile.strip(),
        contract_starts_on=contract_starts_on,
        contract_ends_on=contract_ends_on,
        status=Company.Status.DISABLED,
    )
    try:
        company.full_clean()
        company.save()
    except DjangoValidationError as exc:
        raise _model_validation(exc) from None
    except IntegrityError as exc:
        if matches_constraint(
            exc,
            postgres_names={"venues_company_name_key"},
            sqlite_messages={"UNIQUE constraint failed: venues_company.name"},
        ):
            raise ConflictError(code="company_name_conflict", message="公司名称已被使用。") from None
        if matches_constraint(
            exc,
            postgres_names={"venues_company_registration_slug_key"},
            sqlite_messages={"UNIQUE constraint failed: venues_company.registration_slug"},
        ):
            raise ConflictError(code="company_registration_slug_conflict", message="公司注册标识已被使用。") from None
        raise
    return company


@transaction.atomic
def create_store(
    *, actor_account_id: int, name: str, address: str,
    contact_mobile: str, business_hours: str, weekly_business_hours: dict, status: str,
    company_id: int | None = None,
) -> Store:
    actor = _active_actor(actor_account_id)
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        target_company_id = company_id
    elif actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        if company_id not in (None, actor.company_id):
            raise PermissionDenied()
        target_company_id = actor.company_id
    else:
        raise PermissionDenied()
    company = Company.objects.select_for_update().filter(id=target_company_id).first()
    if company is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "company", "id": target_company_id})
    store = Store(
        company=company, name=name.strip(), address=address.strip(),
        contact_mobile=contact_mobile.strip(), business_hours=business_hours.strip(),
        weekly_business_hours=weekly_business_hours, status=status,
    )
    try:
        store.full_clean()
        store.save()
    except DjangoValidationError as exc:
        raise _model_validation(exc) from None
    except IntegrityError as exc:
        if not matches_constraint(
            exc,
            postgres_names={"venues_store_company_name_uniq"},
            sqlite_messages={"UNIQUE constraint failed: venues_store.company_id, venues_store.name"},
        ):
            raise
        raise ConflictError(code="store_name_conflict", message="该公司已存在同名门店。") from None
    return store


@transaction.atomic
def create_room(
    *, actor_account_id: int, store_id: int, name: str, capacity: int,
    facilities: list, status: str,
) -> Room:
    actor = _active_actor(actor_account_id)
    store = Store.objects.select_for_update().filter(id=store_id).first()
    if store is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "store", "id": store_id})
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        pass
    elif actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN:
        if store.company_id != actor.company_id:
            raise PermissionDenied()
    elif actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER:
        if store.id != actor.primary_store_id:
            raise PermissionDenied()
    else:
        raise PermissionDenied()
    room = Room(store=store, name=name.strip(), capacity=capacity, facilities=facilities, status=status)
    try:
        room.full_clean()
        room.save()
    except DjangoValidationError as exc:
        raise _model_validation(exc) from None
    except IntegrityError as exc:
        if not matches_constraint(
            exc,
            postgres_names={"venues_room_store_name_uniq"},
            sqlite_messages={"UNIQUE constraint failed: venues_room.store_id, venues_room.name"},
        ):
            raise
        raise ConflictError(code="room_name_conflict", message="该门店已存在同名教室。") from None
    return room


@transaction.atomic
def update_company(*, actor_account_id: int, company_id: int, values: dict) -> Company:
    actor = _active_actor(actor_account_id)
    if actor.platform_role != UserAccount.PlatformRole.SUPER_ADMIN:
        raise PermissionDenied()
    company = Company.objects.select_for_update().filter(id=company_id).first()
    if company is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "company", "id": company_id})
    unfinished = company.course_schedules.select_for_update().exclude(status__in=["cancelled", "completed"])
    if values.get("status") == Company.Status.DISABLED and unfinished.exists():
        raise ConflictError(code="company_has_unfinished_schedules", message="公司存在未结束场次，不能停用。")
    contract_starts_on = values.get("contract_starts_on", company.contract_starts_on)
    contract_ends_on = values.get("contract_ends_on", company.contract_ends_on)
    if unfinished.filter(starts_at__date__lt=contract_starts_on).exists() or unfinished.filter(starts_at__date__gt=contract_ends_on).exists():
        raise ConflictError(code="company_contract_excludes_schedules", message="合同日期不能排除已有未结束场次。")
    if values.get("status") == Company.Status.ACTIVE and company.status != Company.Status.ACTIVE:
        today = timezone.localdate()
        if not (contract_starts_on <= today <= contract_ends_on):
            raise ConflictError(code="company_contract_not_active", message="公司合同当日不在有效期内。")
        has_admin = company.accounts.select_for_update().filter(
            platform_role=UserAccount.PlatformRole.COMPANY_ADMIN,
            status=UserAccount.Status.ACTIVE,
        ).exists()
        if not has_admin:
            raise ConflictError(code="company_admin_required", message="启用公司前必须配置正常公司管理员。")
        if company.first_activated_at is None:
            company.first_activated_at = timezone.now()
    for field, value in values.items():
        setattr(company, field, value.strip() if isinstance(value, str) else value)
    try:
        company.full_clean()
        company.save()
    except DjangoValidationError as exc:
        raise _model_validation(exc) from None
    except IntegrityError as exc:
        if not matches_constraint(
            exc,
            postgres_names={"venues_company_name_key"},
            sqlite_messages={"UNIQUE constraint failed: venues_company.name"},
        ):
            raise
        raise ConflictError(code="company_name_conflict", message="公司名称已被使用。") from None
    return company


@transaction.atomic
def delete_company(*, actor_account_id: int, company_id: int) -> None:
    actor = _active_actor(actor_account_id)
    if actor.platform_role != UserAccount.PlatformRole.SUPER_ADMIN:
        raise PermissionDenied()
    company = Company.objects.select_for_update().filter(id=company_id).first()
    if company is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "company", "id": company_id})
    if company.status != Company.Status.DISABLED or company.first_activated_at is not None:
        raise ConflictError(code="company_delete_not_allowed", message="只有从未启用的停用公司可以删除。")
    try:
        company.delete()
    except ProtectedError:
        raise ConflictError(code="company_has_history", message="公司已有下级或历史数据，只能停用。") from None


def _store_writer(actor: UserAccount, store: Store) -> None:
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN and actor.company_id == store.company_id:
        return
    raise PermissionDenied()


@transaction.atomic
def update_store(*, actor_account_id: int, store_id: int, values: dict) -> Store:
    actor = _active_actor(actor_account_id)
    store = Store.objects.select_for_update().filter(id=store_id).first()
    if store is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "store", "id": store_id})
    _store_writer(actor, store)
    if values.get("status") == Store.Status.DISABLED and store.course_schedules.exclude(status__in=["cancelled", "completed"]).exists():
        raise ConflictError(code="store_has_unfinished_schedules", message="门店存在未结束场次，不能停用。")
    if "weekly_business_hours" in values:
        weekly = values["weekly_business_hours"]
        for schedule in store.course_schedules.select_for_update().exclude(status__in=["cancelled", "completed"]):
            local_start = timezone.localtime(schedule.starts_at)
            local_end = timezone.localtime(schedule.ends_at)
            if local_start.date() != local_end.date():
                raise ConflictError(code="business_hours_exclude_schedules", message="新营业时段不能排除已有未结束场次。")
            weekday = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[local_start.weekday()]
            start_text, end_text = local_start.strftime("%H:%M"), local_end.strftime("%H:%M")
            if not any(slot["start"] <= start_text and end_text <= slot["end"] for slot in weekly.get(weekday, [])):
                raise ConflictError(code="business_hours_exclude_schedules", message="新营业时段不能排除已有未结束场次。")
    for field, value in values.items():
        setattr(store, field, value.strip() if isinstance(value, str) else value)
    try:
        store.full_clean()
        store.save()
    except DjangoValidationError as exc:
        raise _model_validation(exc) from None
    except IntegrityError as exc:
        if not matches_constraint(
            exc,
            postgres_names={"venues_store_company_name_uniq"},
            sqlite_messages={"UNIQUE constraint failed: venues_store.company_id, venues_store.name"},
        ):
            raise
        raise ConflictError(code="store_name_conflict", message="该公司已存在同名门店。") from None
    return store


@transaction.atomic
def delete_store(*, actor_account_id: int, store_id: int) -> None:
    actor = _active_actor(actor_account_id)
    store = Store.objects.select_for_update().filter(id=store_id).first()
    if store is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "store", "id": store_id})
    _store_writer(actor, store)
    if store.status != Store.Status.DISABLED:
        raise ConflictError(code="store_must_be_disabled", message="删除门店前必须先停用。")
    try:
        store.delete()
    except ProtectedError:
        raise ConflictError(code="store_has_history", message="门店已有教室、账号或历史数据，只能停用。") from None


def _room_writer(actor: UserAccount, room: Room) -> None:
    if actor.platform_role == UserAccount.PlatformRole.SUPER_ADMIN:
        return
    if actor.platform_role == UserAccount.PlatformRole.COMPANY_ADMIN and actor.company_id == room.store.company_id:
        return
    if actor.platform_role == UserAccount.PlatformRole.STORE_MANAGER and actor.primary_store_id == room.store_id:
        return
    raise PermissionDenied()


@transaction.atomic
def update_room(*, actor_account_id: int, room_id: int, values: dict) -> Room:
    actor = _active_actor(actor_account_id)
    room = Room.objects.select_for_update().select_related("store").filter(id=room_id).first()
    if room is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "room", "id": room_id})
    _room_writer(actor, room)
    if values.get("status") == Room.Status.DISABLED and room.course_schedules.exclude(status__in=["cancelled", "completed"]).exists():
        raise ConflictError(code="room_has_unfinished_schedules", message="教室存在未结束场次，不能停用。")
    if "capacity" in values and room.course_schedules.select_for_update().exclude(
        status__in=["cancelled", "completed"],
    ).filter(capacity__gt=values["capacity"]).exists():
        raise ConflictError(code="room_capacity_below_schedule", message="教室容量不能低于已有未结束场次容量。")
    for field, value in values.items():
        setattr(room, field, value.strip() if isinstance(value, str) else value)
    try:
        room.full_clean()
        room.save()
    except DjangoValidationError as exc:
        raise _model_validation(exc) from None
    except IntegrityError as exc:
        if not matches_constraint(
            exc,
            postgres_names={"venues_room_store_name_uniq"},
            sqlite_messages={"UNIQUE constraint failed: venues_room.store_id, venues_room.name"},
        ):
            raise
        raise ConflictError(code="room_name_conflict", message="该门店已存在同名教室。") from None
    return room


@transaction.atomic
def delete_room(*, actor_account_id: int, room_id: int) -> None:
    actor = _active_actor(actor_account_id)
    room = Room.objects.select_for_update().select_related("store").filter(id=room_id).first()
    if room is None:
        from application.errors import NotFoundError
        raise NotFoundError(details={"resource": "room", "id": room_id})
    _room_writer(actor, room)
    if room.status != Room.Status.DISABLED:
        raise ConflictError(code="room_must_be_disabled", message="删除教室前必须先停用。")
    try:
        room.delete()
    except ProtectedError:
        raise ConflictError(code="room_has_history", message="教室已有历史数据，只能停用。") from None
