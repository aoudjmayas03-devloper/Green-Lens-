import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import app

client = TestClient(app)


def test_health_ok():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_security_headers_present():
    r = client.get("/api/v1/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"


def test_short_secret_key_rejected():
    with pytest.raises(ValidationError):
        Settings(database_url="postgresql://x", secret_key="short")


def test_secrets_not_in_repr():
    s = Settings(database_url="postgresql://u:pw@h/db", secret_key="x" * 40)
    assert "pw" not in repr(s)
    assert "x" * 40 not in repr(s)
