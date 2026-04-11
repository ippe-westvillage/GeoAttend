import base64
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB_PATH = Path(__file__).parent / "test.db"
TEST_DATA_DIR = Path(__file__).parent / ".testdata"
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", f"sqlite+pysqlite:///{TEST_DB_PATH}")
os.environ.setdefault("APP_AUTH_USERNAME", "admin")
os.environ.setdefault("APP_AUTH_PASSWORD", "testpass")
os.environ.setdefault("LOCATION_PROVIDER", "mock")
os.environ.setdefault("APP_ENABLED_EXTENSIONS", "kyoto_su")
os.environ.setdefault(
    "APP_CAMPUS_CATALOG_SNAPSHOT_PATH",
    str(TEST_DATA_DIR / "kyoto_su_campus_catalog.json"),
)
os.environ.setdefault("APP_LOG_DIR", str(TEST_DATA_DIR / "logs"))
os.environ.setdefault("APP_PYICLOUD_SESSION_DIR", str(TEST_DATA_DIR / "pyicloud"))

(TEST_DATA_DIR / "logs").mkdir(parents=True, exist_ok=True)
(TEST_DATA_DIR / "pyicloud").mkdir(parents=True, exist_ok=True)

from app.db.base import Base  # noqa: E402
from app.db.init_db import seed_defaults  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.pyicloud_services import ProviderFactory  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()

    ProviderFactory._provider = None
    yield


@pytest.fixture()
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def auth_header() -> dict[str, str]:
    raw = "admin:testpass".encode("utf-8")
    encoded = base64.b64encode(raw).decode("utf-8")
    return {"Authorization": f"Basic {encoded}"}


@pytest.fixture()
def client(auth_header):
    with TestClient(app) as test_client:
        test_client.headers.update(auth_header)
        yield test_client
