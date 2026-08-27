import json
from pathlib import Path

from django.urls import get_resolver
from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.renderers import OpenApiJsonRenderer


ARTIFACT = Path(__file__).resolve().parents[2] / "openapi" / "backend-v1.json"


def test_versioned_artifact_exactly_matches_public_generator_bytes():
    generated = OpenApiJsonRenderer().render(
        SchemaGenerator(patterns=get_resolver().url_patterns).get_schema(request=None, public=True)
    )
    assert ARTIFACT.read_bytes() == generated
    value = json.loads(generated)
    assert value["openapi"].startswith("3.")
