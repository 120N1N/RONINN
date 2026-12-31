"""Local Docker lab detection and lifecycle control.

No container is started when Docker/Docker Compose is unavailable.  All state
reported here comes from real command probes; blockers are returned as
``BLOCKED``/``NOT_AVAILABLE`` and never replaced with assumed success.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence
from urllib.parse import urljoin

import requests

from .allowlist import LabAllowlist, TargetRejected
from .config import (
    DEFAULT_APP_BASE_URLS,
    HARNESS_VERSION,
    LAB_COMPOSE_FILE,
    LAB_DIR,
    app_base_url,
    atomic_write_json,
    utc_now_iso,
)

BUILD_TOOLS = ("nuclei", "dalfox", "loxs", "ffuf", "sqlmap", "katana")
PYTHON_MODULES = ("yaml", "requests", "bs4", "sklearn", "playwright")
LAB_SERVICES = ("juice-shop", "dvwa", "dvwa-db")
IMAGE_REFERENCES = {
    "juice-shop": "bkimminich/juice-shop:v20.5.0",
    "dvwa": "corvus-local/dvwa:v1.9-3cd38c4",
    "dvwa-db": "mariadb:10.11.20",
}


class LabUnavailable(RuntimeError):
    """Raised when a lab lifecycle action is blocked by the environment."""


class LabCommandError(RuntimeError):
    pass


def _which(name: str) -> Optional[str]:
    return shutil.which(name)


def _run_probe(command: Sequence[str], timeout: int = 20) -> Dict[str, Any]:
    try:
        proc = subprocess.run(
            list(command),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
        return {"ok": proc.returncode == 0, "returncode": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    except Exception as exc:
        return {"ok": False, "returncode": None, "stdout": "", "stderr": f"{type(exc).__name__}: {exc}"}


def docker_binary() -> Optional[str]:
    return _which("docker") or _which("docker.exe")


def compose_availability() -> Dict[str, Any]:
    docker = docker_binary()
    if not docker:
        return {"available": False, "docker_binary": None, "compose": "NOT_AVAILABLE", "reason": "docker executable not found on PATH"}
    probe = _run_probe([docker, "compose", "version"], timeout=20)
    info = _run_probe([docker, "info", "--format", "{{.ServerVersion}}"], timeout=20)
    return {
        "available": bool(probe["ok"] and info["ok"]),
        "docker_binary": docker,
        "docker_info_ok": bool(info["ok"]),
        "compose": "AVAILABLE" if probe["ok"] else "NOT_AVAILABLE",
        "compose_version": probe["stdout"] if probe["ok"] else None,
        "daemon": "AVAILABLE" if info["ok"] else "BLOCKED",
        "reason": None if (probe["ok"] and info["ok"]) else (probe["stderr"] or info["stderr"] or "docker daemon/compose unavailable"),
    }


def scanner_availability() -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    available = 0
    for tool in BUILD_TOOLS:
        path = _which(tool)
        version = None
        if path:
            probe = _run_probe([path, "--version"], timeout=10)
            if not probe["ok"]:
                probe = _run_probe([path, "-version"], timeout=10)
            version = (probe["stdout"] or probe["stderr"] or "").splitlines()[0] if (probe["stdout"] or probe["stderr"]) else None
            available += 1
        result[tool] = {"available": bool(path), "path": path, "version": version}
    return {
        "status": "AVAILABLE" if available == len(BUILD_TOOLS) else ("PARTIAL" if available else "NOT_AVAILABLE"),
        "available_count": available,
        "required_count": len(BUILD_TOOLS),
        "tools": result,
    }


def python_environment() -> Dict[str, Any]:
    modules: Dict[str, Any] = {}
    for name in PYTHON_MODULES:
        try:
            module = __import__(name)
            modules[name] = {"available": True, "version": getattr(module, "__version__", None)}
        except Exception as exc:
            modules[name] = {"available": False, "error": f"{type(exc).__name__}: {exc}"}
    playwright_browser = None
    if modules.get("playwright", {}).get("available"):
        # Browser executable discovery is optional and never downloads anything.
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as pw:
                playwright_browser = {"chromium_executable": pw.chromium.executable_path}
        except Exception as exc:
            playwright_browser = {"chromium_executable": None, "error": f"{type(exc).__name__}: {exc}"}
    return {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "modules": modules,
        "playwright_browser": playwright_browser,
    }


def _safe_base_urls() -> Dict[str, Any]:
    urls: Dict[str, Any] = {}
    origins: List[str] = []
    for app, default in DEFAULT_APP_BASE_URLS.items():
        url = app_base_url(app)
        entry: Dict[str, Any] = {"url": url, "allowlisted": False, "safe": False}
        try:
            origin = "/".join(url.split("/")[:3])
            origins.append(origin)
        except Exception:
            pass
        urls[app] = entry
    try:
        allow = LabAllowlist.from_env(origins)
        for app, entry in urls.items():
            try:
                allow.check_url(entry["url"])
                entry["allowlisted"] = True
                entry["safe"] = True
            except TargetRejected as exc:
                entry["error"] = str(exc)
    except TargetRejected as exc:
        for entry in urls.values():
            entry["error"] = str(exc)
    return {"apps": urls, "allowed_origins": allow.origins() if 'allow' in locals() else []}


def preflight_environment() -> Dict[str, Any]:
    """Collect non-secret environment facts for the experiment manifest."""
    docker = compose_availability()
    scanners = scanner_availability()
    python_env = python_environment()
    targets = _safe_base_urls()
    blockers: List[str] = []
    if not docker.get("available"):
        blockers.append("DOCKER_COMPOSE_NOT_AVAILABLE")
    if scanners["status"] != "AVAILABLE":
        blockers.append("SCANNER_BINARIES_NOT_AVAILABLE")
    if not all(entry.get("safe") for entry in targets["apps"].values()):
        blockers.append("LAB_TARGET_NOT_ALLOWLISTED")
    lab_script = LAB_DIR / "scripts" / "scenario_control.py"
    return {
        "schema": "corvus-automated-ground-truth-environment/1.0",
        "generated_at": utc_now_iso(),
        "harness_version": HARNESS_VERSION,
        "docker": docker,
        "scanners": scanners,
        "python": python_env,
        "targets": targets,
        "lab": {
            "compose_file": str(LAB_COMPOSE_FILE),
            "compose_file_present": LAB_COMPOSE_FILE.is_file(),
            "env_example_present": (LAB_DIR / ".env.example").is_file(),
            "env_file_present": (LAB_DIR / ".env").is_file(),
            "scenario_control_present": lab_script.is_file(),
            "services": list(LAB_SERVICES),
            "image_references": IMAGE_REFERENCES,
        },
        "blockers": blockers,
        "status": "BLOCKED" if blockers else "READY",
        "secrets_recorded": False,
        "note": "Only availability flags and public version strings are recorded; no environment values or secrets are stored.",
    }


def write_environment_manifest(root: Path, environment: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    env = environment or preflight_environment()
    atomic_write_json(Path(root) / "manifest" / "environment_manifest.json", env)
    return env


def check_http_health(url: str, allowlist: LabAllowlist, timeout: float = 5.0) -> Dict[str, Any]:
    try:
        allowlist.check_url(url)
    except TargetRejected as exc:
        return {"url": url, "healthy": False, "reason": str(exc), "status": "BLOCKED"}
    session = requests.Session()
    session.trust_env = False
    try:
        resp = session.get(url, timeout=timeout, allow_redirects=False, verify=False)
        location = resp.headers.get("Location")
        if location:
            allowlist.check_redirect(url, urljoin(url, location))
        healthy = 200 <= resp.status_code < 500
        return {
            "url": url,
            "healthy": healthy,
            "http_status": resp.status_code,
            "location": resp.headers.get("Location"),
            "status": "HEALTHY" if healthy else "UNHEALTHY",
            "checked_at": utc_now_iso(),
        }
    except Exception as exc:
        return {"url": url, "healthy": False, "status": "UNREACHABLE", "reason": f"{type(exc).__name__}: {exc}", "checked_at": utc_now_iso()}


def wait_for_health(urls: Dict[str, str], allowlist: LabAllowlist, *, attempts: int = 30, delay: float = 2.0, sleep: Callable[[float], None] = None) -> Dict[str, Any]:
    import time

    sleeper = sleep or time.sleep
    results: Dict[str, Any] = {}
    for app, url in urls.items():
        last: Dict[str, Any] = {}
        for attempt in range(max(1, attempts)):
            last = check_http_health(url, allowlist)
            if last.get("healthy"):
                break
            if attempt + 1 < attempts:
                sleeper(delay)
        results[app] = last
    return {
        "status": "HEALTHY" if all(v.get("healthy") for v in results.values()) else "UNHEALTHY",
        "apps": results,
        "checked_at": utc_now_iso(),
    }


class LabManager:
    """Thin wrapper around ``docker compose`` with no destructive default."""

    def __init__(
        self,
        compose_file: Path = LAB_COMPOSE_FILE,
        project_name: str = "corvus-agt-lab",
        runner: Optional[Callable[..., subprocess.CompletedProcess]] = None,
    ):
        self.compose_file = Path(compose_file)
        self.project_dir = self.compose_file.parent
        self.project_name = project_name
        self._runner = runner or subprocess.run

    def _docker(self) -> str:
        binary = docker_binary()
        if not binary:
            raise LabUnavailable("docker executable not found on PATH; lab lifecycle is BLOCKED")
        return binary

    def _base_command(self) -> List[str]:
        return [
            self._docker(), "compose",
            "--project-directory", str(self.project_dir),
            "-f", str(self.compose_file),
            "-p", self.project_name,
        ]

    def _run(self, args: Sequence[str], timeout: int = 300) -> subprocess.CompletedProcess:
        command = self._base_command() + list(args)
        return self._runner(command, capture_output=True, text=True, timeout=timeout, check=False, cwd=str(self.project_dir))

    def config_check(self) -> Dict[str, Any]:
        if not self._docker():
            raise LabUnavailable("docker executable not found on PATH")
        proc = self._run(["config", "--quiet"], timeout=60)
        return {
            "status": "VALID" if proc.returncode == 0 else "INVALID",
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "").strip(),
            "stderr": (proc.stderr or "").strip(),
        }

    def up(self, *, wait: bool = True, wait_timeout: int = 180) -> Dict[str, Any]:
        if not self._docker():
            raise LabUnavailable("docker executable not found on PATH; lab startup is BLOCKED")
        if not (self.project_dir / ".env").is_file():
            raise LabUnavailable(
                "lab .env is missing; copy experiments/automated_ground_truth/lab/.env.example and set local lab credentials"
            )
        proc = self._run(["up", "-d", "--wait", "--wait-timeout", str(wait_timeout)], timeout=wait_timeout + 30)
        if proc.returncode != 0:
            raise LabCommandError(f"docker compose up failed: {(proc.stderr or proc.stdout or '').strip()[:500]}")
        return {"status": "STARTED", "returncode": proc.returncode, "stdout": (proc.stdout or "").strip()[-2000:]}

    def down(self, *, remove_volumes: bool = False) -> Dict[str, Any]:
        if not self._docker():
            raise LabUnavailable("docker executable not found on PATH; lab teardown is BLOCKED")
        args = ["down"]
        if remove_volumes:
            args.append("-v")
        proc = self._run(args, timeout=180)
        return {"status": "STOPPED" if proc.returncode == 0 else "FAILED", "returncode": proc.returncode, "stderr": (proc.stderr or "").strip()}

    def ps(self) -> Dict[str, Any]:
        if not self._docker():
            raise LabUnavailable("docker executable not found on PATH")
        proc = self._run(["ps", "--format", "json"], timeout=60)
        return {"returncode": proc.returncode, "stdout": (proc.stdout or "").strip(), "stderr": (proc.stderr or "").strip()}

    def reset(self, *, confirm_local_reset: bool = False) -> Dict[str, Any]:
        """Reset the local lab only with an explicit confirmation flag."""
        if not confirm_local_reset:
            return {
                "status": "REFUSED",
                "reason": "reset requires confirm_local_reset=True (CLI: --confirm-local-reset); no destructive action taken",
            }
        self.down(remove_volumes=True)
        return self.up()
