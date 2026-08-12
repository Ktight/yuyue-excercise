from dataclasses import dataclass
from datetime import datetime
from typing import BinaryIO, Protocol


@dataclass(frozen=True)
class TemporaryAccess:
    access_url: str
    expires_at: datetime


class StorageUnavailableError(RuntimeError):
    """Neutral, safe storage failure exposed at the application seam."""

    def __init__(self, *, operation: str):
        self.operation = operation
        super().__init__("Object storage is unavailable.")


class FileStoragePort(Protocol):
    """Vendor-neutral private object storage seam."""

    def put(
        self, *, storage_key: str, stream: BinaryIO, size: int, content_type: str
    ) -> None: ...

    def delete(self, *, storage_key: str) -> None: ...

    def temporary_get_url(
        self, *, storage_key: str, ttl_seconds: int
    ) -> TemporaryAccess: ...
