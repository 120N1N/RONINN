#!/usr/bin/env python3
"""Local-lab lifecycle helper for the automated ground-truth experiment.

Only the loopback lab defined in ``lab/docker-compose.yml`` is touched.
``reset`` is refused unless ``--confirm-local-reset`` is supplied.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from experiment_harness.allowlist import LabAllowlist  # noqa: E402
from experiment_harness.config import LAB_DIR, app_base_url  # noqa: E402
from experiment_harness.lab import (  # noqa: E402
    LabCommandError,
    LabManager,
    LabUnavailable,
    check_http_health,
    compose_availability,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Control the isolated CORVUS local lab")
    parser.add_argument("command", choices=["status", "health", "up", "down", "reset"])
    parser.add_argument("--confirm-local-reset", action="store_true", help="required for reset (removes lab volumes)")
    args = parser.parse_args(argv)
    manager = LabManager(compose_file=LAB_DIR / "docker-compose.yml")
    try:
        if args.command == "status":
            availability = compose_availability()
            if not availability.get("available"):
                out = {"status": "BLOCKED", "docker": availability}
            else:
                out = {"status": "AVAILABLE", "docker": availability, "ps": manager.ps()}
        elif args.command == "health":
            allowlist = LabAllowlist.from_env()
            out = {
                "health": {
                    app: check_http_health(app_base_url(app), allowlist)
                    for app in ("juice-shop", "dvwa")
                }
            }
        elif args.command == "up":
            out = manager.up()
        elif args.command == "down":
            out = manager.down(remove_volumes=False)
        else:
            out = manager.reset(confirm_local_reset=args.confirm_local_reset)
    except LabUnavailable as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, ensure_ascii=False, indent=2))
        return 3
    except LabCommandError as exc:
        print(json.dumps({"status": "FAILED", "reason": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
