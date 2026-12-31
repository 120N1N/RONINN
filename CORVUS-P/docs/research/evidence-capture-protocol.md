# Evidence Capture Protocol

- Date: 2026-12-31
- Modules: `experiment_harness/evidence_capture.py`, `experiment_harness/evidence_integrity.py`
- Raw root: `evidence/raw/`
- Normalized root: `evidence/normalized/`
- Manifest: `manifest/evidence_manifest.json`

## 1. Goals

1. Every captured artifact is immutable and hashed with SHA-256 over its actual
   bytes.
2. Missing, failed, and inapplicable evidence are visibly distinct and are never
   represented with fabricated files or hashes.
3. Every binary oracle label links to real captured evidence.
4. Raw evidence is never modified by redaction; redaction is only applied to
   derived normalized/presentation copies.

## 2. Capture statuses

`CAPTURE_STATUSES` is exactly:

- `CAPTURED` — bytes were written to the content-addressed raw store and hashed.
- `NOT_CAPTURED_BY_SOURCE` — the source did not produce the artifact (for
  example a response with no cookies or a browser probe that did not emit an
  expected artifact).
- `CAPTURE_FAILED` — the capture attempt failed (for example network/request
  failure or missing browser executable).
- `NOT_APPLICABLE` — the evidence type is not applicable to the scenario.

Only `CAPTURED` entries carry `file_path`, `sha256`, and `size_bytes`. The other
statuses carry a `reason`, `provenance: not_captured`, no hash, and no file path.
Status counts are tracked separately and never collapsed.

## 3. Raw storage and integrity

- `EvidenceCapture` reuses `backend.core.evidence_storage.EvidenceStore` when
  importable (with a small fallback content-addressed store otherwise).
- Raw files are stored under `evidence/raw/<prefix>/<suffix>.bin` keyed by
  SHA-256. Existing content-addressed objects are not rewritten.
- Immediately after write, the file hash is recomputed and compared with the
  expected digest; mismatch raises `EvidenceIntegrityError`.
- `create_evidence_manifest` verifies every record before writing:
  - a `CAPTURED` record with an existing `file_path` must have a real file and
    its actual SHA-256 (a provided hash must match; fabricated hashes raise).
  - non-captured records must not carry a `sha256`.
  - manifest entries record `path`, `sha256`, and `size_bytes`.
- `verify_evidence_manifest` recomputes hashes and reports `VERIFIED` or
  `MISMATCH`, with changed/missing/added details.
- `verify_evidence_scenario_links` checks that every scenario-scoped evidence
  entry references a known scenario, while run-scoped evidence (`scope` starting
  with `run:`) is counted separately rather than forced to a scenario.

## 4. Evidence ID and scope rules

- Scenario evidence ID:
  `EV-<scenario_id|scope|RUN>-<evidence_type>-<digest[:10]>`
  (characters sanitized to `[A-Za-z0-9_.-]`).
- Unavailable evidence ID:
  `EV-<scenario_id|scope|RUN>-<evidence_type>-<status>` (no digest).
- Scanner output uses run scope `run:<run_id>:<tool_name>` so evidence from
  different tools/runs cannot collide even if output bytes are identical.
- Browser evidence may be produced for XSS scenarios; the scenario ID remains
  the scenario association, and capture methods distinguish artifacts.

## 5. Capture methods

### HTTP exchange

`capture_http_exchange` stores raw request bytes, raw response headers, and raw
response body as separate captured artifacts. The oracle annotates each with
the role (for example `control`, `true_1`, `false_1`, `payload`, login control).
Required evidence for these scenarios is typically `http_request`,
`http_response_headers`, `http_response_body`.

### Browser evidence

`capture_browser_evidence` stores actual Playwright probe outputs when
available: DOM HTML (`browser_dom_snapshot`), console log
(`browser_console_log`), network log (`browser_network_log`), and screenshot
PNG (`browser_screenshot`). When a probe is unavailable, missing artifacts are
recorded as unavailable with a reason instead of fabricated files. In
particular, `browser_dom_snapshot` and `browser_console_log` are required for
XSS `CONFIRMED`.

### Scanner/CORVUS output

`capture_scanner_output` stores actual stdout and stderr with tool, version,
command, exit code, duration, and timestamp metadata. Worker stdout/stderr from
the CORVUS adapter is captured the same way under a run scope.

## 6. Normalized copies and redaction

- After a raw capture, a derived normalized JSON copy is written to
  `evidence/normalized/<scenario_or_scope>/<evidence_id>.json` containing the
  normalized payload, raw path, digest, capture method, and timestamp.
- Redaction (`backend.utils.redaction.redact_value`) is applied to normalized
  payloads and manifest metadata. Raw bytes are untouched.
- The normalized path is recorded in the manifest entry as `normalized_path`.
- Metadata never includes credentials; lab credentials come only from the local
  lab `.env` and are not written to experiment evidence or manifests.

## 7. Manifest lifecycle

- `EvidenceCapture` loads existing entries from
  `manifest/evidence_manifest.json` on initialization and persists after each
  new entry.
- Duplicate evidence IDs are idempotent: the existing entry is returned and the
  manifest is not duplicated.
- The manifest records capture status counts and verification state.
- The pipeline's `capture` phase verifies the evidence manifest and scenario
  links after oracle/orchestrator phases and records the result. If nothing was
  captured, the phase reports `NOT_AVAILABLE` rather than claiming success.

## 8. Tests

Covered by `tests/test_automated_ground_truth_harness.py`:

- SHA-256 matches actual bytes and raw file content.
- Unavailable statuses carry no `sha256`/`file_path`.
- Tampering with a raw file turns verification to `MISMATCH`.
- Fabricated hash in a manifest raises `EvidenceIntegrityError`.
- Non-captured evidence carrying a hash is rejected.
- Unknown scenario evidence links are reported invalid while run-scoped evidence
  is counted separately.
- Oracle/browser/scanner capture tests call the real local fixture and verify
  manifest integrity.
