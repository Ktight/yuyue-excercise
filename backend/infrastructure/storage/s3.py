"""S3-compatible private object storage adapter."""

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from re import compile as compile_re
from typing import BinaryIO

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError

from application.ports import StorageUnavailableError, TemporaryAccess
from config.media_storage import MediaStorageConfig


_KEY = compile_re(r"^(?:(?:training-records|courses|class-records|class-thumbnails)/[1-9][0-9]*|media-(?:references|thumbnails))/[0-9a-f]{32}$")


class S3FileStorage:
    def __init__(
        self,
        config: MediaStorageConfig,
        *,
        client=None,
        public_client=None,
        clock: Callable[[], datetime] | None = None,
    ):
        if not config.enabled:
            raise ValueError("Media storage is not configured.")
        self._config = config
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._client = client or self._build_client(config.endpoint_url)
        self._public_client = public_client or self._build_client(config.public_endpoint_url)

    def _build_client(self, endpoint_url: str):
        return boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=self._config.region,
            aws_access_key_id=self._config.access_key_id,
            aws_secret_access_key=self._config.secret_access_key,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=5,
                read_timeout=30,
                retries={"max_attempts": 3, "mode": "standard"},
            ),
        )

    @staticmethod
    def _validate_key(storage_key: str) -> None:
        if not isinstance(storage_key, str) or not _KEY.fullmatch(storage_key):
            raise ValueError("Invalid media storage key.")

    def put(
        self, *, storage_key: str, stream: BinaryIO, size: int, content_type: str
    ) -> None:
        self._validate_key(storage_key)
        if type(size) is not int or size < 0 or size > self._config.max_file_bytes:
            raise ValueError("Invalid media object size.")
        if content_type not in self._config.allowed_mime_types:
            raise ValueError("Unsupported media content type.")
        try:
            self._client.put_object(
                Bucket=self._config.bucket,
                Key=storage_key,
                Body=stream,
                ContentLength=size,
                ContentType=content_type,
            )
        except (BotoCoreError, ClientError):
            failed = True
        else:
            failed = False
        if failed:
            raise StorageUnavailableError(operation="put")

    def delete(self, *, storage_key: str) -> None:
        self._validate_key(storage_key)
        try:
            self._client.delete_object(Bucket=self._config.bucket, Key=storage_key)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in {"NoSuchKey", "404", "NotFound"}:
                return
            failed = True
        except BotoCoreError:
            failed = True
        else:
            failed = False
        if failed:
            raise StorageUnavailableError(operation="delete")

    def temporary_get_url(
        self, *, storage_key: str, ttl_seconds: int
    ) -> TemporaryAccess:
        self._validate_key(storage_key)
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= self._config.get_url_ttl_seconds:
            raise ValueError("Invalid temporary URL lifetime.")
        try:
            # Presigning is otherwise a local-only SDK operation. Verify the
            # configured private bucket and exact object through the internal
            # S3 endpoint before returning a URL that may be unusable.
            self._client.head_object(
                Bucket=self._config.bucket,
                Key=storage_key,
            )
            url = self._public_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._config.bucket, "Key": storage_key},
                ExpiresIn=ttl_seconds,
            )
        except (BotoCoreError, ClientError):
            failed = True
        else:
            failed = False
        if failed:
            raise StorageUnavailableError(operation="presign")
        now = self._clock()
        if now.tzinfo is None:
            raise ValueError("Storage clock must return an aware datetime.")
        return TemporaryAccess(access_url=url, expires_at=now + timedelta(seconds=ttl_seconds))
