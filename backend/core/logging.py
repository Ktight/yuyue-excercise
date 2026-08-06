"""Minimal structured JSON logging without request-body or secret leakage."""

import json
import logging
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):
    allowed_extra_fields = (
        'request_id',
        'http_method',
        'http_path',
        'status_code',
        'duration_ms',
        'event_type',
        'outcome',
    )

    def format(self, record):
        payload = {
            'timestamp': datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        for field in self.allowed_extra_fields:
            value = getattr(record, field, None)
            if value is not None and value != '':
                payload[field] = value
        if record.exc_info:
            payload['exception_type'] = record.exc_info[0].__name__
        return json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
