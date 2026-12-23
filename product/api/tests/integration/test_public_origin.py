import pytest
from bidnexus_api.core.config import Settings
from bidnexus_api.main import create_app
from fastapi.testclient import TestClient
from pydantic import ValidationError

ORIGIN = "https://example.modal.run"


@pytest.mark.parametrize(
    "origin",
    ["http://example.com", "https://example.com/", "https://user:pass@example.com",
     "https://example.com?query=1", "https://example.com#part", "https://example.com:bad"],
)
def test_public_origin_must_be_a_bare_https_origin(origin):
    with pytest.raises(ValidationError):
        Settings(demo_public_origin=origin)


def test_public_demo_accepts_only_configured_browser_origin():
    with TestClient(create_app(Settings(demo_public_origin=ORIGIN)), base_url=ORIGIN) as client:
        defaults = client.get("/api/v1/demo").json()["defaults"]
        path = "/api/v1/demo/recalculate"
        response = client.post(path, json=defaults, headers={
            "Origin": ORIGIN, "Sec-Fetch-Site": "same-origin",
        })
        assert response.status_code == 200
        assert response.json()["scenario"]["selected"] == ["B", "C"]
        for headers in (
            {"Origin": "https://evil.example"},
            {"Origin": ORIGIN, "Sec-Fetch-Site": "cross-site"},
            {"Origin": ORIGIN, "Host": "evil.example"},
            {"Origin": "http://localhost", "Host": "localhost"},
        ):
            assert client.post(path, json=defaults, headers=headers).status_code == 403


def test_public_demo_is_opt_in_and_forwarded_headers_are_not_trusted():
    with TestClient(create_app(Settings()), base_url=ORIGIN) as client:
        assert client.post("/api/v1/demo/recalculate", json={}, headers={
            "Origin": ORIGIN, "X-Forwarded-Proto": "https",
        }).status_code == 403


def test_local_browser_origin_still_works():
    with TestClient(create_app(Settings()), base_url="http://localhost:5173") as client:
        defaults = client.get("/api/v1/demo").json()["defaults"]
        assert client.post("/api/v1/demo/recalculate", json=defaults, headers={
            "Origin": "http://localhost:5173", "Sec-Fetch-Site": "same-origin",
        }).status_code == 200
