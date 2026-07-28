"""Fail-closed settings for production ASGI and WSGI deployments."""

import os
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403


def _csv_setting(name):
    return [item.strip() for item in os.environ.get(name, '').split(',') if item.strip()]


def _required_setting(name):
    value = os.environ.get(name, '').strip()
    if not value:
        raise ImproperlyConfigured(f'{name} must be configured.')
    return value


ALLOWED_HOSTS = _csv_setting('DJANGO_ALLOWED_HOSTS')
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured('DJANGO_ALLOWED_HOSTS must contain at least one host.')

JWT_SIGNING_KEY = os.environ.get('JWT_SIGNING_KEY')
if not JWT_SIGNING_KEY:
    raise ImproperlyConfigured('JWT_SIGNING_KEY must be configured independently.')

SIMPLE_JWT = {
    **SIMPLE_JWT,  # noqa: F405
    'SIGNING_KEY': JWT_SIGNING_KEY,
}

CORS_ALLOWED_ORIGINS = _csv_setting('DJANGO_CORS_ALLOWED_ORIGINS')
CSRF_TRUSTED_ORIGINS = _csv_setting('DJANGO_CSRF_TRUSTED_ORIGINS')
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

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': _required_setting('POSTGRES_DB'),
        'USER': _required_setting('POSTGRES_USER'),
        'PASSWORD': _required_setting('POSTGRES_PASSWORD'),
        'HOST': _required_setting('POSTGRES_HOST'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
        'CONN_MAX_AGE': 60,
        'OPTIONS': {
            'sslmode': os.environ.get('POSTGRES_SSLMODE', 'require'),
        },
    },
}

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': _required_setting('REDIS_URL'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'yuyuelian',
        'TIMEOUT': 300,
    },
}

DEBUG = False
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
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
