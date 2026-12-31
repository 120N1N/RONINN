"""Test bootstrap: make the unit-test suite runnable without a PostgreSQL server.

The application reads ``DATABASE_URL`` from ``.env`` (which points to PostgreSQL
in local development).  Tests only need the SQLAlchemy models, so when the
caller has not explicitly configured a database we point them at a throwaway
SQLite file before ``backend`` is imported.
"""
import os
import shutil
import tempfile
from pathlib import Path

_TMP_DIR = None

if not os.environ.get("DATABASE_URL"):
    _TMP_DIR = tempfile.mkdtemp(prefix="corvus_pytest_")
    _db_path = (Path(_TMP_DIR) / "test_corvus.db").as_posix()
    os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
    # Keep immutable evidence objects produced by tests out of the repo tree.
    os.environ.setdefault("CORVUS_EVIDENCE_DIR", str(Path(_TMP_DIR) / "evidence_store"))

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("USE_LOCAL_TASK_RUNNER", "true")
if not os.environ.get("JWT_SECRET"):
    # Only used to sign tokens inside the isolated test process.
    os.environ["JWT_SECRET"] = "corvus-test-only-jwt-secret-0123456789abcdef"


def pytest_sessionfinish(session, exitstatus):
    if _TMP_DIR:
        shutil.rmtree(_TMP_DIR, ignore_errors=True)
