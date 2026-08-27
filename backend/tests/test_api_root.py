import pytest
from rest_framework.test import APIClient


pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/courses",
        "/api/v1/courses/1",
        "/api/v1/courses/1/cancellation",
        "/api/v1/venues/1/availability",
        "/api/v1/venues/1/courses",
    ],
)
def test_scheduling_routes_are_mounted_under_versioned_root(path) -> None:
    response = APIClient().get(path)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"

