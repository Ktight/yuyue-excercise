import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
