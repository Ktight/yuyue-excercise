import json
import logging

from core.logging import JSONFormatter


def test_json_formatter_emits_allowlisted_request_fields_only():
    record = logging.LogRecord(
        name='yuyuelian.http',
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='request_completed',
        args=(),
        exc_info=None,
    )
    record.request_id = 'req_test'
    record.http_method = 'GET'
    record.http_path = '/api/readiness/'
    record.status_code = 200
    record.duration_ms = 1.25
    record.password = 'must-not-appear'

    payload = json.loads(JSONFormatter().format(record))

    assert payload['request_id'] == 'req_test'
    assert payload['status_code'] == 200
    assert 'password' not in payload
