"""
Shared fixtures.

API tests use FastAPI TestClient (sync) so SQLAlchemy
is not tied to a pytest asyncio loop.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from main import app


@pytest.fixture(scope="session")
def manager_token() -> str:
    return create_access_token("manager@revenueguard.ai", "finance_manager")


@pytest.fixture(scope="session")
def analyst_token() -> str:
    return create_access_token("analyst@revenueguard.ai", "finance_analyst")


@pytest.fixture(scope="session")
def auditor_token() -> str:
    return create_access_token("auditor@revenueguard.ai", "auditor")


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client