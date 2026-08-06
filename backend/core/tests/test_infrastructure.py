import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management import call_command
from django.db import close_old_connections, connection
from django.utils import timezone

from apps.accounts.models import User
from apps.courses.models import CourseSchedule
from apps.courses.services import create_booking
from apps.members.models import MembershipTransaction, StudentProfile
from core.exceptions import ContractAPIException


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


@integration_only
@pytest.mark.django_db(transaction=True)
def test_concurrent_count_card_booking_never_goes_negative(settings):
    settings.DEBUG = True
    call_command('seed_demo_data', verbosity=0)
    student = User.objects.get(phone='13910000011')
    profile = StudentProfile.objects.get(user=student)
    profile.member_card_balance = 1
    profile.save(update_fields=['member_card_balance', 'updated_at'])
    schedule_ids = list(
        CourseSchedule.objects.filter(
            company=student.company,
            status='published',
            course_date__gte=timezone.localdate(),
        )
        .order_by('course_date', 'id')
        .values_list('id', flat=True)[:2]
    )
    assert len(schedule_ids) == 2

    def attempt(schedule_id):
        close_old_connections()
        try:
            create_booking(schedule_id, student.id, student.company_id)
            return 'created'
        except ContractAPIException:
            return 'rejected'
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(attempt, schedule_ids))

    profile.refresh_from_db()
    assert sorted(outcomes) == ['created', 'rejected']
    assert profile.member_card_balance == 0
    assert MembershipTransaction.objects.filter(
        profile=profile,
        kind='booking_debit',
    ).count() == 1
