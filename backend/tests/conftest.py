import os
import tempfile

# Environment must be set before the app is imported.
_tmp = tempfile.mkdtemp()
os.environ.update(
    DATABASE_URL=f"sqlite:///{_tmp}/test.db",
    JWT_SECRET="test-secret-test-secret-test-secret-123456",
    RATE_LIMIT_PER_MINUTE="100000",
    AUTH_RATE_LIMIT_PER_MINUTE="100000",
    ENVIRONMENT="development",
)
for var in ("ANTHROPIC_API_KEY", "SAFE_BROWSING_API_KEY", "REDIS_URL", "S3_BUCKET"):
    os.environ.pop(var, None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

PASSWORD = "Str0ngPassw0rd!"


@pytest.fixture()
def client():
    from app.database import Base, engine
    from app.main import app

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def make_user(client: TestClient, email: str = "user@example.com") -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": PASSWORD, "full_name": "Test"})
    assert r.status_code == 201, r.text
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def auth(client):
    return make_user(client)
