# -*- coding: utf-8 -*-
"""Phase 5 API validation/regression smoke (30 Dec 2026). Read-only, temp SQLite."""
import json
import os
import sys
import tempfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

TMP = tempfile.mkdtemp(prefix="corvus_phase5_api_")
REPO = str(Path(__file__).resolve().parents[1])
if REPO not in sys.path:
    sys.path.insert(0, REPO)
os.chdir(REPO)
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(TMP) / "api.db").as_posix()
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("USE_LOCAL_TASK_RUNNER", "true")
os.environ.setdefault("JWT_SECRET", "corvus-phase5-smoke-jwt-secret-0123456789abcdef")

from fastapi.testclient import TestClient  # noqa: E402
from backend.app import app  # noqa: E402


def main():
    client = TestClient(app)
    res = {"schema": "phase5-api-validation/1.0", "generated_at": "2026-12-30", "checks": {}}
    r = client.get("/openapi.json")
    res["checks"]["openapi_status"] = r.status_code
    spec = r.json() if r.status_code == 200 and r.headers.get("content-type", "").startswith("application/json") else {}
    paths = sorted(spec.get("paths", {}).keys())
    res["checks"]["openapi_path_count"] = len(paths)
    res["checks"]["has_health_path"] = "/api/health" in paths
    res["checks"]["has_auth_paths"] = any("/auth" in p for p in paths)
    res["checks"]["openapi_valid_version"] = str(spec.get("openapi", "")).startswith("3.")
    res["checks"]["sample_paths"] = paths[:12]

    h = client.get("/api/health")
    res["checks"]["health_http_status"] = h.status_code
    try:
        hj = h.json()
    except Exception:
        hj = None
    res["checks"]["health_json"] = hj if isinstance(hj, dict) else str(h)[:200]

    # Verify a protected GET endpoint enforces authentication
    probe_path = "/api/auth/me" if "/api/auth/me" in paths else None
    res["checks"]["unauthenticated_probe_path"] = probe_path
    unauth_status = None
    if probe_path:
        pr = client.get(probe_path)
        unauth_status = pr.status_code
    res["checks"]["unauthenticated_status"] = unauth_status

    failures = []
    if res["checks"]["openapi_status"] != 200:
        failures.append("openapi_status != 200")
    if not res["checks"]["has_health_path"]:
        failures.append("missing /api/health")
    if not res["checks"]["openapi_valid_version"]:
        failures.append("invalid openapi version")
    if res["checks"]["health_http_status"] != 200:
        failures.append("health HTTP != 200")
    if unauth_status not in (401, 403, None):
        failures.append("unauthenticated access to protected path returned %s" % unauth_status)
    res["failures"] = failures
    res["status"] = "PASS" if not failures else "FAIL"
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
