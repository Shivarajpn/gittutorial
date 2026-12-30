"""Tests run on a separate database, created fresh through the real migrations."""
import os
import uuid
from pathlib import Path

import psycopg
import pytest

from app.config import settings

# Set TEST_DB to run test files at the same time, each on its own database.
TEST_DB = os.environ.get("TEST_DB", "talkmint_test")
_admin_url = settings.DATABASE_URL
settings.DATABASE_URL = _admin_url.rsplit("/", 1)[0] + f"/{TEST_DB}"
settings.GOOGLE_CLIENT_ID = ""
settings.AZURE_SPEECH_KEY = ""
settings.ANTHROPIC_API_KEY = ""
os.environ["PYTHONUTF8"] = "1"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app import database  # noqa: E402
from app.auth import rate_limit  # noqa: E402
from app.main import app  # noqa: E402

database.engine = create_async_engine(settings.database_url("asyncpg"), poolclass=NullPool)
database.SessionLocal = async_sessionmaker(database.engine, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    with psycopg.connect(_admin_url, autocommit=True) as connection:
        connection.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        connection.execute(f"CREATE DATABASE {TEST_DB}")
    command.upgrade(Config(Path(__file__).parents[1] / "alembic.ini"), "head")
    yield
    with psycopg.connect(_admin_url, autocommit=True) as connection:
        connection.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")


@pytest.fixture
def client():
    rate_limit._hits.clear()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def new_user(client):
    def create() -> dict:
        email = f"{uuid.uuid4().hex}@example.com"
        body = {"email": email, "password": "correct horse", "name": "Asha", "is_adult": True}
        response = client.post("/api/v1/auth/register", json=body)
        assert response.status_code == 201, response.text
        tokens = response.json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        return {"email": email, "headers": headers, **tokens}

    return create
