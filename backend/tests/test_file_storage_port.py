from datetime import datetime, timezone
from io import BytesIO

from application.ports import FileStoragePort, TemporaryAccess


class ObservableStorage:
    def __init__(self):
        self.puts = []
        self.deleted_keys = []

    def put(self, *, storage_key, stream, size, content_type) -> None:
        self.puts.append((storage_key, stream.read(), size, content_type))

    def delete(self, *, storage_key: str) -> None:
        self.deleted_keys.append(storage_key)

    def temporary_get_url(self, *, storage_key: str, ttl_seconds: int) -> TemporaryAccess:
        return TemporaryAccess(
            access_url=f"https://objects.example/{storage_key}?signed=1",
            expires_at=datetime(2026, 8, 11, 12, 5, tzinfo=timezone.utc),
        )


def test_file_storage_port_is_vendor_neutral_and_structural():
    storage: FileStoragePort = ObservableStorage()
    storage.put(
        storage_key="training-records/1/0123456789abcdef0123456789abcdef",
        stream=BytesIO(b"image"), size=5, content_type="image/jpeg",
    )
    access = storage.temporary_get_url(
        storage_key="training-records/1/0123456789abcdef0123456789abcdef",
        ttl_seconds=300,
    )
    storage.delete(storage_key="training-records/1/0123456789abcdef0123456789abcdef")

    assert storage.puts == [(
        "training-records/1/0123456789abcdef0123456789abcdef",
        b"image", 5, "image/jpeg",
    )]
    assert storage.deleted_keys == ["training-records/1/0123456789abcdef0123456789abcdef"]
    assert access == TemporaryAccess(
        access_url="https://objects.example/training-records/1/0123456789abcdef0123456789abcdef?signed=1",
        expires_at=datetime(2026, 8, 11, 12, 5, tzinfo=timezone.utc),
    )
