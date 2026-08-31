from __future__ import annotations

from datetime import datetime

from django.db import transaction
from django.utils import timezone

from application.errors import ConflictError, NotFoundError
from application.queries.v2_analytics import derive_alerts, get_alerts
from apps.accounts.models import UserAccount
from apps.analytics.models import ALERT_KEY_PATTERN, AlertReceipt


def _lock_actor(account_id: int) -> UserAccount:
    try:
        return UserAccount.objects.select_for_update().get(id=account_id)
    except UserAccount.DoesNotExist as exc:
        raise NotFoundError(code="account_not_found") from exc


def _active_alert(actor: UserAccount, alert_key: str, now: datetime) -> dict:
    if not ALERT_KEY_PATTERN.fullmatch(alert_key or ""):
        raise NotFoundError(code="alert_not_active", message="提醒不存在或已失效。")
    item = next(
        (
            alert
            for alert in derive_alerts(actor, now=now, include_ignored=True)
            if alert["key"] == alert_key
        ),
        None,
    )
    if item is None:
        raise NotFoundError(code="alert_not_active", message="提醒不存在或已失效。")
    return item


@transaction.atomic
def mark_alert_read(
    *, actor_account_id: int, alert_key: str, now: datetime | None = None,
) -> AlertReceipt:
    now = now or timezone.now()
    actor = _lock_actor(actor_account_id)
    _active_alert(actor, alert_key, now)
    receipt = AlertReceipt.objects.select_for_update().filter(
        account=actor, alert_key=alert_key,
    ).first()
    if receipt is not None:
        if receipt.status == AlertReceipt.Status.IGNORED:
            raise ConflictError(
                code="alert_ignored",
                message="已忽略的提醒不能恢复为已读。",
            )
        return receipt
    receipt = AlertReceipt(
        account=actor, alert_key=alert_key, status=AlertReceipt.Status.READ,
    )
    receipt.full_clean()
    receipt.save(force_insert=True)
    return receipt


@transaction.atomic
def ignore_alert(
    *, actor_account_id: int, alert_key: str, now: datetime | None = None,
) -> AlertReceipt:
    now = now or timezone.now()
    actor = _lock_actor(actor_account_id)
    _active_alert(actor, alert_key, now)
    receipt = AlertReceipt.objects.select_for_update().filter(
        account=actor, alert_key=alert_key,
    ).first()
    if receipt is None:
        receipt = AlertReceipt(
            account=actor, alert_key=alert_key, status=AlertReceipt.Status.IGNORED,
        )
        receipt.full_clean()
        receipt.save(force_insert=True)
        return receipt
    if receipt.status == AlertReceipt.Status.IGNORED:
        return receipt
    receipt.status = AlertReceipt.Status.IGNORED
    receipt.full_clean()
    receipt.save(update_fields=["status", "disposed_at"])
    return receipt


@transaction.atomic
def mark_all_alerts_read(
    *, actor_account_id: int, now: datetime | None = None,
) -> dict:
    now = now or timezone.now()
    actor = _lock_actor(actor_account_id)
    active = derive_alerts(actor, now=now, include_ignored=True)
    keys = sorted(item["key"] for item in active)
    receipts = {
        item.alert_key: item
        for item in AlertReceipt.objects.select_for_update().filter(
            account=actor, alert_key__in=keys,
        )
    }
    updated_count = 0
    for key in keys:
        receipt = receipts.get(key)
        if receipt is None:
            receipt = AlertReceipt(
                account=actor, alert_key=key, status=AlertReceipt.Status.READ,
            )
            receipt.full_clean()
            receipt.save(force_insert=True)
            updated_count += 1
    payload = get_alerts(actor, disposition="all", now=now)
    payload["updated_count"] = updated_count
    return payload
