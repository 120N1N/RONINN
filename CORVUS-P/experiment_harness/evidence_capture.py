"""Raw evidence capture for the automated ground-truth experiment.

Design rules:
* raw bytes are stored immutably in ``evidence/raw`` via the existing CORVUS
  content-addressed :class:`backend.core.evidence_storage.EvidenceStore`;
* every captured file gets an actual SHA-256 computed from its bytes;
* unavailable evidence is recorded with a distinct status and never gets a
  file path or hash;
* normalized copies live under ``evidence/normalized`` and are redacted for
  presentation; raw files are never rewritten.
"""
from __future__ import annotations

import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Union

import requests

from .config import ensure_experiment_layout
from .evidence_integrity import (
    EvidenceIntegrityError,
    create_evidence_manifest,
    sha256_bytes,
    sha256_file,
    verify_evidence_manifest,
)

try:  # Reuse the existing CORVUS immutable raw store.
    from backend.core.evidence_storage import EvidenceStore
except Exception:  # pragma: no cover - allows standalone use if backend unavailable
    EvidenceStore = None  # type: ignore

try:
    from backend.utils.redaction import redact_text, redact_value
except Exception:  # pragma: no cover
    def redact_text(text: Any) -> Any:  # type: ignore
        return text

    def redact_value(value: Any) -> Any:  # type: ignore
        return value


CAPTURE_STATUSES = ("CAPTURED", "NOT_CAPTURED_BY_SOURCE", "CAPTURE_FAILED", "NOT_APPLICABLE")
UNAVAILABLE_STATUSES = ("NOT_CAPTURED_BY_SOURCE", "CAPTURE_FAILED", "NOT_APPLICABLE")
_PROVENANCE_DIRECT = "direct_capture"


class _FallbackStore:
    """Minimal content-addressed store used only when CORVUS backend import fails."""

    def __init__(self, root: Union[str, Path]):
        self.root = Path(root)
        self.raw_root = self.root / "raw"
        self.normalized_root = self.root / "normalized"

    def path_for(self, digest: str) -> Path:
        digest = digest.lower()
        return self.raw_root / digest[:2] / digest[2:4] / f"{digest}.bin"

    def put_raw(self, content: bytes) -> tuple[str, int, Path]:
        data = bytes(content)
        digest = sha256_bytes(data)
        target = self.path_for(digest)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_bytes(data)
        return digest, len(data), target

    def read_raw(self, digest: str, verify: bool = True) -> bytes:
        target = self.path_for(digest)
        data = target.read_bytes()
        if verify and sha256_bytes(data) != digest.lower():
            raise EvidenceIntegrityError(f"raw evidence {digest} failed hash verification")
        return data

    def verify_all(self) -> Dict[str, Any]:
        checked = 0
        errors = []
        if self.raw_root.is_dir():
            for path in self.raw_root.rglob("*.bin"):
                checked += 1
                if sha256_file(path) != path.stem:
                    errors.append({"path": str(path)})
        return {"checked": checked, "errors": errors, "ok": not errors}


def _safe(value: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(value or "unknown"))[:80] or "unknown"


class EvidenceCapture:
    """Capture API used by the independent oracle and the pipeline."""

    def __init__(self, root: Union[str, Path], manifest_path: Optional[Union[str, Path]] = None):
        self.root = ensure_experiment_layout(root)
        self.store = EvidenceStore(self.root / "evidence") if EvidenceStore is not None else _FallbackStore(self.root / "evidence")
        self.manifest_path = Path(manifest_path) if manifest_path else self.root / "manifest" / "evidence_manifest.json"
        if not self.manifest_path.is_absolute():
            self.manifest_path = self.root / self.manifest_path
        self.entries: List[Dict[str, Any]] = []
        if self.manifest_path.is_file():
            try:
                import json

                data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
                self.entries = list(data.get("entries", []))
            except Exception:
                self.entries = []

    # ---- manifest helpers ------------------------------------------------
    def _persist(self) -> Dict[str, Any]:
        return create_evidence_manifest(self.root, self.entries, self.manifest_path)

    def _find(self, evidence_id: str) -> Optional[Dict[str, Any]]:
        for entry in self.entries:
            if entry.get("evidence_id") == evidence_id:
                return entry
        return None

    def _add_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        existing = self._find(entry["evidence_id"])
        if existing is not None:
            return existing
        self.entries.append(entry)
        self._persist()
        return entry

    def _normalized_path(self, scenario_id: Optional[str], evidence_id: str, scope: Optional[str]) -> Path:
        folder = _safe(scenario_id or scope or "run")
        return self.root / "evidence" / "normalized" / folder / f"{_safe(evidence_id)}.json"

    # ---- capture ---------------------------------------------------------
    def capture_bytes(
        self,
        content: Union[bytes, str],
        *,
        scenario_id: Optional[str],
        evidence_type: str,
        capture_method: str,
        provenance: str = _PROVENANCE_DIRECT,
        metadata: Optional[Dict[str, Any]] = None,
        normalized_payload: Optional[Dict[str, Any]] = None,
        scope: Optional[str] = None,
        related_oracle_result: Optional[str] = None,
    ) -> Dict[str, Any]:
        data = content.encode("utf-8") if isinstance(content, str) else bytes(content)
        digest, size, abs_path = self.store.put_raw(data)
        if sha256_file(abs_path) != digest:
            raise EvidenceIntegrityError("immutable raw store verification failed after write")
        rel = abs_path.resolve().relative_to(self.root.resolve()).as_posix()
        evidence_id = f"EV-{_safe(scenario_id or scope or 'RUN')}-{_safe(evidence_type)}-{digest[:10]}"
        record = {
            "evidence_id": evidence_id,
            "scenario_id": scenario_id,
            "scope": scope,
            "evidence_type": evidence_type,
            "file_path": rel,
            "sha256": digest,
            "size_bytes": size,
            "capture_status": "CAPTURED",
            "capture_method": capture_method,
            "provenance": provenance,
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "immutable": True,
            "metadata": redact_value(metadata or {}),
            "related_oracle_result": related_oracle_result,
        }
        existing = self._find(evidence_id)
        if existing is not None:
            return existing
        # Derived normalized presentation copy: redacted, never the raw file.
        norm_payload = {
            "evidence_id": evidence_id,
            "scenario_id": scenario_id,
            "scope": scope,
            "evidence_type": evidence_type,
            "capture_status": "CAPTURED",
            "sha256": digest,
            "raw_file_path": rel,
            "capture_method": capture_method,
            "captured_at": record["captured_at"],
            "normalized": redact_value(normalized_payload or {}),
        }
        norm_path = self._normalized_path(scenario_id, evidence_id, scope)
        if not norm_path.exists():
            import json

            norm_path.parent.mkdir(parents=True, exist_ok=True)
            norm_path.write_text(json.dumps(norm_payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        record["normalized_path"] = norm_path.resolve().relative_to(self.root.resolve()).as_posix()
        return self._add_entry(record)

    def record_unavailable(
        self,
        *,
        scenario_id: Optional[str],
        evidence_type: str,
        status: str,
        reason: str,
        capture_method: str,
        scope: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if status not in UNAVAILABLE_STATUSES:
            raise ValueError(f"invalid unavailable capture status: {status}")
        evidence_id = f"EV-{_safe(scenario_id or scope or 'RUN')}-{_safe(evidence_type)}-{status}"
        record = {
            "evidence_id": evidence_id,
            "scenario_id": scenario_id,
            "scope": scope,
            "evidence_type": evidence_type,
            "capture_status": status,
            "capture_method": capture_method,
            "provenance": "not_captured",
            "captured_at": None,
            "immutable": False,
            "reason": str(reason or status),
            "metadata": redact_value(metadata or {}),
        }
        return self._add_entry(record)

    # ---- HTTP exchange capture ------------------------------------------
    @staticmethod
    def _raw_request_bytes(response: requests.Response) -> bytes:
        req = response.request
        if req is None:
            return b""
        body = req.body
        if body is None:
            body_bytes = b""
        elif isinstance(body, bytes):
            body_bytes = body
        else:
            body_bytes = str(body).encode("utf-8")
        headers = "".join(f"{k}: {v}\r\n" for k, v in req.headers.items())
        head = f"{req.method} {req.url} HTTP/1.1\r\n{headers}\r\n".encode("utf-8", errors="replace")
        return head + body_bytes

    @staticmethod
    def _raw_response_headers(response: requests.Response) -> bytes:
        headers = "".join(f"{k}: {v}\r\n" for k, v in response.headers.items())
        reason = getattr(response, "reason", "") or ""
        return f"HTTP/1.1 {response.status_code} {reason}\r\n{headers}\r\n".encode("utf-8", errors="replace")

    def capture_http_exchange(
        self,
        *,
        scenario_id: str,
        response: Optional[requests.Response],
        capture_method: str,
        parameter: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        request_error: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Capture raw request, response headers/body and a redacted view.

        If no response exists, only ``CAPTURE_FAILED`` is recorded; no
        placeholder request or response is ever created.
        """
        if response is None:
            record = self.record_unavailable(
                scenario_id=scenario_id,
                evidence_type="http_exchange",
                status="CAPTURE_FAILED",
                reason=request_error or "no HTTP response captured",
                capture_method=capture_method,
                metadata=metadata,
            )
            return {"capture_status": "CAPTURE_FAILED", "evidence_ids": [], "records": [record]}

        req_bytes = self._raw_request_bytes(response)
        resp_headers = self._raw_response_headers(response)
        resp_body = bytes(response.content or b"")
        captured_at = datetime.now(timezone.utc).isoformat()
        base_meta = dict(metadata or {})
        base_meta.update(
            {
                "method": response.request.method if response.request is not None else None,
                "url": response.url,
                "status_code": response.status_code,
                "parameter": parameter,
                "captured_at": captured_at,
            }
        )
        req_rec = self.capture_bytes(
            req_bytes,
            scenario_id=scenario_id,
            evidence_type="http_request",
            capture_method=capture_method,
            metadata=base_meta,
            normalized_payload={"request_line": f"{response.request.method} {response.url}" if response.request is not None else "", "body_preview": redact_text((response.request.body if response.request is not None else "") or "")},
        )
        hdr_rec = self.capture_bytes(
            resp_headers,
            scenario_id=scenario_id,
            evidence_type="http_response_headers",
            capture_method=capture_method,
            metadata=base_meta,
            normalized_payload={"headers": redact_value(dict(response.headers))},
        )
        body_rec = self.capture_bytes(
            resp_body,
            scenario_id=scenario_id,
            evidence_type="http_response_body",
            capture_method=capture_method,
            metadata=base_meta,
            normalized_payload={
                "status_code": response.status_code,
                "headers": redact_value(dict(response.headers)),
                "body_preview": redact_text(resp_body[:32768].decode("utf-8", errors="replace")),
                "body_sha256": sha256_bytes(resp_body),
                "truncated": len(resp_body) > 32768,
            },
        )
        return {
            "capture_status": "CAPTURED",
            "evidence_ids": [req_rec["evidence_id"], hdr_rec["evidence_id"], body_rec["evidence_id"]],
            "records": [req_rec, hdr_rec, body_rec],
        }

    def capture_browser_evidence(
        self,
        *,
        scenario_id: str,
        dom_html: Optional[str],
        console_log: Optional[List[str]],
        screenshot_png: Optional[bytes],
        network_log: Optional[List[Dict[str, Any]]],
        capture_method: str = "playwright_dom_probe",
        error: Optional[str] = None,
        unavailable_reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        records: List[Dict[str, Any]] = []
        ids: List[str] = []
        if unavailable_reason and dom_html is None:
            records.append(
                self.record_unavailable(
                    scenario_id=scenario_id,
                    evidence_type="browser_dom_snapshot",
                    status="CAPTURE_FAILED",
                    reason=unavailable_reason,
                    capture_method=capture_method,
                )
            )
            return {"capture_status": "CAPTURE_FAILED", "evidence_ids": ids, "records": records}
        if error and dom_html is None:
            records.append(
                self.record_unavailable(
                    scenario_id=scenario_id,
                    evidence_type="browser_dom_snapshot",
                    status="CAPTURE_FAILED",
                    reason=error,
                    capture_method=capture_method,
                )
            )
            return {"capture_status": "CAPTURE_FAILED", "evidence_ids": ids, "records": records}
        if dom_html is not None:
            r = self.capture_bytes(
                dom_html.encode("utf-8"),
                scenario_id=scenario_id,
                evidence_type="browser_dom_snapshot",
                capture_method=capture_method,
                metadata={"captured_at": datetime.now(timezone.utc).isoformat()},
                normalized_payload={"dom_preview": redact_text(dom_html[:32768])},
            )
            ids.append(r["evidence_id"])
            records.append(r)
        else:
            records.append(
                self.record_unavailable(
                    scenario_id=scenario_id,
                    evidence_type="browser_dom_snapshot",
                    status="NOT_APPLICABLE",
                    reason="browser DOM not produced for this scenario",
                    capture_method=capture_method,
                )
            )
        if console_log is not None:
            import json

            content = "\n".join(str(line) for line in console_log)
            r = self.capture_bytes(
                content,
                scenario_id=scenario_id,
                evidence_type="browser_console_log",
                capture_method=capture_method,
                normalized_payload={"console": [redact_text(str(line)) for line in console_log[:500]]},
            )
            ids.append(r["evidence_id"])
            records.append(r)
        else:
            records.append(
                self.record_unavailable(
                    scenario_id=scenario_id,
                    evidence_type="browser_console_log",
                    status="NOT_APPLICABLE",
                    reason="console log not produced for this scenario",
                    capture_method=capture_method,
                )
            )
        if screenshot_png:
            r = self.capture_bytes(
                screenshot_png,
                scenario_id=scenario_id,
                evidence_type="browser_screenshot",
                capture_method=capture_method,
                metadata={"content_type": "image/png"},
                normalized_payload={"content_type": "image/png", "bytes": len(screenshot_png)},
            )
            ids.append(r["evidence_id"])
            records.append(r)
        if network_log is not None:
            import json

            r = self.capture_bytes(
                json.dumps(redact_value(network_log), ensure_ascii=False, sort_keys=True),
                scenario_id=scenario_id,
                evidence_type="browser_network_log",
                capture_method=capture_method,
                normalized_payload={"entries": len(network_log)},
            )
            ids.append(r["evidence_id"])
            records.append(r)
        return {"capture_status": "CAPTURED", "evidence_ids": ids, "records": records}

    def capture_scanner_output(
        self,
        *,
        run_id: str,
        tool_name: str,
        stdout: Optional[Union[bytes, str]],
        stderr: Optional[Union[bytes, str]],
        exit_code: Optional[int],
        command: List[str],
        tool_version: Optional[str],
        executed_at: str,
        duration_seconds: Optional[float],
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Register real scanner subprocess output as run-scoped evidence."""
        meta = {
            "tool_name": tool_name,
            "tool_version": tool_version,
            "command": command,
            "exit_code": exit_code,
            "executed_at": executed_at,
            "duration_seconds": duration_seconds,
            **(extra_metadata or {}),
        }
        ids: List[str] = []
        records: List[Dict[str, Any]] = []
        # Tool-specific sub-scope avoids evidence-id collisions when two tools
        # emit identical empty/boilerplate streams; it still starts with run:.
        run_scope = f"run:{run_id}:{tool_name}"
        if stdout is not None:
            r = self.capture_bytes(
                stdout,
                scenario_id=None, scope=run_scope, evidence_type="scanner_stdout",
                capture_method="direct_scanner_subprocess", metadata={**meta, "stream": "stdout"},
                normalized_payload={"stream": "stdout", "text_preview": redact_text(str(stdout)[:32768])},
            )
            ids.append(r["evidence_id"]); records.append(r)
        else:
            records.append(self.record_unavailable(scenario_id=None, scope=run_scope, evidence_type="scanner_stdout", status="NOT_CAPTURED_BY_SOURCE", reason="stdout not produced", capture_method="direct_scanner_subprocess", metadata=meta))
        if stderr is not None:
            r = self.capture_bytes(
                stderr,
                scenario_id=None, scope=run_scope, evidence_type="scanner_stderr",
                capture_method="direct_scanner_subprocess", metadata={**meta, "stream": "stderr"},
                normalized_payload={"stream": "stderr", "text_preview": redact_text(str(stderr)[:32768])},
            )
            ids.append(r["evidence_id"]); records.append(r)
        else:
            records.append(self.record_unavailable(scenario_id=None, scope=run_scope, evidence_type="scanner_stderr", status="NOT_CAPTURED_BY_SOURCE", reason="stderr not produced", capture_method="direct_scanner_subprocess", metadata=meta))
        return {"evidence_ids": ids, "records": records}

    # ---- query / verification -------------------------------------------
    def entries_for_scenario(self, scenario_id: str) -> List[Dict[str, Any]]:
        return [e for e in self.entries if e.get("scenario_id") == scenario_id]

    def link_oracle_result(self, scenario_id: str, result_ref: str, label: Optional[str] = None) -> int:
        updated = 0
        for entry in self.entries:
            if entry.get("scenario_id") == scenario_id and entry.get("capture_status") == "CAPTURED":
                entry["related_oracle_result"] = result_ref
                if label:
                    entry["related_oracle_label"] = label
                updated += 1
        if updated:
            self._persist()
        return updated

    def required_evidence_status(self, scenario_id: str, required_evidence: Iterable[str]) -> Dict[str, Any]:
        required = list(required_evidence or [])
        entries = self.entries_for_scenario(scenario_id)
        captured_types = {e.get("evidence_type") for e in entries if e.get("capture_status") == "CAPTURED"}
        missing = [t for t in required if t not in captured_types]
        return {
            "required": required,
            "captured_types": sorted(t for t in captured_types if t),
            "missing": missing,
            "sufficient": not missing,
        }

    def status_counts(self) -> Dict[str, int]:
        counts = {status: 0 for status in CAPTURE_STATUSES}
        for entry in self.entries:
            status = entry.get("capture_status", "CAPTURE_FAILED")
            counts[status] = counts.get(status, 0) + 1
        return counts

    def verify(self) -> Dict[str, Any]:
        return verify_evidence_manifest(self.root, self.manifest_path)

    def verify_store(self) -> Dict[str, Any]:
        return self.store.verify_all()
