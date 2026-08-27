import pytest
from django.core.exceptions import ImproperlyConfigured

from config.media_storage import load_media_storage_config


REQUIRED = {
    "MEDIA_S3_ENDPOINT_URL": "http://minio:9000",
    "MEDIA_S3_PUBLIC_ENDPOINT_URL": "http://127.0.0.1:59000",
    "MEDIA_S3_REGION": "us-east-1",
    "MEDIA_S3_ACCESS_KEY_ID": "local-access",
    "MEDIA_S3_SECRET_ACCESS_KEY": "local-secret",
    "MEDIA_S3_BUCKET": "newyoga-media",
}


def test_media_storage_can_be_disabled_but_limits_have_conservative_defaults():
    config = load_media_storage_config({})

    assert config.enabled is False
    assert config.allowed_mime_types == (
        "image/jpeg", "image/png", "image/webp", "video/mp4", "video/quicktime",
    )
    assert config.max_file_bytes == 100 * 1024 * 1024
    assert config.max_items_per_record == 20
    assert config.get_url_ttl_seconds == 300


def test_complete_media_storage_configuration_is_exact():
    config = load_media_storage_config(REQUIRED)

    assert config.enabled is True
    assert config.endpoint_url == "http://minio:9000"
    assert config.public_endpoint_url == "http://127.0.0.1:59000"
    assert config.bucket == "newyoga-media"


@pytest.mark.parametrize(
    "changes",
    [
        {"MEDIA_S3_SECRET_ACCESS_KEY": ""},
        {"MEDIA_S3_BUCKET": "Bad_Bucket"},
        {"MEDIA_S3_ENDPOINT_URL": "file:///tmp/objects"},
        {"MEDIA_S3_ENDPOINT_URL": "http://minio:99999"},
        {"MEDIA_S3_PUBLIC_ENDPOINT_URL": "http://127.0.0.1:0"},
        {"MEDIA_MAX_FILE_BYTES": "0"},
        {"MEDIA_MAX_ITEMS_PER_RECORD": "-1"},
        {"MEDIA_GET_URL_TTL_SECONDS": "604801"},
        {"MEDIA_ALLOWED_MIME_TYPES": "image/jpeg,application/pdf"},
    ],
)
def test_partial_or_invalid_media_storage_configuration_fails_closed(changes):
    values = {**REQUIRED, **changes}
    with pytest.raises(ImproperlyConfigured):
        load_media_storage_config(values)
