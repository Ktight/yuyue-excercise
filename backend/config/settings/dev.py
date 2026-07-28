"""Local development settings."""

import os

os.environ.setdefault(
    'DJANGO_SECRET_KEY',
    'django-insecure-development-only-do-not-use-in-production',
)
os.environ.setdefault('DJANGO_DB_ENGINE', 'sqlite')

from .base import *  # noqa: F403


DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']
CORS_ALLOWED_ORIGINS = [
    'http://localhost:5173',
    'http://127.0.0.1:5173',
]
SECURE_SSL_REDIRECT = False
SECURE_HSTS_SECONDS = 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
