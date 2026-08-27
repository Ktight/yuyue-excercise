from io import StringIO
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
import sys

import pytest
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone

from apps.accounts.models import Role
from apps.training.models import MediaStorageOperation
from tests.test_training_media_commands import context


pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def retry_command_roles():
    for code in Role.Code.values:
        Role.objects.get_or_create(code=code)


def test_retry_command_rejects_invalid_batch_before_building_storage():
    with pytest.raises(CommandError, match="batch-size must be positive"):
        call_command("retry_media_storage", batch_size=0)


def test_retry_command_fails_closed_when_storage_is_not_configured():
    disabled_storage = replace(settings.MEDIA_STORAGE, enabled=False)
    with override_settings(MEDIA_STORAGE=disabled_storage):
        with pytest.raises(CommandError, match="Media storage is not configured"):
            call_command("retry_media_storage", batch_size=1, stdout=StringIO())


def test_retry_command_runs_real_workflow_with_storage_only_faked_at_port(monkeypatch):
    _, _, _, _, record = context(520)
    operation = MediaStorageOperation.objects.create(
        operation_type="upload_cleanup",
        state="pending",
        record=record,
        storage_key="command-cleanup",
        next_attempt_at=timezone.now() - timedelta(seconds=1),
    )

    class FakeStorage:
        deleted = []

        def delete(self, *, storage_key):
            self.deleted.append(storage_key)

    fake = FakeStorage()
    monkeypatch.setitem(
        sys.modules,
        "infrastructure.storage.s3",
        SimpleNamespace(S3FileStorage=lambda config: fake),
    )
    output = StringIO()
    configured = replace(settings.MEDIA_STORAGE, enabled=True)
    with override_settings(MEDIA_STORAGE=configured):
        call_command("retry_media_storage", batch_size=1, stdout=output)

    assert fake.deleted == ["command-cleanup"]
    assert not MediaStorageOperation.objects.filter(id=operation.id).exists()
    assert "claimed=1 completed=1 failed=0" in output.getvalue()
