"""Gunicorn settings for the production backend container."""

import os


def _bounded_int(name: str, default: int, *, minimum: int, maximum: int) -> int:
    raw = os.environ.get(name, str(default))
    if not raw.isascii() or not raw.isdecimal():
        raise RuntimeError(f"{name} must be a canonical positive integer.")
    value = int(raw)
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}.")
    return value


bind = os.environ.get("GUNICORN_BIND", "0.0.0.0:8000")
workers = _bounded_int("GUNICORN_WORKERS", 3, minimum=1, maximum=32)
threads = _bounded_int("GUNICORN_THREADS", 2, minimum=1, maximum=16)
timeout = _bounded_int("GUNICORN_TIMEOUT", 30, minimum=5, maximum=300)
graceful_timeout = _bounded_int(
    "GUNICORN_GRACEFUL_TIMEOUT", 30, minimum=5, maximum=300
)
keepalive = _bounded_int("GUNICORN_KEEPALIVE", 5, minimum=1, maximum=75)

worker_class = "gthread"
accesslog = "-"
errorlog = "-"
capture_output = True
preload_app = False
forwarded_allow_ips = os.environ.get("GUNICORN_FORWARDED_ALLOW_IPS", "*")
