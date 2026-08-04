import os
from uuid import uuid4

import pytest
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import connection


integration_only = pytest.mark.skipif(
    os.environ.get('CI_INFRA_INTEGRATION') != '1',
    reason='requires CI PostgreSQL, Redis and S3-compatible services',
)


@integration_only
@pytest.mark.django_db
def test_postgresql_18_and_redis_are_real_services():
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('server_version_num')::integer")
        server_version = cursor.fetchone()[0]
    assert connection.vendor == 'postgresql'
    assert 180000 <= server_version < 190000

    key = f'infra:{uuid4()}'
    cache.set(key, 'redis-ok', timeout=30)
    assert cache.get(key) == 'redis-ok'
    cache.delete(key)


@integration_only
def test_s3_compatible_object_storage_round_trip():
    import boto3
    from botocore.exceptions import ClientError

    endpoint = os.environ['OBJECT_STORAGE_ENDPOINT_URL']
    bucket = os.environ['OBJECT_STORAGE_BUCKET']
    client = boto3.client(
        's3',
        endpoint_url=endpoint,
        aws_access_key_id=os.environ['OBJECT_STORAGE_ACCESS_KEY'],
        aws_secret_access_key=os.environ['OBJECT_STORAGE_SECRET_KEY'],
        region_name=os.environ.get('OBJECT_STORAGE_REGION', 'us-east-1'),
    )
    try:
        client.create_bucket(Bucket=bucket)
    except ClientError as exc:
        if exc.response.get('Error', {}).get('Code') not in {
            'BucketAlreadyExists',
            'BucketAlreadyOwnedByYou',
        }:
            raise

    name = f'ci/infrastructure/{uuid4()}.txt'
    saved_name = default_storage.save(name, ContentFile(b'object-storage-ok'))
    try:
        assert default_storage.exists(saved_name)
        with default_storage.open(saved_name, 'rb') as stored:
            assert stored.read() == b'object-storage-ok'
        assert default_storage.url(saved_name).startswith(
            f'{endpoint.rstrip("/")}/{bucket}/'
        )
    finally:
        default_storage.delete(saved_name)
