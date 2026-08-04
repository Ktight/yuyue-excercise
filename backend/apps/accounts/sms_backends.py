"""Pluggable SMS delivery boundary with a production HTTP gateway adapter."""

import json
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
        try:
            with urlopen(request, timeout=self.timeout) as response:
                status_code = response.getcode()
                response.read(64 * 1024)
        except (HTTPError, URLError, OSError, TimeoutError) as exc:
            raise RuntimeError('SMS gateway request failed.') from exc
        if not 200 <= status_code < 300:
            raise RuntimeError('SMS gateway returned a non-success status.')
