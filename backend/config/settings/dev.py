"""Local development settings."""

import os

os.environ.setdefault(
    'DJANGO_SECRET_KEY',
    'django-insecure-development-only-do-not-use-in-production',
)

from .base import *  # noqa: F403


DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
CORS_ALLOWED_ORIGINS = [
    'http://localhost:5173',
    'http://127.0.0.1:5173',
]
