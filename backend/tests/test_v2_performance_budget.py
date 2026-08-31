import math
from time import perf_counter

import pytest
from django.test import override_settings

from tests.test_v2_dashboard_alert_api import _client as dashboard_client
from tests.test_v2_dashboard_alert_api import _phase11_fixture
from tests.test_v2_scheduling_commands import v2_fixture
from tests.test_v2_student_journey_api import _client as student_client


pytestmark = pytest.mark.django_db
P95_BUDGET_SECONDS = 0.200


def _assert_hot_p95_under_budget(client, path: str, *, samples: int = 12):
    warmup = client.get(path)
    assert warmup.status_code == 200

    durations = []
    for _ in range(samples):
        started = perf_counter()
        response = client.get(path)
        durations.append(perf_counter() - started)
        assert response.status_code == 200

    durations.sort()
    p95 = durations[math.ceil(len(durations) * 0.95) - 1]
    assert p95 < P95_BUDGET_SECONDS, {
        "path": path,
        "p95_ms": round(p95 * 1000, 2),
        "budget_ms": P95_BUDGET_SECONDS * 1000,
        "samples_ms": [round(value * 1000, 2) for value in durations],
    }


@override_settings(DEBUG=False)
def test_student_schedule_and_booking_reads_have_a_sub_200ms_hot_p95():
    _, _, _, _, account, _, _, _ = v2_fixture()
    client = student_client(account)

    _assert_hot_p95_under_budget(client, "/api/schedules/?available=true")
    _assert_hot_p95_under_budget(client, "/api/bookings/")


@override_settings(DEBUG=False)
def test_management_dashboard_has_a_sub_200ms_hot_p95():
    _, _, admin, _, _, _, _, _, _ = _phase11_fixture()

    _assert_hot_p95_under_budget(dashboard_client(admin), "/api/dashboard/")
