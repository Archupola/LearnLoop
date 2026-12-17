import os
import tempfile

# set TEST_DATABASE_URL to run the suite against PostgreSQL (its tables are dropped!)
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret-123"
os.environ["AI_MODE"] = "mock"  # no external calls in tests
os.environ["GEMINI_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app
from app.ratelimit import HITS
from app.routers.auth import FAILED


@pytest.fixture
def client():
    FAILED.clear()
    HITS.clear()
    Base.metadata.drop_all(engine)
    with engine.begin() as c:
        c.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
    with TestClient(app) as c:
        yield c


def register(client, email="a@example.com", name="Ada"):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture
def auth(client):
    return register(client)
