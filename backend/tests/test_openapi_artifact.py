import json
from pathlib import Path

from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.renderers import OpenApiJsonRenderer

from config.v1_urls import urlpatterns as v1_urlpatterns


ARTIFACT = Path(__file__).resolve().parents[2] / "openapi" / "backend-v1.json"


def test_versioned_artifact_exactly_matches_public_generator_bytes():
    generated = OpenApiJsonRenderer().render(
        SchemaGenerator(patterns=v1_urlpatterns).get_schema(request=None, public=True)
    )
    assert ARTIFACT.read_bytes() == generated
    value = json.loads(generated)
    assert value["openapi"].startswith("3.")
