from dataclasses import replace
from datetime import datetime, timezone
from io import BytesIO
import os
import traceback
from urllib.error import HTTPError
from urllib.request import urlopen
from uuid import uuid4

import pytest
import boto3
from botocore.exceptions import ClientError, EndpointConnectionError

from application.ports import StorageUnavailableError
from config.media_storage import load_media_storage_config
from infrastructure.storage.s3 import S3FileStorage


KEY = "training-records/7/0123456789abcdef0123456789abcdef"
CONFIG = load_media_storage_config({
    "MEDIA_S3_ENDPOINT_URL": "http://minio:9000",
    "MEDIA_S3_PUBLIC_ENDPOINT_URL": "https://media.example.test",
    "MEDIA_S3_REGION": "us-east-1",
    "MEDIA_S3_ACCESS_KEY_ID": "access",
    "MEDIA_S3_SECRET_ACCESS_KEY": "secret",
    "MEDIA_S3_BUCKET": "newyoga-media",
})


class ObservableS3:
    def __init__(self):
        self.calls = []
        self.failure = None

    def put_object(self, **kwargs):
        self.calls.append(("put", kwargs))
        if self.failure:
            raise self.failure

    def delete_object(self, **kwargs):
        self.calls.append(("delete", kwargs))
        if self.failure:
            raise self.failure

    def head_object(self, **kwargs):
        self.calls.append(("head", kwargs))
        if self.failure:
            raise self.failure
        return {"ContentLength": 10}

    def generate_presigned_url(self, operation, Params, ExpiresIn):
        self.calls.append(("presign", operation, Params, ExpiresIn))
        if self.failure:
            raise self.failure
        return f"https://media.example.test/{Params['Bucket']}/{Params['Key']}?signed=1"


def adapter(client=None, public=None):
    now = datetime(2026, 8, 11, 12, 0, tzinfo=timezone.utc)
    return S3FileStorage(CONFIG, client=client or ObservableS3(),
                         public_client=public or client or ObservableS3(), clock=lambda: now)


def test_adapter_streams_put_presigns_with_public_client_and_deletes_idempotently():
    internal, public = ObservableS3(), ObservableS3()
    storage = adapter(internal, public)
    stream = BytesIO(b"jpeg-bytes")

    storage.put(storage_key=KEY, stream=stream, size=10, content_type="image/jpeg")
    access = storage.temporary_get_url(storage_key=KEY, ttl_seconds=300)
    storage.delete(storage_key=KEY)

    put = internal.calls[0][1]
    assert (put["Bucket"], put["Key"], put["Body"], put["ContentLength"], put["ContentType"]) == (
        "newyoga-media", KEY, stream, 10, "image/jpeg",
    )
    assert internal.calls[1] == ("head", {"Bucket": "newyoga-media", "Key": KEY})
    assert public.calls == [("presign", "get_object", {"Bucket": "newyoga-media", "Key": KEY}, 300)]
    assert access.access_url.startswith("https://media.example.test/")
    assert "minio:9000" not in access.access_url and "secret" not in access.access_url
    assert access.expires_at == datetime(2026, 8, 11, 12, 5, tzinfo=timezone.utc)
    assert internal.calls[-1] == ("delete", {"Bucket": "newyoga-media", "Key": KEY})


@pytest.mark.parametrize("bad_key", [
    "../secret", "training-records/7/photo.jpg", "training-records/07/0123456789abcdef0123456789abcdef",
    "training-records/7/ABCDEF0123456789abcdef0123456789", "training-records/7//0123456789abcdef0123456789abcdef",
])
def test_invalid_keys_are_rejected_before_the_sdk(bad_key):
    client = ObservableS3(); storage = adapter(client)
    with pytest.raises(ValueError):
        storage.delete(storage_key=bad_key)
    assert client.calls == []


@pytest.mark.parametrize("operation", ["put", "delete", "presign"])
def test_sdk_failures_map_to_stable_safe_storage_error(operation):
    internal, public = ObservableS3(), ObservableS3()
    failure = EndpointConnectionError(endpoint_url="http://internal-secret:9000")
    (public if operation == "presign" else internal).failure = failure
    storage = adapter(internal, public)

    with pytest.raises(StorageUnavailableError) as caught:
        if operation == "put":
            storage.put(storage_key=KEY, stream=BytesIO(b"x"), size=1, content_type="image/jpeg")
        elif operation == "delete":
            storage.delete(storage_key=KEY)
        else:
            storage.temporary_get_url(storage_key=KEY, ttl_seconds=60)

    assert caught.value.operation == operation
    assert "internal-secret" not in str(caught.value)
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None
    rendered = "".join(traceback.format_exception(caught.value))
    assert "internal-secret" not in rendered


@pytest.mark.parametrize("code", ["NoSuchBucket", "NoSuchKey", "AccessDenied"])
def test_presign_checks_the_private_object_and_maps_bucket_key_auth_failures(code):
    internal, public = ObservableS3(), ObservableS3()
    internal.failure = ClientError(
        {"Error": {"Code": code, "Message": "sensitive endpoint detail"}},
        "HeadObject",
    )
    storage = adapter(internal, public)

    with pytest.raises(StorageUnavailableError) as caught:
        storage.temporary_get_url(storage_key=KEY, ttl_seconds=60)

    assert caught.value.operation == "presign"
    assert internal.calls == [("head", {"Bucket": "newyoga-media", "Key": KEY})]
    assert public.calls == []
    assert caught.value.__cause__ is caught.value.__context__ is None


def test_no_such_key_is_an_idempotent_delete_success():
    client = ObservableS3()
    client.failure = ClientError({"Error": {"Code": "NoSuchKey", "Message": "missing"}}, "DeleteObject")
    adapter(client).delete(storage_key=KEY)


@pytest.mark.skipif(os.environ.get("RUN_MINIO_INTEGRATION") != "1", reason="real MinIO is opt-in")
def test_real_private_minio_put_presign_and_idempotent_delete():
    config = load_media_storage_config(os.environ)
    storage = S3FileStorage(config)
    observer = boto3.client(
        "s3", endpoint_url=config.endpoint_url, region_name=config.region,
        aws_access_key_id=config.access_key_id, aws_secret_access_key=config.secret_access_key,
    )
    cases = (("image/jpeg", b"\xff\xd8\xff\xd9"), ("video/mp4", b"\x00\x00\x00\x18ftypmp42"))
    keys = [f"training-records/7/{uuid4().hex}" for _ in cases]

    cleanup_errors = []
    try:
        for key, (content_type, payload) in zip(keys, cases, strict=True):
            storage.put(storage_key=key, stream=BytesIO(payload), size=len(payload), content_type=content_type)
            with pytest.raises(HTTPError) as unsigned:
                urlopen(f"{config.public_endpoint_url}/{config.bucket}/{key}", timeout=5)
            assert unsigned.value.code in {401, 403}
            access = storage.temporary_get_url(storage_key=key, ttl_seconds=60)
            with urlopen(access.access_url, timeout=5) as response:
                assert response.read() == payload
            assert access.expires_at > datetime.now(timezone.utc)

        if os.environ.get("FORCE_MINIO_TEST_FAILURE") == "1":
            raise AssertionError("forced failure after real object creation")

        for key in keys:
            storage.delete(storage_key=key)
            storage.delete(storage_key=key)
            with pytest.raises(StorageUnavailableError) as missing:
                storage.temporary_get_url(storage_key=key, ttl_seconds=60)
            assert missing.value.operation == "presign"
    finally:
        for key in keys:
            try:
                storage.delete(storage_key=key)
            except Exception as error:  # cleanup must be reported independently
                cleanup_errors.append(f"delete:{type(error).__name__}")
        try:
            residue = observer.list_objects_v2(
                Bucket=config.bucket, Prefix="training-records/7/"
            ).get("Contents", [])
            residue = [item["Key"] for item in residue if item["Key"] in keys]
            if residue:
                cleanup_errors.append(f"residue:{len(residue)}")
        except Exception as error:
            cleanup_errors.append(f"observe:{type(error).__name__}")
        if os.environ.get("FORCE_MINIO_CLEANUP_FAILURE") == "1":
            cleanup_errors.append("forced-cleanup-failure")
        if cleanup_errors:
            raise AssertionError("real MinIO cleanup failed: " + ",".join(cleanup_errors))


@pytest.mark.skipif(os.environ.get("RUN_MINIO_INTEGRATION") != "1", reason="real MinIO is opt-in")
def test_real_minio_presign_fails_closed_for_missing_bucket_key_service_and_credentials():
    config = load_media_storage_config(os.environ)
    storage = S3FileStorage(config)
    key = f"training-records/8/{uuid4().hex}"
    payload = b"real-presign-readiness"
    storage.put(
        storage_key=key,
        stream=BytesIO(payload),
        size=len(payload),
        content_type="image/jpeg",
    )
    try:
        missing_key = f"training-records/8/{uuid4().hex}"
        variants = (
            (replace(config, bucket="missing-stage7-9876543210123"), key),
            (config, missing_key),
            (
                replace(
                    config,
                    endpoint_url="http://127.0.0.1:59999",
                    public_endpoint_url="http://127.0.0.1:59999",
                ),
                key,
            ),
            (
                replace(
                    config,
                    access_key_id="invalid-access",
                    secret_access_key="invalid-secret-value",
                ),
                key,
            ),
        )
        for bad_config, target_key in variants:
            with pytest.raises(StorageUnavailableError) as caught:
                S3FileStorage(bad_config).temporary_get_url(
                    storage_key=target_key,
                    ttl_seconds=60,
                )
            assert caught.value.operation == "presign"
            assert caught.value.__cause__ is caught.value.__context__ is None
            rendered = "".join(traceback.format_exception(caught.value))
            assert target_key not in rendered
            assert config.secret_access_key not in rendered
    finally:
        storage.delete(storage_key=key)
