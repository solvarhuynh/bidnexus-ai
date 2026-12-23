import pytest
from bidnexus_api.core.config import Settings
from bidnexus_api.main import create_app
from bidnexus_api.static import mount_frontend
from fastapi.testclient import TestClient


def test_static_frontend_keeps_api_routes_and_security_headers(tmp_path):
    (tmp_path / "index.html").write_text("<h1>BidNexus</h1>", encoding="utf-8")
    (tmp_path / "app.js").write_text("console.log('app')", encoding="utf-8")
    app = create_app(Settings(postgres_password=None))
    mount_frontend(app, tmp_path)
    with TestClient(app) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert "BidNexus" in response.text
        assert response.headers["cache-control"] == "no-cache"
        assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
        assert client.get("/app.js").status_code == 200
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/ready").status_code == 503
        assert client.get("/api/v1/demo").json()["dataset"]["synthetic"] is True
        assert client.get("/api/v1/does-not-exist").status_code == 404
        assert client.get("/../pyproject.toml").status_code == 404


def test_static_mount_requires_a_built_frontend(tmp_path):
    with pytest.raises(RuntimeError, match="Frontend build is missing"):
        mount_frontend(create_app(Settings()), tmp_path)
