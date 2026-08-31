FROM python:3.11-slim

ARG PYPI_INDEX_URL=https://pypi.org/simple

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_DEFAULT_TIMEOUT=600 \
    PIP_RETRIES=10

WORKDIR /app

COPY requirements/base.txt /tmp/requirements.txt
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --index-url "$PYPI_INDEX_URL" -r /tmp/requirements.txt

COPY backend/ /app/

RUN addgroup --system newyoga \
    && adduser --system --ingroup newyoga --home /app newyoga \
    && mkdir -p /app/staticfiles \
    && chown -R newyoga:newyoga /app

USER newyoga

EXPOSE 8000

CMD ["gunicorn", "-c", "gunicorn.conf.py", "config.wsgi:application"]
