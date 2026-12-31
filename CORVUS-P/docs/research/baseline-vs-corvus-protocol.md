# Baseline vs CORVUS Protocol

- Date: 2026-12-31
- Modules: `experiment_harness/scanners.py`, `experiment_harness/corvus_adapter.py`,
  `experiment_harness/corvus_worker.py`, `experiment_harness/evaluation_engine.py`
- Evaluation output: `evaluation/evaluation.json`, `evaluation/evaluation_report.md`

## 1. Objective

Compare external baseline scanners and CORVUS on the same local lab targets and
the same 100-scenario catalog, without conflating detection, validation,
evidence capture, or human review.

```text
Same allowlisted lab origin + same catalog scenarios
        ├── Baseline arms: nuclei, dalfox, ffuf, sqlmap, loxs (if installed)
        └── CORVUS arm: isolated worker running Orchestrator.run_scan
                    ↓
       Scenario matching + layered evaluation
                    ↓
       Paired comparison only on jointly eligible scenarios
```

## 2. Safety preconditions

Before either arm runs, the pipeline requires:

1. `preflight` completed with no blocking lab/scanner condition for the arm.
2. Lab health check succeeded for the target application origin (loopback
   `127.0.0.1:3000` Juice Shop, `127.0.0.1:8081` DVWA by default).
3. Base URL passes `LabAllowlist`; only loopback/private lab origins are
   accepted.
4. No destructive scanning: bounded rates/timeouts, no DoS/fuzz/intrusive
   template classes for nuclei, small local wordlist for ffuf, low-risk
   `sqlmap` level/risk.

If the lab health check fails or Docker is unavailable, baseline and CORVUS
phases are recorded as `BLOCKED`; no scan is simulated.

## 3. Baseline arm

`BaselineRunner.run_app(app, base_url, run_id)` iterates:

| Tool | Bounded command summary | Parser |
| --- | --- | --- |
| `nuclei` | `-u <url> -jsonl -silent -severity low,medium,high,critical -etags dos,fuzz,headless,intrusive,brute-force -timeout 5 -retries 0 -rate-limit 20 -max-host-error 3` | `Parser.parse_nuclei` |
| `dalfox` | `url <url> --silent --worker 1 --delay 100 --timeout 10 --retries 0` | `Parser.parse_dalfox` |
| `ffuf` | `-u <url>/FUZZ -w lab/wordlists/baseline_paths.txt -mc 200,204,301,302,307,401,403 -rate 20 -t 2 -s -of json` | `Parser.parse_ffuf_json` |
| `sqlmap` | `-u <url> --batch --level=1 --risk=1 --timeout=5 --retries=0 --threads=1 --smart` | `Parser.parse_sqlmap` |
| `loxs` | `-u <url>` | `Parser.parse_loxs` |

Behavior:

- Missing binary → tool result `status = NOT_AVAILABLE`, `executed = false`,
  no findings, no evidence ids.
- Executed tool → real subprocess capture, tool version query, stdout/stderr
  captured as run-scoped raw evidence (`scope = run:<run_id>:<tool_name>`),
  findings parsed by existing CORVUS `Parser`.
- Run status:
  - `NOT_AVAILABLE` when no tool executed;
  - `PARTIAL` when at least one tool executed but some are unavailable/failed;
  - `COMPLETED` when all tools executed without failure.
- Result written to `scanner_results/baseline/<run_id>.json`; each finding is
  annotated with `application` and `baseline_tool`.
- Baseline metrics are computed per scenario from whether any matched finding
  exists. Duplicate findings for the same scenario are collapsed to a single
  scenario outcome and never add independent samples.

Current environment: all five baseline binaries are absent, so preflight logs
`SCANNER_BINARIES_NOT_AVAILABLE`; a real run would be `NOT_AVAILABLE` (verified
by test with a missing-binary `which` stub). A unit test with an injected
`nuclei` executable verifies real-output parsing, evidence capture, and
`PARTIAL` status for the other missing tools.

## 4. CORVUS arm

`CorvusRunner.run_app(app, base_url, mode)` launches an isolated subprocess
worker (`corvus_worker.py`) that calls `Orchestrator.run_scan`.

Isolated environment:

- Dedicated SQLite database per run (file under experiment state), passed as
  `DATABASE_URL=sqlite:///...`.
- `APP_ENV=test`, experiment-only `JWT_SECRET`.
- LLM/provider keys blanked: `QWEN_API_KEY`, `RIVER_API_KEY`,
  `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, and Cloudflare tunnel token are set to
  empty strings so the experiment does not call live AI providers or expose
  credentials.
- `CORVUS_ALLOWED_LAB_TARGETS` set to the exact lab origin.
- Worker stdout/stderr captured as run-scoped evidence and summarized as
  `_process`.
- Findings normalized with `application`, `validation_status` preserved from
  CORVUS validation; worker failure yields `status = FAILED`, zero findings,
  and `worker_error` (no fabricated results).
- Result written to `scanner_results/corvus/<run_id>.json`.

Note: the worker reuses CORVUS orchestration, but experiment evidence,
evaluation labels, and Random Forest are kept separate. Random Forest output is
`ADVISORY_ONLY` and never enters ground truth.

## 5. Scenario matching

`scenario_catalog.finding_matches_scenario` and `match_findings_to_scenario`
match normalized findings to catalog scenarios using application, endpoint
path, category, and for header findings the specific header name. Matching is
deterministic and shared by evaluation and dataset export.

## 6. Layered evaluation (Sections A–E)

- **A. Dataset coverage**: selected scenarios, DEFINED/UNSUPPORTED counts,
  eligible binary scenarios, excluded scenarios with reasons, duplicate rows
  collapsed, conflicting duplicate scenarios excluded.
- **B. Oracle/evidence quality**: oracle label and status counts, evidence
  sufficiency, capture status counts, review state summary.
- **C. Baseline**: binary detection metrics on eligible binary scenarios.
- **D. CORVUS**:
  - detection layer: any matched CORVUS finding counts as detected (including
    unvalidated/likely/rejected findings);
  - validation-decision layer: only `CONFIRMED` predicts positive and only
    `REJECTED` predicts negative; `LIKELY`/`INCONCLUSIVE`/`UNVALIDATED` are
    abstentions, counted and excluded from binary metrics.
- **E. Paired comparison**: scenarios eligible for both arms with
  non-abstaining CORVUS decisions and completed runs. Reports absolute/relative
  false-positive reduction and true-positive retention. If either arm is missing
  or the paired set is empty, status is `NOT_AVAILABLE` with null values.

Metric rules:

- Binary metrics only on oracle `CONFIRMED`/`REJECTED` with
  `oracle_status == VERIFIED`, `evidence_sufficient == true`, and at least one
  captured evidence reference in the manifest.
- `LIKELY`, `INCONCLUSIVE`, `ORACLE_ERROR`, `UNSUPPORTED`, and missing oracle
  results are excluded from binary metrics and reported separately.
- Zero denominators produce `null` and `NOT_AVAILABLE` section status, never 0.
- No confidence intervals or significance tests are emitted. Duplicate scans
  or rows are not independent samples.

## 7. Actual run status in this environment

`python run_experiment.py --mode full --apps both --scenarios 100 --capture-evidence --run-baseline --run-corvus --export-dataset`:

| Phase | Status | Reason |
| --- | --- | --- |
| `preflight` | `COMPLETED` | Environment probed honestly |
| `lab` | `BLOCKED` | Docker/Compose absent |
| `oracle` | `BLOCKED` | Lab unreachable |
| `capture` | `NOT_AVAILABLE` | No evidence captured |
| `baseline` | `BLOCKED` | Lab unreachable; scanner binaries absent |
| `corvus` | `BLOCKED` | Lab unreachable |
| `evaluate` | `NOT_AVAILABLE` | 0 eligible binary scenarios; metrics null |
| `export` | `COMPLETED` | Empty dataset `1.0.0` written (100 rows) |

No baseline-vs-CORVUS empirical comparison exists yet. The harness and tests
validate the logic with local fixtures and injected executables/workers, but
real lab performance claims remain `NOT_AVAILABLE` until the blockers are
resolved.
