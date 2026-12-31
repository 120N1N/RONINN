# Experiment Reproducibility

- Date: 2026-12-31
- CLI: `run_experiment.py`
- Root: `experiments/automated_ground_truth/CORVUS_EXPERIMENT`
- Catalog: `experiments/automated_ground_truth/scenario_catalog.json`
- Harness version: `automated-ground-truth-harness/1.0.0`

## 1. One-command interface

```powershell
python run_experiment.py `
  --mode full `
  --apps both `
  --scenarios 100 `
  --capture-evidence `
  --run-baseline `
  --run-corvus `
  --export-dataset
```

Modes: `preflight | lab | oracle | capture | baseline | corvus | evaluate |
export | full`.

Flags:

- `--apps both|juice-shop|dvwa`
- `--scenarios N` (1–100; `both` interleaves apps)
- `--root PATH` (experiment output root; must not point at historical data)
- `--catalog PATH` (catalog JSON)
- `--fresh` (archive current state file, start new run ID)
- `--capture-evidence`, `--run-baseline`, `--run-corvus`, `--export-dataset`
  (accepted explicitly; `full` always executes all phases)
- `--corvus-mode quick|standard|deep|full`
- `--dataset-version`, `--overwrite-dataset`
- `--review-sample-fraction`
- `--base-url-juice-shop`, `--base-url-dvwa` (still allowlist-checked)

Exit codes: `0` success, `2` lock/failure. JSON run report is printed to
stdout; full mode also writes `reports/run_summary.json` and
`reports/final_report.md`.

## 2. Prerequisites for a real (unblocked) run

1. **Docker Engine/Desktop + Compose v2** on PATH (`docker compose version`).
2. **Local lab credentials**: copy
   `experiments/automated_ground_truth/lab/.env.example` to `lab/.env` and
   replace placeholders. The harness intentionally never creates or overwrites
   `lab/.env` and never reads root `.env` secrets into evidence.
3. **Optional scanner binaries** on PATH: `nuclei`, `dalfox`, `loxs`, `ffuf`,
   `sqlmap`; `katana` is also probed by preflight. Missing tools are reported
   `NOT_AVAILABLE` and runs become `PARTIAL`.
4. **Chromium for Playwright** for XSS browser confirmation. Without it XSS
   reflections remain `LIKELY`/`INCONCLUSIVE`.
5. Python dependencies currently importable: `yaml`, `requests`, `bs4`,
   `sklearn`, `playwright`.

## 3. Operator workflow

```powershell
# 1. Probe the environment (writes manifest/environment_manifest.json)
python run_experiment.py --mode preflight --apps both --scenarios 100

# 2. Start/validate the isolated lab (loopback-only, pinned images)
python run_experiment.py --mode lab --apps both --scenarios 100
# or manually:
docker compose --project-directory experiments\automated_ground_truth\lab `
  -f experiments\automated_ground_truth\lab\docker-compose.yml up -d --wait

# 3. Optional oracle-only invocation
python run_experiment.py --mode oracle --apps both --scenarios 100

# 4. Full experiment
python run_experiment.py --mode full --apps both --scenarios 100 `
  --capture-evidence --run-baseline --run-corvus --export-dataset

# 5. Lab control (reset requires explicit confirmation; deletes lab volumes)
python experiments\automated_ground_truth\lab\scripts\scenario_control.py status
python experiments\automated_ground_truth\lab\scripts\scenario_control.py health
python experiments\automated_ground_truth\lab\scripts\scenario_control.py down
python experiments\automated_ground_truth\lab\scripts\scenario_control.py reset --confirm-local-reset
```

Default lab endpoints: Juice Shop `http://127.0.0.1:3000`, DVWA
`http://127.0.0.1:8081`. The lab compose binds only `127.0.0.1`, uses an
`internal: true` network `corvus-agt-lab-net`, and pins images by tag + digest
(no `latest`). `lab/.env.example` lists all placeholder credentials; `lab/.env`
must be created by the operator.

## 4. Lab images and provenance

| Service | Image / source | Pin |
| --- | --- | --- |
| Juice Shop | `bkimminich/juice-shop:v20.5.0` | `sha256:c9fee339f833aafdcd7da115c9b99409f2766de5e2882f0267838efafbfedd09` |
| MariaDB (DVWA) | `mariadb:10.11.20` | `sha256:c337adf7a93246ddfda55015e45c8c7a0c7cb04674e4fcde7f8c471dd4f1cf71` |
| PHP base for local DVWA | `php:8.2.37-trixie` | `sha256:c920cf7866c427c21c203fb0e7b1b7996554761bd1c34e5ea646054723df2abb` |
| DVWA source | GitHub tag `v1.9`, commit `3cd38c444249e3a016fc203c79ecb68052283f54` | built locally as `corvus-local/dvwa:v1.9-3cd38c4` |

DVWA first-run schema setup is attempted automatically via `setup.php`; if it
fails, the operator can open `http://127.0.0.1:8081/setup.php` and click
**Create / Reset Database**, then verify `login.php`.

## 5. State, checkpoint, resume, and lock

- `state/experiment.lock` is an exclusive lock; a concurrent mutating run fails
  with exit code 2 instead of corrupting state.
- `state/experiment_state.json` records run ID, phase statuses, oracle scenario
  results, and baseline/CORVUS run references.
- Attempt files are immutable under
  `ground_truth/attempts/<run_id>/<scenario_id>.json`; a repeated attempt for
  the same scenario gets `.attempt1.json`, `.attempt2.json`, etc.; previous
  files are never overwritten.
- Resume skips scenarios already completed in the current run; `--fresh`
  archives the prior state under `state/history/` and starts a new run ID.
- Unsupported scenarios are recorded as `UNSUPPORTED` with a reason.

## 6. Determinism and data integrity

- Raw evidence is content-addressed (SHA-256) and verified after write and in
  the capture phase.
- Manifests record actual file hashes (`evidence_manifest.json`,
  `dataset_manifest.json` file list).
- Dataset export versions are auto-suffixed (`1.0.0-r2`, ...) if a version
  exists, so derived outputs remain immutable across exports unless
  `--overwrite-dataset` is explicitly passed.
- Blinded review case files, deterministic sampling queue score, and immutable
  serial-suffixed review decisions preserve human audit trails.
- Evaluation never fabricates confidence intervals or significance; absent data
  yields `NOT_AVAILABLE` and `null` metrics.

## 7. Actual verification performed in this environment

Environment facts from `manifest/environment_manifest.json`:

- Docker: not available (`docker executable not found on PATH`)
- Compose: `NOT_AVAILABLE`
- Scanner binaries: 0/6 available (`nuclei`, `dalfox`, `loxs`, `ffuf`,
  `sqlmap`, `katana`)
- Python 3.12.7 modules importable: `yaml`, `requests`, `bs4`, `sklearn`,
  `playwright`; Playwright browser executable not confirmed
- `secrets_recorded: false`
- Blockers: `DOCKER_COMPOSE_NOT_AVAILABLE`,
  `SCANNER_BINARIES_NOT_AVAILABLE`

Commands executed:

| Command | Result |
| --- | --- |
| `python -m compileall -q experiment_harness run_experiment.py ground_truth_oracle.py evidence_capture.py evidence_integrity.py dataset_exporter.py evaluation_engine.py experiments\automated_ground_truth\lab\scripts\scenario_control.py` | passed |
| `python -m pytest` | 159 passed, 1 skipped (Docker integration test skipped honestly; Docker absent) |
| `npm run build` in `frontend/` | passed |
| `python run_experiment.py --mode preflight --apps both --scenarios 100` | `preflight: COMPLETED`, environment `BLOCKED` |
| `python run_experiment.py --mode full --apps both --scenarios 100 --capture-evidence --run-baseline --run-corvus --export-dataset` | `preflight: COMPLETED`, `lab: BLOCKED`, `oracle: BLOCKED`, `capture: NOT_AVAILABLE`, `baseline: BLOCKED`, `corvus: BLOCKED`, `evaluate: NOT_AVAILABLE`, `export: COMPLETED` |
| Dataset export | `dataset_version: 1.0.0`, `status: EMPTY`, 100 rows, 0 oracle-available, 10 files with hashes |
| Evaluation | `status: NOT_AVAILABLE`, 0 eligible binary scenarios, metrics `null` |
| Review queue | 100 blinded cases and 100 `ORACLE_NOT_RUN` queue items; no decisions fabricated |
| `lab/.env` | absent (never created by harness/tests) |

Run IDs: preflight `RUN-20261231T024024Z-76f36ec6`; full run reused the same
checkpointed state and produced the artifacts above.

## 8. Reproduction limitations and next steps

To unblock the real experiment:

1. Install Docker Desktop/Engine with Compose v2 and start the daemon.
2. Copy `lab/.env.example` to `lab/.env` and set unique local credentials.
3. Run `preflight` and `lab`; confirm health endpoints for both apps (and run
   DVWA `setup.php` if needed).
4. Install scanner binaries (`nuclei`, `dalfox`, `loxs`, `ffuf`, `sqlmap`) and
   Chromium for Playwright if XSS browser confirmation is required.
5. Rerun `full` (use `--fresh` or a new `--dataset-version` to keep prior
   datasets distinct). Evaluate only on oracle-eligible binary scenarios.
6. Human reviewers A/B must independently review blinded cases; conflicts
   require a distinct adjudicator. AI/automated reviewer IDs are rejected.
