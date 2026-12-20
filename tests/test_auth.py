"""That the real service rejects requests that aren't signed in."""

import uuid

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from interlace import app

_PUBLIC_PATHS = {"/"}
_ENDPOINTS = [
    (method, route.path)
    for route in app.routes
    if isinstance(route, APIRoute) and route.path not in _PUBLIC_PATHS
    for method in sorted(route.methods)
]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A client for the real app, which needs neither Clerk nor a database."""
    monkeypatch.setenv("CLERK_SECRET_KEY", "sk_test_unused")
    monkeypatch.delenv("CLERK_AUTHORIZED_PARTIES", raising=False)
    monkeypatch.delenv("CLERK_JWT_KEY", raising=False)
    # Not used as a context manager, so the startup database setup doesn't run.
    return TestClient(app)


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="no-token"),
        pytest.param({"Authorization": "Bearer invalid"}, id="invalid-token"),
    ],
)
@pytest.mark.parametrize(("method", "path"), _ENDPOINTS)
def test_requires_sign_in(
    client: TestClient,
    method: str,
    path: str,
    headers: dict[str, str],
) -> None:
    """That the endpoint responds with 401 unless the user is signed in."""
    url = path.format(tenant=uuid.uuid4(), id=uuid.uuid4())

    response = client.request(method, url, headers=headers)

    assert response.status_code == 401, response.text
