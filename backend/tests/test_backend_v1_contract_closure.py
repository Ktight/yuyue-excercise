import json
from pathlib import Path

from drf_spectacular.generators import SchemaGenerator
from drf_spectacular.renderers import OpenApiJsonRenderer

from config.v1_urls import urlpatterns as v1_urlpatterns


ARTIFACT = Path(__file__).resolve().parents[2] / "openapi" / "backend-v1.json"


def test_release_contract_is_reproducible_and_not_http_published() -> None:
    generated = OpenApiJsonRenderer().render(
        SchemaGenerator(patterns=v1_urlpatterns).get_schema(
            request=None,
            public=True,
        )
    )
    assert generated == ARTIFACT.read_bytes()
    schema = json.loads(generated)
    assert schema["openapi"].startswith("3.")
    assert not any(
        "schema" in path.lower() or "docs" in path.lower()
        for path in schema["paths"]
    )
    operation_ids = [
        operation["operationId"]
        for path in schema["paths"].values()
        for method, operation in path.items()
        if method != "parameters"
    ]
    assert len(operation_ids) == len(set(operation_ids))


def test_release_schema_keeps_string_ids_utc_and_uniform_errors() -> None:
    schema = json.loads(ARTIFACT.read_bytes())
    components = schema["components"]["schemas"]
    for name in (
        "Account",
        "Coach",
        "Member",
        "Venue",
        "Course",
        "TrainingPlan",
        "TrainingRecord",
        "TrainingMedia",
    ):
        assert components[name]["properties"]["id"]["type"] == "string"
    for name in ("Course", "TrainingPlan", "TrainingRecord", "TrainingMedia"):
        date_times = [
            value
            for value in components[name]["properties"].values()
            if value.get("format") == "date-time"
        ]
        assert date_times
    error = components["ErrorEnvelope"]["properties"]["error"]["$ref"].rsplit("/", 1)[-1]
    assert set(components[error]["properties"]) == {
        "code",
        "message",
        "details",
        "request_id",
    }
