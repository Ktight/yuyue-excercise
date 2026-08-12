import pytest

from application.commands.training import request_delete_media
from application.errors import ConflictError
from tests.test_training_media_commands import ObservableStorage, add, context

pytestmark = pytest.mark.django_db


def test_fail_closed_storage_seam_keeps_the_only_cleanup_key():
    actor, _, _, _, record = context(943)
    media = add(actor, record, "stage5/keep")
    storage = ObservableStorage()
    with pytest.raises(ConflictError) as caught:
        request_delete_media(actor_account_id=actor.id, record_id=record.id,
                             media_id=media.id, storage=storage)
    assert caught.value.code == "media_storage_unavailable"
    media.refresh_from_db()
    assert media.storage_key == "stage5/keep"
    assert storage.deleted_keys == []
