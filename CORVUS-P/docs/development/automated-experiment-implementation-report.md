# Automated Ground-Truth Experiment — Implementation Report

- Date: 2026-12-31
- Repository: `D:\folsrc\RONINN\CORVUS-P`
- Harness version: `automated-ground-truth-harness/1.0.0`
- Experiment output root: `experiments/automated_ground_truth/CORVUS_EXPERIMENT`
- Acceptance status: **`IMPLEMENTATION_PARTIAL`**
- Real experiment execution status: **`BLOCKED`** by environment prerequisites

## 1. Executive summary

The automated ground-truth harness is implemented end to end: independent
oracle, immutable raw evidence with SHA-256 integrity, isolated local Docker
lab definition, baseline runner, isolated CORVUS worker/adapter, human review
workflow, layered evaluation engine, versioned dataset exporter, one-command
CLI, and regression tests. All code and documentation deliverables were
created and tests pass.

The real experiment against local Juice Shop and DVWA could **not** be executed
in this environment because Docker/Docker Compose and all external scanner
binaries are absent, no Playwright browser executable was confirmed, and no lab
credentials were supplied. In line with the honesty requirements, the pipeline
reports `BLOCKED`/`NOT_AVAILABLE`, null metrics, and an `EMPTY` dataset with 0
oracle results rather than fabricating any label, hash, scan, or metric.

`IMPLEMENTATION_PARTIAL` is used (not `IMPLEMENTATION_COMPLETE`) because the
harness is implemented and unit/fixture/injected-execution tested, but the real
lab experiment and empirical baseline-vs-CORVUS evaluation remain unexecuted.

## 2. Deliverables

### 2.1 Required top-level modules

| File | Purpose | Status |
| --- | --- | --- |
| `ground_truth_oracle.py` | Wrapper for independent oracle | Created |
| `evidence_capture.py` | Wrapper for raw evidence capture | Created |
| `evidence_integrity.py` | Wrapper for SHA-256 manifest/link verification | Created |
| `dataset_exporter.py` | Wrapper for versioned dataset export | Created |
| `evaluation_engine.py` | Wrapper for evaluation engine | Created |
| `run_experiment.py` | One-command CLI with all required modes/flags | Created |

### 2.2 Harness package (`experiment_harness/`)

- `config.py` — paths/layout, loopback base URL defaults, atomic JSON/JSONL
- `allowlist.py` — loopback/private origin allowlist, redirect re-validation
- `state.py` — execution lock, state file, immutable attempts, resumable runner
- `evidence_integrity.py` — SHA-256 hashing, manifest creation/verification,
  scenario link verification
- `evidence_capture.py` — content-addressed raw capture, distinct unavailable
  statuses, normalized redacted copies, HTTP/browser/scanner capture
- `oracle.py` — independent oracle handlers (headers, banners, cookies, exposed
  files, directory listing, SQLi boolean/login bypass, login attempt, auth
  required, paired access control, XSS reflection + browser)
- `review.py` — blinded case files, AI-ID rejection, immutable decisions,
  conflict adjudication (`ADJUDICATION_PENDING`), sampling queue
- `scenario_catalog.py` — catalog load/selection/validation, finding matching
- `lab.py` — environment preflight probes, allowlist-safe health checks,
  Docker lab manager
- `scanners.py` — bounded baseline scanner commands, real output capture,
  CORVUS parser reuse, `NOT_AVAILABLE`/`PARTIAL`/`COMPLETED` statuses
- `corvus_worker.py` / `corvus_adapter.py` — isolated SQLite worker, blanked
  provider/Cloudflare keys, exact lab origin allowlist, evidence capture
- `evaluation_engine.py` — Sections A–E, binary metrics, eligibility,
  duplicate collapse, abstentions, paired comparison
- `dataset_exporter.py` — JSON/JSONL/CSV export, version suffixes, SHA-256 file
  manifest, historical separation flags
- `pipeline.py` — phases, locking, checkpoints, final run report

### 2.3 Catalog and lab

- `experiments/automated_ground_truth/scenario_catalog.json` — 100 scenarios
  (50 Juice Shop, 50 DVWA; 25 POSITIVE design + 25 NEGATIVE design per app;
  84 DEFINED + 16 UNSUPPORTED).
- `scripts/generate_scenario_catalog.py` — deterministic catalog generator.
- `experiments/automated_ground_truth/lab/docker-compose.yml` — loopback-only
  ports, internal network, pinned images, healthchecks, no `:latest`.
- `experiments/automated_ground_truth/lab/.env.example` — placeholders only;
  `lab/.env` was never created.
- `experiments/automated_ground_truth/lab/dvwa/{Dockerfile,dvwa-entrypoint.sh,php.ini}`
  — DVWA v1.9 pinned commit build and first-run setup.
- `experiments/automated_ground_truth/lab/wordlists/baseline_paths.txt` —
  small bounded wordlist.
- `experiments/automated_ground_truth/lab/scripts/scenario_control.py` —
  lab status/health/up/down/reset helper (`reset` requires explicit
  confirmation).
- `experiments/automated_ground_truth/lab/README.md` — setup/operations.

### 2.4 Tests

`tests/test_automated_ground_truth_harness.py` covers:

- Catalog counts/balance/filtering (100, 50/50, 25/25, 84/16)
- Allowlist acceptance/rejection (public IP, external domain, metadata/link-local,
  credentials in URL, wrong port, external redirect)
- Evidence SHA-256 actual bytes, distinct unavailable statuses, tamper
  detection, fabricated hash rejection, non-captured hash rejection, link
  verification with run-scoped evidence
- Oracle handlers via a local loopback HTTP fixture: header policy,
  exposed file, directory listing vs. soft-404, banner, cookie flags, SQLi
  boolean differential, SQLi login bypass, XSS without/with browser evidence,
  auth required, request failure → `ORACLE_ERROR`/`INCONCLUSIVE`
- Evaluation zero denominators → null/`NOT_AVAILABLE`, eligibility rules,
  layered CORVUS detection vs. validation decision metrics, abstention
  exclusion, duplicate collapse/conflict exclusion, paired comparison, no
  p-values/CI, missing run → `NOT_AVAILABLE`
- Dataset export JSON/JSONL/CSV, real SHA-256 manifest, version auto-suffix,
  historical separation flags, null CSV cells
- Review workflow: conflict → `ADJUDICATION_PENDING`, distinct adjudicator,
  AI-like reviewer IDs rejected, blinded cases hide oracle/scanners/CORVUS/RF,
  immutable serial decisions, deterministic sampling queue
- Execution lock, immutable attempt files, resume skip, `--fresh` archiving
- Baseline runner missing binaries → `NOT_AVAILABLE` with no fabricated
  findings; injected nuclei executable → real parsing + evidence + `PARTIAL`
- CORVUS adapter injected worker → isolated env, blanked keys, SQLite DB,
  exact lab origin, real result saved; failed worker → honest `FAILED` with no
  findings; external target rejected
- Lab compose pinned/loopback/internal/env-example-only contract
- Preflight environment never records secrets
- Full pipeline honest blocked behavior, lock prevents concurrent mutating run
- Docker integration test skipped honestly when Docker is unavailable

### 2.5 Documentation

- `docs/development/automated-ground-truth-architecture-audit.md`
- `docs/research/automated-ground-truth-methodology.md`
- `docs/research/scenario-catalog.md`
- `docs/research/evidence-capture-protocol.md`
- `docs/research/oracle-validation-protocol.md`
- `docs/research/dataset-schema.md`
- `docs/research/baseline-vs-corvus-protocol.md`
- `docs/research/experiment-reproducibility.md`
- `docs/development/automated-experiment-implementation-report.md` (this file)

### 2.6 Frontend cleanup

`frontend/src/pages/ReportsPage.jsx` empty-state wording previously mapped any
non-`tp` filter to "False Positive". It now maps `all`, `tp`, `fp`, `review`,
and `unvalidated` explicitly (including `Manual Review` and `Belum Final`).
Backup of the pre-fix file remains at
`output/work_files/pre_automated_harness_ReportsPage.jsx.bak`.

## 3. Verification evidence

### 3.1 Compile and tests

- `python -m compileall -q experiment_harness run_experiment.py ground_truth_oracle.py evidence_capture.py evidence_integrity.py dataset_exporter.py evaluation_engine.py experiments\automated_ground_truth\lab\scripts\scenario_control.py`
  → passed (`compile ok`).
- `python -m pytest` → **159 passed, 1 skipped, 1 warning in 79.29s**
  - The warning is the pre-existing Starlette `httpx` deprecation in
    `tests/test_evidence_engine.py`.
  - The skipped test is `test_docker_lab_integration_or_honest_skip`: Docker and
    Compose are absent, so real Juice Shop/DVWA integration is honestly skipped.
  - Previous regression baseline was 87 passed; all prior tests remain passing
    (total collected: 160; new harness tests: 31, of which 1 skipped).
- `npm run build` in `frontend/` → passed (Vite build, 1508 modules, built in
  ~6s).

### 3.2 Preflight run

`python run_experiment.py --mode preflight --apps both --scenarios 100`

- Run ID: `RUN-20261231T024024Z-76f36ec6`
- `phases.preflight = COMPLETED`
- `environment_status = BLOCKED`
- Blockers: `DOCKER_COMPOSE_NOT_AVAILABLE`,
  `SCANNER_BINARIES_NOT_AVAILABLE`
- `manifest/environment_manifest.json`:
  - `secrets_recorded: false`
  - Docker binary not found; Compose `NOT_AVAILABLE`
  - Scanners 0/6 available (`nuclei`, `dalfox`, `loxs`, `ffuf`, `sqlmap`,
    `katana`)
  - Python 3.12.7 with importable `yaml`, `requests`, `bs4`, `sklearn`,
    `playwright`; Playwright browser executable not confirmed

### 3.3 Full pipeline run

`python run_experiment.py --mode full --apps both --scenarios 100 --capture-evidence --run-baseline --run-corvus --export-dataset`

Actual phase statuses (from `reports/run_summary.json` and
`reports/final_report.md`):

| Phase | Status |
| --- | --- |
| `preflight` | `COMPLETED` |
| `lab` | `BLOCKED` |
| `oracle` | `BLOCKED` |
| `capture` | `NOT_AVAILABLE` |
| `baseline` | `BLOCKED` |
| `corvus` | `BLOCKED` |
| `evaluate` | `NOT_AVAILABLE` |
| `export` | `COMPLETED` |

Artifacts produced under `CORVUS_EXPERIMENT/`:

- `manifest/evidence_manifest.json`, `manifest/environment_manifest.json`,
  `manifest/dataset_manifest.json`
- `evaluation/evaluation.json` and `evaluation/evaluation_report.md`:
  `status = NOT_AVAILABLE`; 0 eligible binary scenarios; baseline and CORVUS
  metric values are `null`; all five sections (A–E) present.
- `dataset/1.0.0/` with 10 files:
  `scenarios.json`, `scenarios.jsonl`, `oracle_results.json`,
  `ground_truth.jsonl`, `scanner_results_baseline.jsonl`,
  `scanner_results_corvus.jsonl`, `reviews.jsonl`, `dataset.csv`,
  `dataset.jsonl`, `dataset.json`.
  - Dataset version `1.0.0`, status `EMPTY`, `row_count = 100`,
    `oracle_available_row_count = 0`, 10 file entries with actual SHA-256.
  - `separate_from_historical.historical_v7_included = false`,
    `phase10_http_experiment_included = false`.
- `reviews/cases/`: 100 blinded case files
- `reviews/sampling_queue.json`: 100 items, all with reason `ORACLE_NOT_RUN`;
  no reviewer decisions or adjudications were fabricated.
- `state/experiment_state.json`: `oracle_scenarios = {}` (no fabricated oracle
  results); lock released after the run.
- The run reused the preflight run ID from checkpointed state (resume behavior),
  as designed.

## 4. Safety and separation audit

- **No external targets**: all executed requests in tests/pipeline target
  loopback only; external targets are rejected by allowlist tests.
- **No secrets exposed**: root `.env` was not read/printed; experiment manifests
  record no credentials; preflight explicitly sets `secrets_recorded: false`.
  `lab/.env` does not exist; only `.env.example` placeholders were created.
- **CORVUS worker isolation**: tests verify `sqlite:///` DB, `APP_ENV=test`,
  blanked `QWEN_API_KEY`/`RIVER_API_KEY`/`GEMINI_API_KEY`/`OPENROUTER_API_KEY`,
  exact `CORVUS_ALLOWED_LAB_TARGETS`. (Implementation also blanks Cloudflare
  token.)
- **No destructive scanning**: baseline commands bounded; lab reset requires
  `--confirm-local-reset`; no destructive scan was executed (scanners absent).
- **Historical v7 untouched**: no historical archive or manual CSV was modified.
  The 44 v7 findings remain `INCONCLUSIVE`; required v7 statement preserved:
  "24 temuan masuk ke antrean Manual Review, sedangkan 20 temuan lainnya belum
  memiliki hasil validasi AI yang dapat digunakan sebagai keputusan final."
  (20 = 19 unvalidated + 1 validation error `COR-20ECFC`).
- **Random Forest advisory only**: evaluation and export keep RF out of labels
  and ground truth; `random_forest_advisory_only: true` in evaluation output.
- **No git commit/push** performed.

## 5. Blockers and limitations

| Blocker | Impact | Evidence |
| --- | --- | --- |
| Docker/Compose absent | `lab` BLOCKED; no container health; oracle/baseline/CORVUS against lab blocked | `environment_manifest.json`: `docker.executable` `null`, compose `NOT_AVAILABLE` |
| Scanner binaries absent (0/6) | Baseline would be `NOT_AVAILABLE`; no real scanner findings | `environment_manifest.json.scanners` |
| Playwright browser not confirmed | XSS confirmation would downgrade to `LIKELY`/`INCONCLUSIVE` | `environment_manifest.json.python.playwright_browser` |
| `lab/.env` not configured | DVWA/Juice Shop credentials unavailable; harness refuses to create `.env` | file does not exist by design |
| No empirical run | No precision/recall/FP reduction/TP retention can be claimed; metrics null | `evaluation/evaluation.json` (`NOT_AVAILABLE`) |

Additional limitations: 16 catalog scenarios are intentionally `UNSUPPORTED`;
the harness tests oracle/baseline/CORVUS logic with loopback fixtures and
injected executables/workers, which validates behavior but is not a substitute
for real lab execution. No statistical significance or confidence intervals are
computed by design; single runs and duplicate rows are not independent samples.

## 6. Remaining work to reach real results

1. Install Docker + Compose v2 and start the daemon.
2. Copy `lab/.env.example` to `lab/.env` and set unique local credentials.
3. Start the lab (`--mode lab` or compose `up -d --wait`), verify health for
   `http://127.0.0.1:3000` and `http://127.0.0.1:8081`, and complete DVWA
   `setup.php` if auto-setup did not populate tables.
4. Install baseline scanner binaries and Chromium for Playwright if XSS browser
   confirmation is required.
5. Rerun `python run_experiment.py --mode full --apps both --scenarios 100
   --capture-evidence --run-baseline --run-corvus --export-dataset` (use
   `--fresh` and/or a new dataset version to keep runs separate).
6. Perform genuine human review (Reviewer A/B, distinct adjudicator on
   conflicts) on blinded cases; record decisions without AI reviewers.
7. Report metrics only for eligible oracle `CONFIRMED`/`REJECTED` scenarios with
   sufficient captured evidence; keep `LIKELY`/`INCONCLUSIVE`/`ORACLE_ERROR`
   separate and `NOT_AVAILABLE` where data is insufficient.

## 7. Acceptance

- Harness implementation: complete for code, lab definition, CLI, tests, and
  documentation.
- Real experiment: blocked by missing environment prerequisites.
- Final acceptance status: **`IMPLEMENTATION_PARTIAL`**.
- No fabricated labels, evidence hashes, scanner results, or empirical metrics
  were produced.
