"""Private local-development storage adapter with short-lived signed reads."""

from datetime import timedelta
from pathlib import Path
import os
import re
import uuid
from urllib.parse import quote

from django.core import signing
from django.utils import timezone

from application.ports import TemporaryAccess


_KEY = re.compile(r"^(?:(?:training-records|courses|class-records|class-thumbnails)/[1-9][0-9]*|media-(?:references|thumbnails))/[0-9a-f]{32}$")
TOKEN_SALT = "newyoga.private-media.v1"


class LocalFileStorage:
    def __init__(self, root: Path, *, max_file_bytes: int, max_ttl_seconds: int):
        self._root = Path(root).resolve()
        self._max_file_bytes = max_file_bytes
        self._max_ttl_seconds = max_ttl_seconds

    def _path(self, storage_key: str) -> Path:
        if not isinstance(storage_key, str) or not _KEY.fullmatch(storage_key):
            raise ValueError("Invalid media storage key.")
        path = (self._root / storage_key).resolve()
        if self._root not in path.parents:
            raise ValueError("Invalid media storage key.")
        return path

    def put(self, *, storage_key, stream, size, content_type) -> None:
        if type(size) is not int or not 0 < size <= self._max_file_bytes:
            raise ValueError("Invalid media object size.")
        path = self._path(storage_key)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        written = 0
        try:
            with temporary.open("xb") as target:
                while True:
                    chunk = stream.read(64 * 1024)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > size or written > self._max_file_bytes:
                        raise ValueError("Invalid media object size.")
                    target.write(chunk)
            if written != size:
                raise ValueError("Invalid media object size.")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def delete(self, *, storage_key) -> None:
        self._path(storage_key).unlink(missing_ok=True)

    def temporary_get_url(self, *, storage_key, ttl_seconds) -> TemporaryAccess:
        path = self._path(storage_key)
        if not path.is_file():
            raise FileNotFoundError(storage_key)
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= self._max_ttl_seconds:
            raise ValueError("Invalid temporary URL lifetime.")
        token = signing.dumps({"storage_key": storage_key}, salt=TOKEN_SALT, compress=True)
        now = timezone.now()
        return TemporaryAccess(
            access_url=f"/api/media/content/?token={quote(token, safe='')}",
            expires_at=now + timedelta(seconds=ttl_seconds),
        )

    def open(self, storage_key: str):
        return self._path(storage_key).open("rb")
