"""Scenario catalog loading, filtering, and finding-to-scenario mapping."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence
from urllib.parse import urlparse

from .config import DEFAULT_CATALOG_PATH

CATALOG_SCHEMA = "corvus-automated-ground-truth-scenario-catalog/1.0"
REQUIRED_FIELDS = (
    "scenario_id",
    "application",
    "vulnerability_category",
    "target_endpoint",
    "http_method",
    "parameter",
    "initial_application_state",
    "expected_state",
    "oracle_type",
    "verification_method",
    "required_evidence",
    "scenario_version",
    "setup_script",
    "teardown_script",
    "timeout",
    "execution_status",
)
VALID_APPLICATIONS = ("juice-shop", "dvwa")
VALID_ORACLE_TYPES = (
    "header_policy",
    "exposed_file",
    "directory_listing",
    "xss_reflection",
    "sqli_boolean_differential",
    "sqli_login_bypass",
    "auth_required",
    "access_control_pair",
    "login_attempt",
    "server_banner_disclosure",
    "cookie_flag_policy",
)


class CatalogError(ValueError):
    pass


def load_catalog(path: Optional[Path] = None, *, validate_counts: bool = False) -> Dict[str, Any]:
    catalog_path = Path(path or DEFAULT_CATALOG_PATH)
    if not catalog_path.is_file():
        raise CatalogError(f"scenario catalog not found: {catalog_path}")
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    if data.get("schema") != CATALOG_SCHEMA:
        raise CatalogError("unsupported scenario catalog schema")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise CatalogError("scenario catalog has no scenarios")
    ids = set()
    for idx, scenario in enumerate(scenarios, start=1):
        missing = [f for f in REQUIRED_FIELDS if f not in scenario]
        if missing:
            raise CatalogError(f"scenario #{idx} missing fields: {','.join(missing)}")
        sid = scenario["scenario_id"]
        if sid in ids:
            raise CatalogError(f"duplicate scenario_id: {sid}")
        ids.add(sid)
        if scenario["application"] not in VALID_APPLICATIONS:
            raise CatalogError(f"scenario {sid} has invalid application")
        if scenario["oracle_type"] not in VALID_ORACLE_TYPES:
            raise CatalogError(f"scenario {sid} has invalid oracle_type {scenario['oracle_type']}")
        if scenario["execution_status"] not in ("DEFINED", "UNSUPPORTED"):
            raise CatalogError(f"scenario {sid} has invalid execution_status")
        if scenario["execution_status"] == "UNSUPPORTED" and not scenario.get("unsupported_reason"):
            raise CatalogError(f"unsupported scenario {sid} missing reason")
        if scenario["expected_state"] not in ("VULNERABLE", "NOT_VULNERABLE"):
            raise CatalogError(f"scenario {sid} has invalid expected_state")
    if validate_counts and len(scenarios) != 100:
        raise CatalogError("scenario catalog must contain exactly 100 scenarios for the default experiment")
    return data


def filter_scenarios(
    catalog: Dict[str, Any],
    *,
    apps: Optional[Sequence[str]] = None,
    scenario_count: Optional[int] = None,
    scenario_ids: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    scenarios = list(catalog["scenarios"])
    if scenario_ids:
        wanted = set(scenario_ids)
        selected = [s for s in scenarios if s["scenario_id"] in wanted]
        missing = wanted - {s["scenario_id"] for s in selected}
        if missing:
            raise CatalogError(f"unknown scenario ids: {sorted(missing)}")
        return selected
    if apps:
        wanted_apps = [a for a in apps if a in VALID_APPLICATIONS]
        if "both" in apps:
            wanted_apps = list(VALID_APPLICATIONS)
        if not wanted_apps:
            raise CatalogError(f"no valid apps requested: {apps}")
        scenarios = [s for s in scenarios if s["application"] in wanted_apps]
    if scenario_count is not None and scenario_count > 0:
        if scenario_count < len(scenarios):
            # Balanced round-robin across applications, preserving catalog order.
            by_app: Dict[str, List[Dict[str, Any]]] = {}
            for s in scenarios:
                by_app.setdefault(s["application"], []).append(s)
            ordered_apps = [a for a in VALID_APPLICATIONS if a in by_app]
            balanced: List[Dict[str, Any]] = []
            idx = 0
            while len(balanced) < scenario_count:
                added = False
                for app in ordered_apps:
                    bucket = by_app[app]
                    if idx < len(bucket):
                        balanced.append(bucket[idx])
                        added = True
                        if len(balanced) >= scenario_count:
                            break
                if not added:
                    break
                idx += 1
            scenarios = balanced
    return scenarios


# ---- scanner finding mapping ------------------------------------------------
_CATEGORY_KEYWORDS = {
    "sql injection": ("sql", "sqli", "injection"),
    "cross-site scripting": ("xss", "script"),
    "security headers": ("header", "hsts", "csp", "x-frame", "x-content-type", "referrer", "permissions-policy"),
    "directory listing": ("directory", "dir_listing", "index_of"),
    "exposed files": ("exposed", "sensitive", "file", "backup", "disclosure", "config", "exposure"),
    "authentication": ("auth", "login", "credential", "session", "password"),
    "access control": ("access", "idor", "bola", "authorization", "admin", "privilege", "exposure"),
    "security misconfiguration": ("misconfig", "config", "cookie", "banner", "version", "server", "info", "header", "disclosure"),
}


def _norm_path(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else f"http://placeholder{raw if raw.startswith('/') else '/' + raw}")
    path = parsed.path or "/"
    if len(path) > 1:
        path = path.rstrip("/")
    return path


def _finding_endpoint(finding: Dict[str, Any]) -> str:
    for key in ("endpoint", "url", "target", "matched-at", "matched_at", "host"):
        if finding.get(key):
            return str(finding.get(key))
    return ""


def _category_of_scenario(scenario: Dict[str, Any]) -> str:
    return str(scenario.get("vulnerability_category") or "").strip().lower()


def _finding_matches_category(finding: Dict[str, Any], category: str) -> bool:
    blob = " ".join(
        str(finding.get(k) or "")
        for k in (
            "type", "title", "name", "template", "vulnerability_category", "category",
            "owasp_category", "owasp", "description", "info", "tags",
        )
    ).lower()
    keywords = _CATEGORY_KEYWORDS.get(category, ())
    if any(k in blob for k in keywords):
        return True
    return category and category in blob


def _finding_header_matches(finding: Dict[str, Any], header_name: str) -> bool:
    if not header_name:
        return True
    target = header_name.lower()
    blob = " ".join(
        str(finding.get(k) or "")
        for k in ("type", "title", "header", "header_name", "name", "description")
    ).lower()
    if target in blob:
        return True
    # "content-security-policy" commonly appears as csp / missing_csp_header
    aliases = {
        "content-security-policy": ("csp",),
        "x-content-type-options": ("x_content_type_options", "content-type-options"),
        "x-frame-options": ("x_frame_options", "frame-options"),
        "strict-transport-security": ("hsts", "strict_transport_security"),
        "referrer-policy": ("referrer_policy",),
        "permissions-policy": ("permissions_policy",),
    }
    return any(alias in blob for alias in aliases.get(target, ()))


def finding_matches_scenario(finding: Dict[str, Any], scenario: Dict[str, Any]) -> bool:
    if str(finding.get("application") or "") and str(finding.get("application")) != scenario.get("application"):
        return False
    fpath = _norm_path(_finding_endpoint(finding))
    spath = _norm_path(scenario.get("target_endpoint"))
    if not fpath or not spath or fpath != spath:
        return False
    if not _finding_matches_category(finding, _category_of_scenario(scenario)):
        return False
    sparameter = str(scenario.get("parameter") or "").strip().lower()
    fparameter = str(finding.get("parameter") or finding.get("param") or "").strip().lower()
    if sparameter and fparameter and sparameter != fparameter:
        return False
    params = scenario.get("oracle_params") or {}
    header_name = str(params.get("header_name") or "").strip().lower()
    if header_name:
        if not _finding_header_matches(finding, header_name):
            return False
    return True


def match_findings_to_scenario(
    findings: Iterable[Dict[str, Any]],
    scenario: Dict[str, Any],
) -> List[Dict[str, Any]]:
    return [f for f in (findings or []) if finding_matches_scenario(f, scenario)]
