#!/usr/bin/env python3
"""Read-only readiness check for authentic CORVUS E2E / local lab runs.

Reports presence/absence of external scanners (host + optional WSL distro),
Docker engine, browsers, config keys (never their values), models, wordlists,
and the known upstream-Loxs CLI gap. It never scans a target, never calls an
LLM, and never starts or modifies services.

Usage:
    python scripts/check_e2e_readiness.py
    python scripts/check_e2e_readiness.py --json-out readiness.json
    python scripts/check_e2e_readiness.py --no-wsl --strict
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
SCANNERS = ("nuclei", "dalfox", "ffuf", "sqlmap", "loxs")
LLM_KEY_NAMES = ("OPENROUTER_API_KEY", "QWEN_API_KEY", "GEMINI_API_KEY")
WORDLIST_CANDIDATES = (
    ROOT / "wordlists" / "common.txt",
    ROOT / "wordlists" / "directory-list-2.3-small.txt",
)
PROJECT_FILES = {
    "rf_model": ROOT / "models" / "rf_ds5_est100.pkl",
    "legacy_benchmark_csv": ROOT / "docs" / "100_sampel_verifikasi_manual_bab4.csv",
    "benchmark_v2_csv": ROOT / "datasets" / "benchmark_v2" / "benchmark_100_seed42.csv",
    "docker_compose": ROOT / "docker-compose.yml",
    "dockerfile": ROOT / "Dockerfile",
    "loxs_adapter": ROOT / "scripts" / "loxs_cli.py",
    "env_file": ROOT / ".env",
}
BROWSER_CANDIDATES = (
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)


def _run(cmd: List[str], timeout: int = 30) -> Dict[str, Any]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "").strip(),
            "stderr": (proc.stderr or "").strip()[:300],
        }
    except FileNotFoundError:
        return {"ok": False, "returncode": None, "stdout": "", "stderr": "not found"}
    except Exception as exc:  # timeout, permission, etc.
        return {"ok": False, "returncode": None, "stdout": "", "stderr": str(exc)[:300]}


def parse_env_presence(path: Path) -> Dict[str, Any]:
    """Return which relevant keys are non-empty without exposing any value."""
    result: Dict[str, Any] = {
        "path": str(path),
        "exists": path.is_file(),
        "llm_keys_present": [],
        "llm_configured": False,
        "database_scheme": None,
        "encryption_key_present": False,
    }
    if not path.is_file():
        return result
    values: Dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    result["llm_keys_present"] = [k for k in LLM_KEY_NAMES if values.get(k)]
    result["llm_configured"] = bool(result["llm_keys_present"])
    result["encryption_key_present"] = bool(values.get("ENCRYPTION_KEY"))
    db_url = values.get("DATABASE_URL", "")
    if db_url:
        result["database_scheme"] = db_url.split(":", 1)[0].lower()
    return result


def _host_tools() -> Dict[str, Dict[str, Any]]:
    tools: Dict[str, Dict[str, Any]] = {}
    for name in SCANNERS:
        found = shutil.which(name)
        tools[name] = {"present": bool(found), "path": found}
    return tools


def _host_docker() -> Dict[str, Any]:
    found = shutil.which("docker")
    info = {"present": bool(found), "path": found, "engine_running": False, "version": None}
    if found:
        res = _run(["docker", "info", "--format", "{{.ServerVersion}}"], timeout=20)
        info["engine_running"] = bool(res["ok"] and res["stdout"])
        info["version"] = res["stdout"] if res["ok"] else None
        if not res["ok"] and res["stderr"]:
            info["error"] = res["stderr"]
    return info


def _wsl_check(distro: str) -> Dict[str, Any]:
    wsl = shutil.which("wsl")
    info: Dict[str, Any] = {
        "wsl_exe": wsl,
        "distro": distro,
        "available": False,
        "tools": {name: {"present": False, "path": None} for name in SCANNERS},
        "docker": {"present": False, "engine_running": False, "version": None},
    }
    if not wsl:
        return info
    # List distros; wsl.exe output may contain NUL bytes between characters.
    listing = _run(["wsl.exe", "-l", "-q"], timeout=30)
    raw = (listing["stdout"] or "").replace("\x00", "")
    distros = [line.strip() for line in raw.splitlines() if line.strip()]
    info["installed_distros"] = distros
    if distro not in distros:
        info["error"] = f"distro '{distro}' not found"
        return info
    info["available"] = True
    for name in SCANNERS:
        res = _run(["wsl.exe", "-d", distro, "--", "which", name], timeout=45)
        if res["ok"] and res["stdout"]:
            info["tools"][name] = {"present": True, "path": res["stdout"].splitlines()[0]}
    docker_which = _run(["wsl.exe", "-d", distro, "--", "which", "docker"], timeout=45)
    if docker_which["ok"] and docker_which["stdout"]:
        dver = _run(
            ["wsl.exe", "-d", distro, "--", "docker", "info", "--format", "{{.ServerVersion}}"],
            timeout=45,
        )
        info["docker"] = {
            "present": True,
            "path": docker_which["stdout"].splitlines()[0],
            "engine_running": bool(dver["ok"] and dver["stdout"]),
            "version": dver["stdout"] if dver["ok"] else None,
        }
        if not dver["ok"] and dver["stderr"]:
            info["docker"]["error"] = dver["stderr"][:200]
    return info


def _browsers() -> Dict[str, Any]:
    channels = []
    for candidate in BROWSER_CANDIDATES:
        if candidate.is_file():
            channels.append(str(candidate))
    cache_root = Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    bundled = []
    if cache_root.is_dir():
        bundled = sorted(p.name for p in cache_root.iterdir() if p.is_dir())
    return {
        "chrome_or_edge": channels,
        "playwright_cache_dir": str(cache_root),
        "playwright_bundled_dirs": bundled,
        "playwright_bundled_available": any("chromium" in name for name in bundled),
    }


def _wordlists() -> Dict[str, Any]:
    found = [str(p) for p in WORDLIST_CANDIDATES if p.is_file()]
    return {
        "repo_wordlists": found,
        "any_repo_wordlist": bool(found),
        "note": (
            "Dockerfile mengunduh wordlists/common.txt ke /app/wordlists; "
            "run standalone di host membutuhkan wordlist sendiri untuk fase FFuf."
        ),
    }


def build_report(distro: str = "Ubuntu", include_wsl: bool = True) -> Dict[str, Any]:
    host_tools = _host_tools()
    host_docker = _host_docker()
    wsl_info = _wsl_check(distro) if include_wsl else None
    env_info = parse_env_presence(ROOT / ".env")
    browsers = _browsers()
    wordlists = _wordlists()
    files = {name: {"path": str(path), "exists": path.exists()} for name, path in PROJECT_FILES.items()}

    host_names = [n for n in SCANNERS if host_tools[n]["present"]]
    wsl_names = (
        [n for n in SCANNERS if wsl_info["tools"][n]["present"]]
        if wsl_info and wsl_info.get("available")
        else []
    )
    any_engine = host_docker["engine_running"] or bool(
        wsl_info and wsl_info["docker"]["engine_running"]
    )

    gaps: List[str] = []
    missing_anywhere = [
        n for n in SCANNERS if n not in host_names and n not in wsl_names
    ]
    for name in missing_anywhere:
        if name == "loxs":
            gaps.append(
                "scanner 'loxs' tidak ditemukan di host maupun WSL; image Docker memasang "
                "adapter non-interaktif 'scripts/loxs_cli.py' sebagai /usr/local/bin/loxs "
                "(bukan binary upstream coffinxp/loxs v2.1.0 yang berupa menu interaktif "
                "tanpa flag '-u')."
            )
        elif name in ("nuclei", "dalfox", "ffuf", "sqlmap"):
            gaps.append(
                f"scanner '{name}' tidak ditemukan di host maupun WSL; tersedia di dalam "
                "image Docker (Dockerfile) setelah 'docker compose build api'."
            )
        else:
            gaps.append(f"scanner '{name}' tidak ditemukan di host maupun WSL ({distro}).")
    if not any_engine:
        gaps.append(
            "Docker engine tidak berjalan di host maupun WSL; stack container "
            "(api/db/redis) belum bisa dijalankan saat ini."
        )
    if not env_info["llm_configured"]:
        gaps.append("Tidak ada API key LLM yang terisi di .env; AI-BRAIN hanya akan memakai fallback heuristik.")
    if "loxs" in host_names or "loxs" in wsl_names:
        gaps.append(
            "Catatan Loxs: upstream coffinxp/loxs v2.1.0 adalah menu interaktif tanpa flag '-u'; "
            "pastikan yang terpasang adalah adapter non-interaktif (scripts/loxs_cli.py) atau "
            "binary lain yang benar-benar menerima 'loxs -u <url>'."
        )
    if not browsers["playwright_bundled_available"] and not browsers["chrome_or_edge"]:
        gaps.append("Tidak ada browser Playwright/Chrome/Edge untuk DOMValidator.")
    if not any(p["exists"] for p in files.values() if p["path"].endswith("benchmark_v2.csv")):
        # Benchmark v2 is optional for scanning; keep as informational only.
        pass

    five_scanners_anywhere = len(missing_anywhere) == 0
    full_e2e_ready = five_scanners_anywhere and env_info["llm_configured"]
    local_pipeline_ready = bool(host_docker["engine_running"] or any_engine or host_names or wsl_names)

    report: Dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_root": str(ROOT),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "python": platform.python_version(),
        },
        "host": {
            "tools": host_tools,
            "docker": host_docker,
            "browsers": browsers,
        },
        "wsl": wsl_info,
        "config": env_info,
        "wordlists": wordlists,
        "project_files": files,
        "gaps": gaps,
        "summary": {
            "host_scanners_present": host_names,
            "wsl_scanners_present": wsl_names,
            "docker_engine_running": any_engine,
            "all_five_scanners_present_somewhere": five_scanners_anywhere,
            "llm_configured": env_info["llm_configured"],
            "ready_for_local_pipeline": local_pipeline_ready,
            "ready_for_full_e2e": full_e2e_ready,
        },
        "notes": [
            "Skrip ini hanya membaca lingkungan; tidak menjalankan scan atau panggilan LLM.",
            "Kesiapan penuh juga membutuhkan target uji yang sah/berizin dan bukti run nyata.",
        ],
    }
    return report


def _print_human(report: Dict[str, Any]) -> None:
    s = report["summary"]
    print("== CORVUS E2E Readiness ==")
    print(f"Project : {report['project_root']}")
    print(f"Host scanners : {', '.join(s['host_scanners_present']) or '-'}")
    wsl = report.get("wsl")
    if wsl is not None:
        print(
            f"WSL [{wsl['distro']}]: available={wsl['available']} | "
            f"scanners={', '.join(s['wsl_scanners_present']) or '-'} | "
            f"docker_engine={wsl['docker']['engine_running']}"
            + (f" ({wsl['docker']['version']})" if wsl["docker"].get("version") else "")
        )
    print(f"Docker engine (host/WSL): {s['docker_engine_running']}")
    print(f"LLM configured : {s['llm_configured']} ({', '.join(report['config']['llm_keys_present']) or '-'})")
    print(f"Ready local pipeline : {s['ready_for_local_pipeline']}")
    print(f"Ready full 5-scanner E2E : {s['ready_for_full_e2e']}")
    if report["gaps"]:
        print("\nGaps:")
        for gap in report["gaps"]:
            print(f" - {gap}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wsl-distro", default="Ubuntu")
    parser.add_argument("--no-wsl", action="store_true", help="skip WSL probing")
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--strict", action="store_true", help="exit 1 if not ready_for_full_e2e")
    args = parser.parse_args(argv)

    report = build_report(distro=args.wsl_distro, include_wsl=not args.no_wsl)
    _print_human(report)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nJSON report: {args.json_out}")
    if args.strict and not report["summary"]["ready_for_full_e2e"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
