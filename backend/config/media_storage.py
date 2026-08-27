"""Strict, side-effect-free media storage configuration."""

from dataclasses import dataclass, field
from collections.abc import Mapping
import re
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured


DEFAULT_ALLOWED_MIME_TYPES = (
    "image/jpeg",
    "image/png",
    "image/webp",
    "video/mp4",
    "video/quicktime",
)
_REQUIRED = (
    "MEDIA_S3_ENDPOINT_URL",
    "MEDIA_S3_PUBLIC_ENDPOINT_URL",
    "MEDIA_S3_REGION",
    "MEDIA_S3_ACCESS_KEY_ID",
    "MEDIA_S3_SECRET_ACCESS_KEY",
    "MEDIA_S3_BUCKET",
)
_BUCKET_RE = re.compile(r"^(?=.{3,63}$)[a-z0-9](?:[a-z0-9.-]*[a-z0-9])$")


@dataclass(frozen=True)
class MediaStorageConfig:
    enabled: bool
    endpoint_url: str | None = None
    public_endpoint_url: str | None = None
    region: str | None = None
    access_key_id: str | None = field(default=None, repr=False)
    secret_access_key: str | None = field(default=None, repr=False)
    bucket: str | None = None
    allowed_mime_types: tuple[str, ...] = DEFAULT_ALLOWED_MIME_TYPES
    max_file_bytes: int = 100 * 1024 * 1024
    max_items_per_record: int = 20
    get_url_ttl_seconds: int = 300


def _positive_int(values: Mapping[str, str], name: str, default: int, maximum: int) -> int:
    raw = values.get(name, str(default)).strip()
    if not raw.isascii() or not raw.isdecimal():
        raise ImproperlyConfigured(f"{name} must be a positive canonical integer.")
    value = int(raw)
    if value < 1 or value > maximum:
        raise ImproperlyConfigured(f"{name} is outside the supported range.")
    return value


def _endpoint(value: str, name: str) -> str:
    parsed = urlparse(value)
    try:
        port = parsed.port
    except ValueError as error:
        raise ImproperlyConfigured(f"{name} contains an invalid port.") from None
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ImproperlyConfigured(f"{name} must be an HTTP(S) origin without credentials.")
    if port is not None and not 1 <= port <= 65535:
        raise ImproperlyConfigured(f"{name} contains an invalid port.")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ImproperlyConfigured(f"{name} must not contain a path, query, or fragment.")
    return value.rstrip("/")


def load_media_storage_config(values: Mapping[str, str]) -> MediaStorageConfig:
    present = {name: bool(values.get(name, "").strip()) for name in _REQUIRED}
    if any(present.values()) and not all(present.values()):
        missing = ", ".join(name for name, exists in present.items() if not exists)
        raise ImproperlyConfigured(f"Media storage configuration is incomplete: {missing}")

    allowed = tuple(
        item.strip() for item in values.get(
            "MEDIA_ALLOWED_MIME_TYPES", ",".join(DEFAULT_ALLOWED_MIME_TYPES)
        ).split(",") if item.strip()
    )
    if not allowed or len(set(allowed)) != len(allowed) or any(
        item not in DEFAULT_ALLOWED_MIME_TYPES for item in allowed
    ):
        raise ImproperlyConfigured("MEDIA_ALLOWED_MIME_TYPES contains an unsupported or duplicate value.")

    common = {
        "allowed_mime_types": allowed,
        "max_file_bytes": _positive_int(values, "MEDIA_MAX_FILE_BYTES", 100 * 1024 * 1024, 5 * 1024**3),
        "max_items_per_record": _positive_int(values, "MEDIA_MAX_ITEMS_PER_RECORD", 20, 1000),
        "get_url_ttl_seconds": _positive_int(values, "MEDIA_GET_URL_TTL_SECONDS", 300, 604800),
    }
    if not any(present.values()):
        return MediaStorageConfig(enabled=False, **common)

    bucket = values["MEDIA_S3_BUCKET"].strip()
    if not _BUCKET_RE.fullmatch(bucket) or ".." in bucket or re.fullmatch(r"\d+\.\d+\.\d+\.\d+", bucket):
        raise ImproperlyConfigured("MEDIA_S3_BUCKET is not a valid DNS-style bucket name.")
    return MediaStorageConfig(
        enabled=True,
        endpoint_url=_endpoint(values["MEDIA_S3_ENDPOINT_URL"].strip(), "MEDIA_S3_ENDPOINT_URL"),
        public_endpoint_url=_endpoint(values["MEDIA_S3_PUBLIC_ENDPOINT_URL"].strip(), "MEDIA_S3_PUBLIC_ENDPOINT_URL"),
        region=values["MEDIA_S3_REGION"].strip(),
        access_key_id=values["MEDIA_S3_ACCESS_KEY_ID"].strip(),
        secret_access_key=values["MEDIA_S3_SECRET_ACCESS_KEY"].strip(),
        bucket=bucket,
        **common,
    )
