# Automated Ground-Truth Methodology

- Date: 2026-12-31
- Harness version: `automated-ground-truth-harness/1.0.0`
- Scope: local OWASP Juice Shop and DVWA lab containers only

## 1. Research problem

CORVUS combines scanner output, finding normalization, evidence storage, and an
advisory Random Forest model. Evaluating whether CORVUS improves vulnerability
validation requires labels that are independent of CORVUS itself. Manual
labeling of every scenario is costly and hard to reproduce; scanner severity or
expected application behavior are not acceptable substitutes for ground truth.

This methodology builds an automated, independent oracle over a controlled
local lab, captures immutable evidence for every oracle decision, and evaluates
baseline scanners and CORVUS on identical scenarios.

## 2. Design principles

1. **Independence**: the oracle never reads scanner results, Random Forest
   scores, CORVUS validation statuses, or severity fields. It issues its own
   requests against the allowlisted local target.
2. **Design hypothesis vs. ground truth**: `expected_design` (`POSITIVE` or
   `NEGATIVE`) in the catalog only describes the intended scenario. The actual
   label is decided at run time by oracle verification.
3. **Evidence before labels**: every binary label must reference captured,
   hash-verified evidence. Missing or insufficient evidence downgrades the label
   (`LIKELY`/`INCONCLUSIVE`) instead of producing a binary label.
4. **Honest absence**: missing tools, unreachable lab services, or unsupported
   scenarios are reported as `BLOCKED`, `NOT_AVAILABLE`, or `UNSUPPORTED`, never
   as zero-valued metrics or fabricated findings.
5. **Layered evaluation**: orchestration, normalization/deduplication, evidence
   capture, oracle ground truth, CORVUS detection, CORVUS validation decisions,
   and human review are measured separately.
6. **Human oversight**: deterministic oracle-passed scenarios are still placed
   in a blinded human sampling/audit queue. Conflict review requires distinct
   human reviewers and an independent adjudicator.

## 3. Scenario catalog

The catalog contains 100 scenarios: 50 Juice Shop and 50 DVWA, with 25
`POSITIVE` design and 25 `NEGATIVE` design scenarios per application. Of these,
84 are `DEFINED` (47 Juice Shop, 37 DVWA) and 16 are `UNSUPPORTED` (3 Juice
Shop directory listing, 3 DVWA directory listing, 10 DVWA access-control
scenarios that require accounts/state not available in the standard lab
setup). See `scenario-catalog.md`.

## 4. Oracle verification

Each scenario names an `oracle_type` and parameters. The independent oracle
implements handlers for:

- security header policy (actual response headers)
- server banner disclosure (actual response headers)
- cookie flag policy (actual `Set-Cookie` attributes)
- exposed file checks (positive content/baseline comparison)
- directory listing vs. soft-404 baseline comparison
- SQL injection boolean differential checks with repeated requests
- login bypass checks against a control login
- login attempt/authentication behavior
- authentication-required checks
- paired-account access-control checks
- XSS reflection context plus optional browser DOM/console/network evidence

Labels and statuses:

| Label | Meaning |
| --- | --- |
| `CONFIRMED` | Oracle verified the vulnerable condition with sufficient captured evidence. |
| `REJECTED` | Oracle verified the condition is absent/not vulnerable with sufficient evidence. |
| `LIKELY` | Partial evidence suggests a condition, but required evidence (for example browser execution) is incomplete. Never used in binary metrics. |
| `INCONCLUSIVE` | Oracle could not decide; includes `ORACLE_ERROR` outcomes. |

`oracle_status` is `VERIFIED` for binary labels, `INCONCLUSIVE` for
`LIKELY`/`INCONCLUSIVE`, and `ORACLE_ERROR` when the oracle request/handler
fails. SQLi is not inferred from a 500/error response alone. XSS without browser
evidence cannot be `CONFIRMED`. See `oracle-validation-protocol.md`.

## 5. Evidence protocol

Raw evidence is stored content-addressed under `evidence/raw/` and hashed with
SHA-256 over actual bytes. Capture statuses are distinct and never conflated:
`CAPTURED`, `NOT_CAPTURED_BY_SOURCE`, `CAPTURE_FAILED`, `NOT_APPLICABLE`.
Non-captured statuses never carry a fabricated hash or file path. Redaction is
applied only to normalized/presentation copies. A manifest records hashes and
provenance and is verified after capture. See `evidence-capture-protocol.md`.

## 6. Experiment arms

- **Baseline**: bounded runs of available external scanners (`nuclei`,
  `dalfox`, `loxs`, `ffuf`, `sqlmap`) against the local lab base URL. Missing
  binaries are recorded as `NOT_AVAILABLE`; a run with some tools is `PARTIAL`.
- **CORVUS**: an isolated subprocess worker runs `Orchestrator.run_scan` against
  the same lab origin with a dedicated SQLite DB, `APP_ENV=test`, experiment-only
  JWT secret, blanked LLM/Cloudflare keys, and exact
  `CORVUS_ALLOWED_LAB_TARGETS`. Worker stdout/stderr and normalized findings are
  captured as run-scoped evidence.

Both arms are matched to scenarios with `finding_matches_scenario` and
`match_findings_to_scenario`. See `baseline-vs-corvus-protocol.md`.

## 7. Evaluation

Binary metrics (`precision`, `recall`, `specificity`, `f1`, `accuracy`,
`balanced_accuracy`, confusion counts) are computed only on scenarios with:

- oracle label `CONFIRMED` or `REJECTED` and `oracle_status == VERIFIED`
- `evidence_sufficient == true`
- at least one referenced evidence item present in the manifest with status
  `CAPTURED`
- `execution_status != UNSUPPORTED`

All zero denominators produce `null` and section status `NOT_AVAILABLE`, never
zero. Duplicate oracle rows are collapsed by scenario; conflicting duplicate
labels are excluded and reported. Duplicate scans/scenario rows are not treated
as independent samples. Random Forest remains advisory only and never appears
as a label source.

Layers reported:

- Section A: dataset coverage, eligibility, exclusions, duplicates
- Section B: oracle label/status distribution, evidence sufficiency, capture
  statuses, review state
- Section C: baseline detection metrics
- Section D: CORVUS detection-layer metrics and CORVUS validation-decision-layer
  metrics, with abstentions (`LIKELY`/`INCONCLUSIVE`/`UNVALIDATED`) reported
  separately and excluded from binary decisions
- Section E: paired comparison on scenarios eligible for both baseline and
  CORVUS, reporting FP reduction and TP retention only when available

No confidence intervals or significance tests are emitted. The harness does not
fabricate statistical claims from small or incomplete data.

## 8. Human review and audit

`experiment_harness/review.py` creates blinded case files that hide oracle
labels, scanner results, CORVUS results, and Random Forest fields. Reviewer IDs
that look automated (`ai`, `bot`, `model`, `automated`, `auto`, `fake`,
`dummy`, `llm`, `chatgpt`, `gpt`, `claude`, `gemini`, `qwen`, `deepseek`, etc.)
are rejected. Decisions are immutable (serial suffixes, never overwritten);
disagreement sets `ADJUDICATION_PENDING` and requires an adjudicator distinct
from both reviewers. A deterministic sampling queue includes non-binary oracle
outcomes, oracle errors, unsupported/missing scenarios, and a deterministic
audit sample of binary scenarios. Queue creation never fabricates decisions.
See `dataset-schema.md` for review file formats.

## 9. Threats to validity

- **Lab fidelity**: Juice Shop and DVWA are reference vulnerable apps; results
  do not automatically generalize to other stacks.
- **Oracle scope**: only catalog-defined checks and parameters are verified;
  some real vulnerabilities may be outside the oracle's defined checks.
- **Missing browser**: XSS confirmation requires browser execution evidence;
  absence of Chromium forces `LIKELY`/`INCONCLUSIVE`.
- **Tool availability**: missing scanner binaries reduce baseline coverage and
  make runs `PARTIAL`/`NOT_AVAILABLE`.
- **Single-run observations**: repeated runs and independent samples are needed
  before statistical claims; duplicate rows are never counted as independence.
- **Environment blockers**: the current environment could not execute the lab,
  so all empirical performance claims remain unproven (`NOT_AVAILABLE`).

## 10. Reproducibility

The one-command CLI (`run_experiment.py`) provides modes `preflight`, `lab`,
`oracle`, `capture`, `baseline`, `corvus`, `evaluate`, `export`, and `full`.
State is checkpointed in `state/experiment_state.json`; attempts are immutable;
an execution lock prevents concurrent mutating runs; `--fresh` archives prior
state and starts a new run ID. See `experiment-reproducibility.md`.
