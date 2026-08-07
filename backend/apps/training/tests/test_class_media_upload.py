"""Security and ownership coverage for class-record media uploads."""

import base64
import shutil
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.training.models import ClassMedia, ClassRecord, UploadedMediaAsset
from core.constants import UserRole


pytestmark = pytest.mark.django_db


PNG_1X1 = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYPgPAAEDAQAI'
    'icLsAAAAAElFTkSuQmCC'
)
CORRUPTED_PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/'
    'o9M4AAAAAElFTkSuQmCC'
)


@pytest.fixture
def test_media_root():
    """Keep test uploads in the workspace's disposable D-drive directory."""
    media_root = (
        Path(settings.BASE_DIR).parent
        / '.tmp'
        / f'class-media-test-{uuid4()}'
    )
    media_root.mkdir(parents=True)
    with override_settings(MEDIA_ROOT=media_root):
        yield media_root
    shutil.rmtree(media_root)


def _draft_record(company, store, student, trainer):
    return ClassRecord.objects.create(
        company=company,
        store=store,
        student=student,
        trainer=trainer,
        class_date=timezone.localdate(),
        theme='媒体上传测试',
    )


def _image_upload():
    return SimpleUploadedFile(
        'evidence.png',
        PNG_1X1,
        content_type='image/png',
    )


def test_trainer_can_upload_and_attach_own_image(
    api_client,
    test_company,
    test_store,
    trainer_user,
    student_user,
    test_media_root,
):
    record = _draft_record(
        test_company,
        test_store,
        student_user,
        trainer_user,
    )
    api_client.force_authenticate(trainer_user)

    upload_response = api_client.post(
        '/api/upload/',
        {'file': _image_upload(), 'media_type': 'image'},
        format='multipart',
    )

    assert upload_response.status_code == 201
    upload_data = upload_response.data['data']
    asset = UploadedMediaAsset.objects.get(file_url=upload_data['file_url'])
    assert asset.uploader_id == trainer_user.id
    assert asset.thumbnail_url == upload_data['thumbnail_url']

    attach_response = api_client.post(
        f'/api/class-records/{record.id}/media/',
        {
            'media_type': 'image',
            'file_url': upload_data['file_url'],
            'thumbnail_url': upload_data['thumbnail_url'],
            'caption': '训练证据',
        },
        format='json',
    )

    assert attach_response.status_code == 201
    media = ClassMedia.objects.get(pk=attach_response.data['data']['id'])
    assert media.class_record_id == record.id
    assert media.upload_asset_id == asset.id


def test_trainer_can_list_class_records(
    api_client,
    trainer_user,
):
    api_client.force_authenticate(trainer_user)

    response = api_client.get('/api/class-records/')

    assert response.status_code == 200


def test_trainer_cannot_attach_another_trainers_upload(
    api_client,
    test_company,
    test_store,
    trainer_user,
    student_user,
    test_media_root,
):
    api_client.force_authenticate(trainer_user)
    upload_response = api_client.post(
        '/api/upload/',
        {'file': _image_upload(), 'media_type': 'image'},
        format='multipart',
    )
    assert upload_response.status_code == 201

    another_trainer = User.objects.create_user(
        phone='13940000009',
        password='TestPass123!',
        name='Trainer B',
        role=UserRole.TRAINER,
        company=test_company,
        store=test_store,
    )
    record = _draft_record(
        test_company,
        test_store,
        student_user,
        another_trainer,
    )
    api_client.force_authenticate(another_trainer)

    attach_response = api_client.post(
        f'/api/class-records/{record.id}/media/',
        {
            'media_type': 'image',
            'file_url': upload_response.data['data']['file_url'],
        },
        format='json',
    )

    assert attach_response.status_code == 400
    assert attach_response.data['code'] == 'VALIDATION_ERROR'
    assert 'file_url' in attach_response.data['errors']


def test_trainer_cannot_attach_cross_company_upload(
    api_client,
    test_company,
    test_store,
    trainer_user,
    student_user,
    test_media_root,
):
    api_client.force_authenticate(trainer_user)
    upload_response = api_client.post(
        '/api/upload/',
        {'file': _image_upload(), 'media_type': 'image'},
        format='multipart',
    )
    assert upload_response.status_code == 201

    today = timezone.localdate()
    other_company = type(test_company).objects.create(
        name='Media Tenant B',
        contact_person='B',
        contact_phone='13942000000',
        contract_start=today,
        contract_end=today + timedelta(days=365),
    )
    other_store = type(test_store).objects.create(
        company=other_company,
        name='Media Store B',
        address='B Road',
        phone='021-42000000',
        business_hours='08:00-22:00',
    )
    other_trainer = User.objects.create_user(
        phone='13942000001',
        password='TestPass123!',
        name='Media Trainer B',
        role=UserRole.TRAINER,
        company=other_company,
        store=other_store,
    )
    other_student = User.objects.create_user(
        phone='13942000002',
        password='TestPass123!',
        name='Media Student B',
        role=UserRole.STUDENT,
        company=other_company,
        store=other_store,
    )
    foreign_record = _draft_record(
        other_company,
        other_store,
        other_student,
        other_trainer,
    )
    api_client.force_authenticate(other_trainer)

    # Asset still scoped to company A uploader URL; foreign trainer cannot reuse it.
    attach_response = api_client.post(
        f'/api/class-records/{foreign_record.id}/media/',
        {
            'media_type': 'image',
            'file_url': upload_response.data['data']['file_url'],
        },
        format='json',
    )

    assert attach_response.status_code == 400
    assert not ClassMedia.objects.filter(class_record=foreign_record).exists()


def test_non_trainer_cannot_upload_class_media(
    api_client,
    company_admin_user,
    test_media_root,
):
    api_client.force_authenticate(company_admin_user)

    response = api_client.post(
        '/api/upload/',
        {'file': _image_upload(), 'media_type': 'image'},
        format='multipart',
    )

    assert response.status_code == 403
    assert UploadedMediaAsset.objects.count() == 0


def test_upload_reports_wrong_content_type_clearly(
    api_client,
    trainer_user,
):
    api_client.force_authenticate(trainer_user)

    response = api_client.generic(
        'POST',
        '/api/upload/',
        b'not-json',
        content_type='application/json',
    )

    assert response.status_code == 415
    assert response.data['code'] == 'UNSUPPORTED_MEDIA_TYPE'


def test_upload_rejects_png_with_invalid_crc(
    api_client,
    trainer_user,
    test_media_root,
):
    api_client.force_authenticate(trainer_user)

    response = api_client.post(
        '/api/upload/',
        {
            'file': SimpleUploadedFile(
                'corrupted.png',
                CORRUPTED_PNG,
                content_type='image/png',
            ),
            'media_type': 'image',
        },
        format='multipart',
    )

    assert response.status_code == 400
    assert response.data['code'] == 'VALIDATION_ERROR'
    assert 'file' in response.data['errors']
    assert UploadedMediaAsset.objects.count() == 0
