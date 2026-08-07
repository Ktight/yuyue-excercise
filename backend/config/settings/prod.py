"""Production settings and Gunicorn runtime configuration.

Django:
    DJANGO_SETTINGS_MODULE=config.settings.prod

Gunicorn:
    gunicorn --config python:config.settings.prod config.wsgi:application
"""

import os
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403


def _required_setting(name):
    value = os.environ.get(name, '').strip()
    if not value:
        raise ImproperlyConfigured(f'{name} must be configured.')
    return value


def _optional_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


def _csv_setting(name):
    return [
        item.strip()
        for item in os.environ.get(name, '').split(',')
        if item.strip()
    ]


def _https_origins(name):
    origins = _csv_setting(name)
    for origin in origins:
        parsed = urlsplit(origin)
        if (
            parsed.scheme != 'https'
            or not parsed.netloc
            or parsed.path not in {'', '/'}
            or parsed.query
            or parsed.fragment
        ):
            raise ImproperlyConfigured(
                f'{name} entries must be HTTPS origins without paths.'
            )
    return origins


DEBUG = False

SECRET_KEY = _required_setting('DJANGO_SECRET_KEY')

ALLOWED_HOSTS = _csv_setting('DJANGO_ALLOWED_HOSTS')
if not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        'DJANGO_ALLOWED_HOSTS must contain explicit production hosts.'
    )

if not os.environ.get('DATABASE_URL', '').strip():
    raise ImproperlyConfigured(
        'DATABASE_URL must be configured for PostgreSQL production use.'
    )
DATABASES['default']['CONN_MAX_AGE'] = int(  # noqa: F405
    os.environ.get('POSTGRES_CONN_MAX_AGE', '60')
)
DATABASES['default']['CONN_HEALTH_CHECKS'] = True  # noqa: F405
DATABASES['default'].setdefault('OPTIONS', {})  # noqa: F405
DATABASES['default']['OPTIONS'].setdefault(  # noqa: F405
    'sslmode',
    os.environ.get('POSTGRES_SSLMODE', 'require'),
)

STATIC_ROOT = Path(
    os.environ.get(
        'DJANGO_STATIC_ROOT',
        str(BASE_DIR / 'staticfiles'),  # noqa: F405
    )
).resolve()
CORS_ALLOWED_ORIGINS = _https_origins('DJANGO_CORS_ALLOWED_ORIGINS')
if not CORS_ALLOWED_ORIGINS:
    raise ImproperlyConfigured(
        'DJANGO_CORS_ALLOWED_ORIGINS must contain a production origin.'
    )

CSRF_TRUSTED_ORIGINS = (
    _https_origins('DJANGO_CSRF_TRUSTED_ORIGINS')
    or CORS_ALLOWED_ORIGINS
)
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True

redis_url = _required_setting('REDIS_URL')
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
        'KEY_PREFIX': 'yuyuelian',
        'TIMEOUT': 300,
    },
}

JWT_SIGNING_KEY = _required_setting('JWT_SIGNING_KEY')
SIMPLE_JWT = {
    **SIMPLE_JWT,  # noqa: F405
    'SIGNING_KEY': JWT_SIGNING_KEY,
}

SMS_BACKEND = _required_setting('DJANGO_SMS_BACKEND')
if SMS_BACKEND == 'apps.accounts.sms_backends.DisabledSMSBackend':
    raise ImproperlyConfigured(
        'DJANGO_SMS_BACKEND must be a production provider adapter.'
    )
if SMS_BACKEND == 'apps.accounts.sms_backends.SandboxSMSBackend':
    raise ImproperlyConfigured(
        'DJANGO_SMS_BACKEND must not use SandboxSMSBackend in production.'
    )
if SMS_BACKEND == 'apps.accounts.sms_backends.HTTPJSONSMSBackend':
    SMS_HTTP_ENDPOINT_URL = _required_setting('DJANGO_SMS_HTTP_ENDPOINT_URL')
    SMS_HTTP_API_TOKEN = _required_setting('DJANGO_SMS_HTTP_API_TOKEN')
    SMS_HTTP_TEMPLATE_ID = _required_setting('DJANGO_SMS_HTTP_TEMPLATE_ID')
    sms_endpoint = urlsplit(SMS_HTTP_ENDPOINT_URL)
    if sms_endpoint.scheme != 'https' or not sms_endpoint.netloc:
        raise ImproperlyConfigured(
            'DJANGO_SMS_HTTP_ENDPOINT_URL must be an absolute HTTPS URL.'
        )

OBJECT_STORAGE_ENDPOINT_URL = _required_setting(
    'OBJECT_STORAGE_ENDPOINT_URL'
)
OBJECT_STORAGE_ACCESS_KEY = _required_setting('OBJECT_STORAGE_ACCESS_KEY')
OBJECT_STORAGE_SECRET_KEY = _required_setting('OBJECT_STORAGE_SECRET_KEY')
OBJECT_STORAGE_BUCKET = _required_setting('OBJECT_STORAGE_BUCKET')
OBJECT_STORAGE_REGION = os.environ.get(
    'OBJECT_STORAGE_REGION',
    'us-east-1',
).strip()
object_storage_url = urlsplit(OBJECT_STORAGE_ENDPOINT_URL)
if (
    object_storage_url.scheme != 'https'
    or not object_storage_url.netloc
    or object_storage_url.username
    or object_storage_url.password
):
    raise ImproperlyConfigured(
        'OBJECT_STORAGE_ENDPOINT_URL must be an HTTPS URL without credentials.'
    )
STORAGES = {
    'default': {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': {
            'access_key': OBJECT_STORAGE_ACCESS_KEY,
            'secret_key': OBJECT_STORAGE_SECRET_KEY,
            'bucket_name': OBJECT_STORAGE_BUCKET,
            'endpoint_url': OBJECT_STORAGE_ENDPOINT_URL,
            'region_name': OBJECT_STORAGE_REGION,
            'addressing_style': 'path',
            'signature_version': 's3v4',
            'default_acl': None,
            'querystring_auth': _optional_bool(
                'OBJECT_STORAGE_QUERYSTRING_AUTH',
                True,
            ),
            'querystring_expire': MEDIA_SIGNED_URL_EXPIRES,
            'file_overwrite': False,
        },
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage',
    },
}

MEDIA_PUBLIC_BASE_URL = _required_setting('DJANGO_MEDIA_PUBLIC_BASE_URL')
media_public_url = urlsplit(MEDIA_PUBLIC_BASE_URL)
if (
    media_public_url.scheme != 'https'
    or not media_public_url.netloc
    or media_public_url.username
    or media_public_url.password
):
    raise ImproperlyConfigured(
        'DJANGO_MEDIA_PUBLIC_BASE_URL must be an HTTPS URL without credentials.'
    )

SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31_536_000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = os.environ.get(
    'DJANGO_SECURE_HSTS_PRELOAD',
    '',
).strip().lower() in {'1', 'true', 'yes', 'on'}

# Gunicorn reads lowercase names from the same module passed through
# ``--config python:config.settings.prod``. Django ignores them.
bind = os.environ.get('GUNICORN_BIND', '0.0.0.0:8000')
workers = int(os.environ.get('WEB_CONCURRENCY', '3'))
worker_class = 'gthread'
threads = int(os.environ.get('GUNICORN_THREADS', '4'))
timeout = int(os.environ.get('GUNICORN_TIMEOUT', '60'))
graceful_timeout = int(os.environ.get('GUNICORN_GRACEFUL_TIMEOUT', '30'))
keepalive = int(os.environ.get('GUNICORN_KEEPALIVE', '5'))
max_requests = int(os.environ.get('GUNICORN_MAX_REQUESTS', '1000'))
max_requests_jitter = int(
    os.environ.get('GUNICORN_MAX_REQUESTS_JITTER', '100')
)
accesslog = '-'
errorlog = '-'
capture_output = True
preload_app = False
