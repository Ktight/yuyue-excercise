"""PostgreSQL-only proof that per-account alert receipt writes serialize."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import close_old_connections, connection

from application.commands.v2_alerts import mark_alert_read
from application.queries.v2_analytics import derive_alerts
from apps.analytics.models import AlertReceipt
from tests.test_v2_dashboard_alert_api import _configure_all_alerts


pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(connection.vendor != "postgresql", reason="需要 PostgreSQL 行锁语义"),
]


def test_concurrent_read_receipts_keep_one_account_key_row():
    _, _, trainer, _, _, _ = _configure_all_alerts()
    alert_key = derive_alerts(trainer)[0]["key"]
    barrier = Barrier(2)

    def execute():
        close_old_connections()
        barrier.wait(timeout=10)
        try:
            return mark_alert_read(actor_account_id=trainer.id, alert_key=alert_key).id
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as pool:
        receipt_ids = list(pool.map(lambda _: execute(), range(2)))

    assert receipt_ids[0] == receipt_ids[1]
    assert AlertReceipt.objects.filter(account=trainer, alert_key=alert_key).count() == 1
