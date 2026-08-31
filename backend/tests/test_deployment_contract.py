from pathlib import Path

import yaml


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def test_compose_defines_the_required_full_stack_with_health_dependencies():
    compose = yaml.safe_load((REPOSITORY_ROOT / "compose.yaml").read_text(encoding="utf-8"))
    services = compose["services"]

    assert {"postgres", "redis", "backend", "frontend"} <= set(services)
    assert {"minio", "minio-init"} <= set(services)
    assert services["backend"]["environment"]["DJANGO_SETTINGS_MODULE"] == (
        "config.settings.prod"
    )
    assert services["backend"]["depends_on"] == {
        "postgres": {"condition": "service_healthy"},
        "redis": {"condition": "service_healthy"},
        "minio-init": {"condition": "service_completed_successfully"},
    }
    assert services["frontend"]["depends_on"] == {
        "backend": {"condition": "service_healthy"}
    }
    for service_name in ("postgres", "redis", "minio", "backend"):
        assert "healthcheck" in services[service_name]


def test_compose_published_ports_are_loopback_only():
    compose = yaml.safe_load((REPOSITORY_ROOT / "compose.yaml").read_text(encoding="utf-8"))

    for service in compose["services"].values():
        for port in service.get("ports", []):
            assert str(port).startswith("127.0.0.1:")
        assert service.get("privileged") is not True


def test_backend_image_uses_the_supported_python_runtime_gunicorn_and_a_non_root_user():
    dockerfile = (REPOSITORY_ROOT / "backend" / "Dockerfile").read_text(
        encoding="utf-8"
    )

    assert dockerfile.startswith("FROM python:3.11-slim\n")
    assert "USER newyoga" in dockerfile
    assert 'CMD ["gunicorn"' in dockerfile


def test_frontend_image_is_multistage_and_nginx_proxies_the_api():
    dockerfile = (REPOSITORY_ROOT / "frontend" / "Dockerfile").read_text(
        encoding="utf-8"
    )
    nginx = (REPOSITORY_ROOT / "frontend" / "nginx.conf").read_text(
        encoding="utf-8"
    )

    assert dockerfile.count("FROM ") == 2
    assert dockerfile.startswith("FROM node:18-alpine AS build\n")
    assert " AS build" in dockerfile
    assert "FROM nginx:" in dockerfile
    assert "npm ci" in dockerfile
    assert "npm run build" in dockerfile
    assert "location /api/" in nginx
    assert "proxy_pass http://backend:8000;" in nginx
    assert "try_files $uri $uri/ /index.html;" in nginx


def test_environment_template_lists_every_runtime_boundary():
    names = {
        line.split("=", 1)[0]
        for line in (REPOSITORY_ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#") and "=" in line
    }

    assert {
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "MINIO_ROOT_USER",
        "MINIO_ROOT_PASSWORD",
        "DJANGO_SECRET_KEY",
        "DJANGO_ALLOWED_HOSTS",
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "DJANGO_CORS_ALLOWED_ORIGINS",
        "GUNICORN_WORKERS",
        "GUNICORN_THREADS",
    } <= names


def test_phase13_docker_verifier_injects_parameterized_compose_environment():
    verifier = (REPOSITORY_ROOT / "scripts" / "verify_phase13_docker.ps1").read_text(
        encoding="utf-8"
    )

    for name in (
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_PORT",
        "FRONTEND_PORT",
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "DJANGO_CORS_ALLOWED_ORIGINS",
    ):
        assert f"    {name} =" in verifier
    assert 'Set-Item -LiteralPath "Env:$($entry.Key)"' in verifier
    assert "Restore-ComposeEnvironment" in verifier
    assert 'Remove-Item -LiteralPath "Env:$($entry.Key)"' in verifier
