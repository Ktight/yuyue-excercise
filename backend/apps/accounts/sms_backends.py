"""Pluggable SMS delivery boundary with a production HTTP gateway adapter."""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


class DisabledSMSBackend:
    def send_verification_code(self, *, phone, code, purpose, expires_in):
        raise ImproperlyConfigured(
            'DJANGO_SMS_BACKEND must point to a production SMS provider adapter.'
        )


class SandboxSMSBackend:
    """Deterministic local/CI SMS sandbox with phone allowlist.

    Allowlisted numbers receive ``SMS_SANDBOX_FIXED_CODE`` (also used when
    issuing challenges). Non-allowlisted numbers raise ``RuntimeError`` so the
    registration layer maps delivery failure to HTTP 503.
    """

    def __init__(self):
        raw = getattr(settings, 'SMS_SANDBOX_PHONES', '') or ''
        self.allowlist = {
            phone.strip() for phone in str(raw).split(',') if phone.strip()
        }
        self.fixed_code = str(
            getattr(settings, 'SMS_SANDBOX_FIXED_CODE', '000000')
        ).strip()
        if not self.allowlist:
            raise ImproperlyConfigured(
                'DJANGO_SMS_SANDBOX_PHONES must list at least one sandbox number.'
            )
        if not self.fixed_code.isdigit() or len(self.fixed_code) != 6:
            raise ImproperlyConfigured(
                'DJANGO_SMS_SANDBOX_FIXED_CODE must be a 6-digit code.'
            )

    def resolve_outbound_code(self, *, phone, generated_code):
        phone = str(phone).strip()
        if phone not in self.allowlist:
            raise RuntimeError('Phone is not in the SMS sandbox allowlist.')
        return self.fixed_code

    def send_verification_code(self, *, phone, code, purpose, expires_in):
        phone = str(phone).strip()
        if phone not in self.allowlist:
            raise RuntimeError('Phone is not in the SMS sandbox allowlist.')
        # Delivery is a no-op; the fixed code was already persisted on the challenge.
        return {
            'accepted': True,
            'sandbox': True,
            'phone': phone,
            'purpose': purpose,
            'expires_in': expires_in,
        }


class HTTPJSONSMSBackend:
    """Send a verification code to an HTTPS JSON SMS gateway.

    The gateway receives ``phone``, ``code``, ``purpose``, ``expires_in``,
    ``sender`` and ``template_id``. Any 2xx response is accepted. Provider
    credentials and response bodies are never logged by this adapter.
    """

    def __init__(self):
        self.endpoint = getattr(settings, 'SMS_HTTP_ENDPOINT_URL', '').strip()
        self.token = getattr(settings, 'SMS_HTTP_API_TOKEN', '').strip()
        self.sender = getattr(settings, 'SMS_HTTP_SENDER', '').strip()
        self.template_id = getattr(settings, 'SMS_HTTP_TEMPLATE_ID', '').strip()
        self.timeout = float(getattr(settings, 'SMS_HTTP_TIMEOUT_SECONDS', 5))
        self.max_attempts = int(
            getattr(settings, 'SMS_HTTP_MAX_ATTEMPTS', 3)
        )
        self.retry_backoff = float(
            getattr(settings, 'SMS_HTTP_RETRY_BACKOFF_SECONDS', 0.2)
        )
        self.allow_insecure = bool(
            getattr(settings, 'SMS_HTTP_ALLOW_INSECURE', False)
        )
        self._validate_configuration()

    def _validate_configuration(self):
        parsed = urlsplit(self.endpoint)
        if not parsed.scheme or not parsed.netloc:
            raise ImproperlyConfigured(
                'DJANGO_SMS_HTTP_ENDPOINT_URL must be an absolute URL.'
            )
        if parsed.scheme != 'https' and not self.allow_insecure:
            raise ImproperlyConfigured(
                'DJANGO_SMS_HTTP_ENDPOINT_URL must use HTTPS.'
            )
        if not self.token:
            raise ImproperlyConfigured(
                'DJANGO_SMS_HTTP_API_TOKEN must be configured.'
            )
        if not self.template_id:
            raise ImproperlyConfigured(
                'DJANGO_SMS_HTTP_TEMPLATE_ID must be configured.'
            )
        if not 0 < self.timeout <= 30:
            raise ImproperlyConfigured(
                'DJANGO_SMS_HTTP_TIMEOUT_SECONDS must be between 0 and 30.'
            )
        if not 1 <= self.max_attempts <= 5:
            raise ImproperlyConfigured(
                'DJANGO_SMS_HTTP_MAX_ATTEMPTS must be between 1 and 5.'
            )
        if not 0 <= self.retry_backoff <= 5:
            raise ImproperlyConfigured(
                'DJANGO_SMS_HTTP_RETRY_BACKOFF_SECONDS must be between 0 and 5.'
            )

    def send_verification_code(self, *, phone, code, purpose, expires_in):
        body = json.dumps(
            {
                'phone': phone,
                'code': code,
                'purpose': purpose,
                'expires_in': expires_in,
                'sender': self.sender,
                'template_id': self.template_id,
            },
            ensure_ascii=False,
            separators=(',', ':'),
        ).encode('utf-8')
        request = Request(
            self.endpoint,
            data=body,
            method='POST',
            headers={
                'Authorization': f'Bearer {self.token}',
                'Content-Type': 'application/json; charset=utf-8',
                'Accept': 'application/json',
                'User-Agent': 'yuyuelian-sms-adapter/1.0',
            },
        )
        last_error = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    status_code = response.getcode()
                    response.read(64 * 1024)
                if not 200 <= status_code < 300:
                    raise RuntimeError(
                        'SMS gateway returned a non-success status.'
                    )
                return
            except HTTPError as exc:
                last_error = exc
                retryable = exc.code in {408, 425, 429} or exc.code >= 500
            except (URLError, OSError, TimeoutError) as exc:
                last_error = exc
                retryable = True

            if not retryable or attempt == self.max_attempts:
                break
            time.sleep(self.retry_backoff * attempt)

        raise RuntimeError('SMS gateway request failed.') from last_error
