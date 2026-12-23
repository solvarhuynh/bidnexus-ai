from bidnexus_api.api import status
from bidnexus_api.core.config import Settings
from bidnexus_api.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError


def test_liveness_is_independent_of_database_configuration() -> None:
    with TestClient(create_app(Settings(postgres_password=None))) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "not_ready", "database": "not_configured"}


def test_readiness_checks_configured_database(monkeypatch) -> None:
    app = create_app(Settings(postgres_password="synthetic-test"))
    checked_engines = []
    monkeypatch.setattr(status, "check_database", checked_engines.append)

    with TestClient(app) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}
    assert checked_engines == [app.state.database_engine]


def test_readiness_does_not_expose_database_errors(monkeypatch) -> None:
    def unavailable(_engine) -> None:
        raise OperationalError(None, None, RuntimeError("internal database detail"))

    monkeypatch.setattr(status, "check_database", unavailable)
    with TestClient(create_app(Settings(postgres_password="synthetic-test"))) as client:
        response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "not_ready", "database": "unavailable"}
