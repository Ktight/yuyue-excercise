"""Settings shared by all environments."""

import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent.parent

def _env_list(name, default=''):
    return [
        item.strip()
        for item in os.environ.get(name, default).split(',')
        if item.strip()
    ]


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    raise ImproperlyConfigured('DJANGO_SECRET_KEY must be configured.')

DEBUG = False
ALLOWED_HOSTS = _env_list('DJANGO_ALLOWED_HOSTS')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'apps.accounts',
    'apps.companies',
    'apps.courses',
    'apps.members',
    'apps.training',
    'apps.attendance',
    'apps.feedback',
    'apps.analytics',
    'apps.student_self_service',
    'apps.jobs',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'core.middleware.RequestIDMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.TenantMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'


def _postgres_database_from_url(database_url):
    parsed = urlsplit(database_url)
    if parsed.scheme not in {'postgres', 'postgresql'}:
        raise ImproperlyConfigured(
            'DATABASE_URL must use the postgres or postgresql scheme.'
        )

    database_name = unquote(parsed.path.lstrip('/'))
    database_user = unquote(parsed.username or '')
    database_password = unquote(parsed.password or '')
    database_host = parsed.hostname or ''
    if not all(
        (
            database_name,
            database_user,
            database_password,
            database_host,
        )
    ):
        raise ImproperlyConfigured(
            'DATABASE_URL must include database, user, password and host.'
        )

    query = parse_qs(parsed.query)
    options = {}
    for option_name in (
        'sslmode',
        'application_name',
        'connect_timeout',
        'target_session_attrs',
    ):
        option_values = query.get(option_name)
        if option_values:
            options[option_name] = option_values[-1]

    return {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': database_name,
        'USER': database_user,
        'PASSWORD': database_password,
        'HOST': database_host,
        'PORT': str(parsed.port or 5432),
        'CONN_MAX_AGE': int(
            os.environ.get('POSTGRES_CONN_MAX_AGE', '60')
        ),
        'CONN_HEALTH_CHECKS': True,
        'OPTIONS': options,
    }


database_url = os.environ.get('DATABASE_URL', '').strip()
if database_url:
    DATABASES = {'default': _postgres_database_from_url(database_url)}
elif os.environ.get('DJANGO_DB_ENGINE') == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': os.environ.get('DJANGO_DB_NAME', BASE_DIR / 'db.sqlite3'),
        },
    }
else:
    database_name = os.environ.get('POSTGRES_DB')
    database_user = os.environ.get('POSTGRES_USER')
    database_password = os.environ.get('POSTGRES_PASSWORD')
    if not all((database_name, database_user, database_password)):
        raise ImproperlyConfigured(
            'POSTGRES_DB, POSTGRES_USER and POSTGRES_PASSWORD must be set.'
        )
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': database_name,
            'USER': database_user,
            'PASSWORD': database_password,
            'HOST': os.environ.get('POSTGRES_HOST', 'localhost'),
            'PORT': os.environ.get('POSTGRES_PORT', '5432'),
            'CONN_MAX_AGE': int(os.environ.get('POSTGRES_CONN_MAX_AGE', '60')),
        },
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
MEDIA_PUBLIC_BASE_URL = os.environ.get('DJANGO_MEDIA_PUBLIC_BASE_URL', '').strip()
MEDIA_SIGNED_URL_EXPIRES = int(
    os.environ.get('DJANGO_MEDIA_SIGNED_URL_EXPIRES', '3600')
)
ALERT_WEBHOOK_URL = os.environ.get('DJANGO_ALERT_WEBHOOK_URL', '').strip()
ALERT_MIN_REQUESTS = int(os.environ.get('DJANGO_ALERT_MIN_REQUESTS', '20'))
ALERT_ERROR_RATE_THRESHOLD = float(
    os.environ.get('DJANGO_ALERT_ERROR_RATE_THRESHOLD', '0.05')
)
ALERT_LATENCY_AVG_MS = float(os.environ.get('DJANGO_ALERT_LATENCY_AVG_MS', '0'))
BACKGROUND_JOB_LOCK_STALE_SECONDS = int(
    os.environ.get('DJANGO_BACKGROUND_JOB_LOCK_STALE_SECONDS', '900')
)
MEDIA_MAX_IMAGE_PIXELS = int(
    os.environ.get('DJANGO_MEDIA_MAX_IMAGE_PIXELS', '50000000')
)
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CORS_ALLOWED_ORIGINS = _env_list('DJANGO_CORS_ALLOWED_ORIGINS')

DATA_UPLOAD_MAX_MEMORY_SIZE = int(
    os.environ.get('DJANGO_DATA_UPLOAD_MAX_MEMORY_SIZE', str(10 * 1024 * 1024))
)
FILE_UPLOAD_MAX_MEMORY_SIZE = int(
    os.environ.get('DJANGO_FILE_UPLOAD_MAX_MEMORY_SIZE', str(10 * 1024 * 1024))
)

SECURE_SSL_REDIRECT = _env_bool('DJANGO_SECURE_SSL_REDIRECT', True)
SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_SECURE_HSTS_SECONDS', '31536000'))
SECURE_HSTS_INCLUDE_SUBDOMAINS = _env_bool(
    'DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS',
    True,
)
SECURE_HSTS_PRELOAD = _env_bool('DJANGO_SECURE_HSTS_PRELOAD', False)
SESSION_COOKIE_SECURE = _env_bool('DJANGO_SESSION_COOKIE_SECURE', True)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = _env_bool('DJANGO_CSRF_COOKIE_SECURE', True)
CSRF_COOKIE_SAMESITE = 'Lax'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
if _env_bool('DJANGO_BEHIND_HTTPS_PROXY'):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

AUTH_USER_MODEL = 'accounts.User'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'apps.accounts.authentication.SessionVersionJWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'core.pagination.ContractPageNumberPagination',
    'PAGE_SIZE': 20,
    'EXCEPTION_HANDLER': 'core.exceptions.contract_exception_handler',
    'DEFAULT_THROTTLE_RATES': {
        'login_ip': os.environ.get(
            'DJANGO_LOGIN_IP_THROTTLE_RATE',
            '20/minute',
        ),
        'login_phone': os.environ.get(
            'DJANGO_LOGIN_PHONE_THROTTLE_RATE',
            '5/minute',
        ),
        'token_refresh_ip': os.environ.get(
            'DJANGO_TOKEN_REFRESH_THROTTLE_RATE',
            '30/minute',
        ),
        'credential_action_user': os.environ.get(
            'DJANGO_CREDENTIAL_ACTION_THROTTLE_RATE',
            '10/minute',
        ),
        'booking_action_user': os.environ.get(
            'DJANGO_BOOKING_ACTION_THROTTLE_RATE',
            '30/minute',
        ),
        'class_media_upload': os.environ.get(
            'DJANGO_CLASS_MEDIA_UPLOAD_THROTTLE_RATE',
            '30/hour',
        ),
        'business_mutation_user': os.environ.get(
            'DJANGO_BUSINESS_MUTATION_THROTTLE_RATE',
            '120/minute',
        ),
        'verification_ip': os.environ.get(
            'DJANGO_VERIFICATION_IP_THROTTLE_RATE',
            '10/hour',
        ),
        'verification_ip_daily': os.environ.get(
            'DJANGO_VERIFICATION_IP_DAILY_THROTTLE_RATE',
            '100/day',
        ),
        'verification_phone': os.environ.get(
            'DJANGO_VERIFICATION_PHONE_THROTTLE_RATE',
            '5/hour',
        ),
        'verification_phone_daily': os.environ.get(
            'DJANGO_VERIFICATION_PHONE_DAILY_THROTTLE_RATE',
            '10/day',
        ),
        'verification_device': os.environ.get(
            'DJANGO_VERIFICATION_DEVICE_THROTTLE_RATE',
            '5/hour',
        ),
        'registration_ip': os.environ.get(
            'DJANGO_REGISTRATION_IP_THROTTLE_RATE',
            '20/hour',
        ),
    },
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'USER_AUTHENTICATION_RULE': 'apps.accounts.authentication.active_account_rule',
}

SMS_BACKEND = os.environ.get(
    'DJANGO_SMS_BACKEND',
    'apps.accounts.sms_backends.DisabledSMSBackend',
)
SMS_SANDBOX_PHONES = os.environ.get('DJANGO_SMS_SANDBOX_PHONES', '').strip()
SMS_SANDBOX_FIXED_CODE = os.environ.get(
    'DJANGO_SMS_SANDBOX_FIXED_CODE',
    '000000',
).strip()
SMS_HTTP_ENDPOINT_URL = os.environ.get(
    'DJANGO_SMS_HTTP_ENDPOINT_URL',
    '',
).strip()
SMS_HTTP_API_TOKEN = os.environ.get(
    'DJANGO_SMS_HTTP_API_TOKEN',
    '',
).strip()
SMS_HTTP_SENDER = os.environ.get('DJANGO_SMS_HTTP_SENDER', '').strip()
SMS_HTTP_TEMPLATE_ID = os.environ.get(
    'DJANGO_SMS_HTTP_TEMPLATE_ID',
    '',
).strip()
SMS_HTTP_TIMEOUT_SECONDS = float(
    os.environ.get('DJANGO_SMS_HTTP_TIMEOUT_SECONDS', '5')
)
SMS_HTTP_MAX_ATTEMPTS = int(
    os.environ.get('DJANGO_SMS_HTTP_MAX_ATTEMPTS', '3')
)
SMS_HTTP_RETRY_BACKOFF_SECONDS = float(
    os.environ.get('DJANGO_SMS_HTTP_RETRY_BACKOFF_SECONDS', '0.2')
)
SMS_HTTP_ALLOW_INSECURE = _env_bool('DJANGO_SMS_HTTP_ALLOW_INSECURE', False)
REGISTRATION_CODE_TTL_SECONDS = int(
    os.environ.get('DJANGO_REGISTRATION_CODE_TTL_SECONDS', '300')
)
REGISTRATION_TOKEN_TTL_SECONDS = int(
    os.environ.get('DJANGO_REGISTRATION_TOKEN_TTL_SECONDS', '600')
)
REGISTRATION_CODE_MAX_ATTEMPTS = int(
    os.environ.get('DJANGO_REGISTRATION_CODE_MAX_ATTEMPTS', '5')
)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {'()': 'core.logging.JSONFormatter'},
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': os.environ.get('DJANGO_LOG_LEVEL', 'INFO'),
    },
    'loggers': {
        'django.security': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'yuyuelian.http': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
