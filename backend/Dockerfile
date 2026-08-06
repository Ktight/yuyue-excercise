# syntax=docker/dockerfile:1.7

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home --shell /usr/sbin/nologin app

COPY requirements.lock ./
RUN python -m pip install --require-hashes --no-deps -r requirements.lock

COPY manage.py ./
COPY pytest.ini conftest.py ./
COPY apps ./apps
COPY config ./config
COPY core ./core
COPY utils ./utils

RUN mkdir -p /app/media /app/staticfiles \
    && python -m compileall -q /app/apps /app/config /app/core /app/utils \
    && chown -R app:app /app/media /app/staticfiles

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; request = urllib.request.Request('http://127.0.0.1:8000/api/readiness/', headers={'X-Forwarded-Proto': 'https'}); response = urllib.request.urlopen(request, timeout=3); assert response.status == 200"]

CMD ["gunicorn", "--config", "python:config.settings.prod", "config.wsgi:application"]
