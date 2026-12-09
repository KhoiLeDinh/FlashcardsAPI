import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base, get_db
from app.api.deps import get_redis

# Dùng DB test riêng hoặc SQLite/Postgres test riêng để không đụng DB dev
TEST_DATABASE_URL = "sqlite:///./test_flashcards.db"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class FakeRedis:
    """Stub đơn giản cho unit/integration test khi không cần Redis thật."""
    def __init__(self):
        self.store: dict[str, str] = {}

    def get(self, key: str):
        return self.store.get(key)

    def set(self, key: str, value: str, ex: int | None = None, nx: bool = False):
        if nx and key in self.store:
            return False
        self.store[key] = value
        return True

    def delete(self, *keys: str):
        for k in keys:
            self.store.pop(k, None)

    def scan_iter(self, match: str = "*"):
        prefix = match[:-1] if match.endswith("*") else match
        return [k for k in list(self.store.keys()) if k.startswith(prefix)]


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def fake_redis():
    return FakeRedis()


@pytest.fixture
def client(fake_redis):
    def _get_test_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def _get_test_redis():
        yield fake_redis

    app.dependency_overrides[get_db] = _get_test_db
    app.dependency_overrides[get_redis] = _get_test_redis
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()