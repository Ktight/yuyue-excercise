"""CI settings that require PostgreSQL and Redis instead of test doubles."""

import os

os.environ.setdefault(
    'DJANGO_SECRET_KEY',
    'ci-only-django-secret-not-for-production-1234567890',
)

from .base import *  # noqa: F403


DEBUG = False
ALLOWED_HOSTS = ['testserver', 'localhost', '127.0.0.1']
DATABASES['default']['CONN_MAX_AGE'] = 0  # noqa: F405

redis_url = os.environ.get('REDIS_URL', '').strip()
if not redis_url:
    raise ImproperlyConfigured('REDIS_URL is required by CI tests.')  # noqa: F405
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': redis_url,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'CONNECTION_POOL_KWARGS': {
                'protocol': int(os.environ.get('REDIS_PROTOCOL', '3')),
            },
        },
        'KEY_PREFIX': 'yuyuelian_ci',
        'TIMEOUT': 300,
    },
}

if os.environ.get('OBJECT_STORAGE_INTEGRATION') == '1':
    STORAGES = {
        'default': {
            'BACKEND': 'storages.backends.s3.S3Storage',
            'OPTIONS': {
                'access_key': os.environ['OBJECT_STORAGE_ACCESS_KEY'],
                'secret_key': os.environ['OBJECT_STORAGE_SECRET_KEY'],
                'bucket_name': os.environ['OBJECT_STORAGE_BUCKET'],
                'endpoint_url': os.environ['OBJECT_STORAGE_ENDPOINT_URL'],
                'region_name': os.environ.get(
                    'OBJECT_STORAGE_REGION',
                    'us-east-1',
                ),
                'addressing_style': 'path',
                'signature_version': 's3v4',
                'default_acl': None,
                'querystring_auth': False,
                'file_overwrite': False,
            },
        },
        'staticfiles': {
            'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
        },
    }

CORS_ALLOWED_ORIGINS = []
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
MEDIA_PUBLIC_BASE_URL = os.environ.get(
    'DJANGO_MEDIA_PUBLIC_BASE_URL',
    'http://127.0.0.1:9000/yuyuelian-ci',
)
