import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings

from apps.accounts.sms_backends import HTTPJSONSMSBackend


class GatewayHandler(BaseHTTPRequestHandler):
    request_data = None
    authorization = None

    def do_POST(self):
        length = int(self.headers['Content-Length'])
        type(self).request_data = json.loads(self.rfile.read(length))
        type(self).authorization = self.headers.get('Authorization')
        self.send_response(202)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(b'{"accepted":true}')

    def log_message(self, format, *args):
        return


def test_http_sms_adapter_sends_real_json_request():
    server = ThreadingHTTPServer(('127.0.0.1', 0), GatewayHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with override_settings(
            SMS_HTTP_ENDPOINT_URL=(
                f'http://127.0.0.1:{server.server_port}/messages'
            ),
            SMS_HTTP_API_TOKEN='integration-token',
            SMS_HTTP_SENDER='瑜悦练',
            SMS_HTTP_TEMPLATE_ID='registration-code',
            SMS_HTTP_TIMEOUT_SECONDS=2,
            SMS_HTTP_ALLOW_INSECURE=True,
        ):
            HTTPJSONSMSBackend().send_verification_code(
                phone='13860000001',
                code='123456',
                purpose='student_registration',
                expires_in=300,
            )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    assert GatewayHandler.authorization == 'Bearer integration-token'
    assert GatewayHandler.request_data == {
        'phone': '13860000001',
        'code': '123456',
        'purpose': 'student_registration',
        'expires_in': 300,
        'sender': '瑜悦练',
        'template_id': 'registration-code',
    }


@override_settings(
    SMS_HTTP_ENDPOINT_URL='http://sms.example.test/messages',
    SMS_HTTP_API_TOKEN='token',
    SMS_HTTP_TEMPLATE_ID='registration-code',
    SMS_HTTP_ALLOW_INSECURE=False,
)
def test_http_sms_adapter_rejects_plain_http_by_default():
    with pytest.raises(ImproperlyConfigured, match='HTTPS'):
        HTTPJSONSMSBackend()


def _sms_settings(**overrides):
    values = {
        'SMS_HTTP_ENDPOINT_URL': 'https://sms.example.test/messages',
        'SMS_HTTP_API_TOKEN': 'token',
        'SMS_HTTP_TEMPLATE_ID': 'registration-code',
        'SMS_HTTP_MAX_ATTEMPTS': 3,
        'SMS_HTTP_RETRY_BACKOFF_SECONDS': 0,
    }
    values.update(overrides)
    return override_settings(**values)


def _send(backend):
    backend.send_verification_code(
        phone='13860000001',
        code='123456',
        purpose='student_registration',
        expires_in=300,
    )


def test_http_sms_adapter_retries_transient_gateway_failure():
    response = MagicMock()
    response.__enter__.return_value.getcode.return_value = 202
    response.__enter__.return_value.read.return_value = b'{"accepted":true}'
    with _sms_settings(), patch(
        'apps.accounts.sms_backends.urlopen',
        side_effect=[URLError('temporary'), response],
    ) as mocked_urlopen:
        _send(HTTPJSONSMSBackend())

    assert mocked_urlopen.call_count == 2


def test_http_sms_adapter_does_not_retry_non_retryable_4xx():
    error = HTTPError(
        'https://sms.example.test/messages',
        400,
        'bad request',
        None,
        None,
    )
    with _sms_settings(), patch(
        'apps.accounts.sms_backends.urlopen',
        side_effect=error,
    ) as mocked_urlopen, pytest.raises(RuntimeError):
        _send(HTTPJSONSMSBackend())

    assert mocked_urlopen.call_count == 1


def test_http_sms_adapter_stops_after_configured_attempts():
    with _sms_settings(SMS_HTTP_MAX_ATTEMPTS=2), patch(
        'apps.accounts.sms_backends.urlopen',
        side_effect=URLError('unavailable'),
    ) as mocked_urlopen, pytest.raises(RuntimeError):
        _send(HTTPJSONSMSBackend())

    assert mocked_urlopen.call_count == 2
