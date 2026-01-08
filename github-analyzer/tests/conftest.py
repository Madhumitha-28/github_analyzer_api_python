"""
Pytest fixtures and configuration.
Provides test database, client, and mock data.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


# Test database URL (SQLite for testing)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def test_db():
    """Create test database engine and session."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    TestSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False
    )
    
    async with TestSessionLocal() as session:
        yield session
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_db):
    """Create test HTTP client with database override."""
    
    async def override_get_db():
        yield test_db
    
    app.dependency_overrides[get_db] = override_get_db
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest.fixture
def mock_github_response():
    """Mock GitHub API response data."""
    return {
        "id": 123456789,
        "name": "fastapi",
        "full_name": "fastapi/fastapi",
        "owner": {
            "login": "fastapi"
        },
        "description": "FastAPI framework, high performance, easy to learn",
        "html_url": "https://github.com/fastapi/fastapi",
        "homepage": "https://fastapi.tiangolo.com",
        "language": "Python",
        "stargazers_count": 75000,
        "forks_count": 6000,
        "watchers_count": 75000,
        "open_issues_count": 500,
        "size": 12000,
        "fork": False,
        "archived": False,
        "private": False,
        "created_at": "2018-12-08T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
        "pushed_at": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def sample_repository_create():
    """Sample repository create request."""
    return {
        "repo_url": "https://github.com/fastapi/fastapi"
    }


@pytest.fixture
def sample_repository_update():
    """Sample repository update request."""
    return {
        "refresh": True
    }
