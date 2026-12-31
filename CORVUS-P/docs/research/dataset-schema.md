# Dataset Schema

- Date: 2026-12-31
- Module: `experiment_harness/dataset_exporter.py`
- Wrapper: `dataset_exporter.py`
- Schema id: `corvus-automated-ground-truth-dataset/1.0` (see module constant)
- Dataset root: `experiments/automated_ground_truth/CORVUS_EXPERIMENT`

## 1. Directory layout

```
CORVUS_EXPERIMENT/
  manifest/
    environment_manifest.json
    evidence_manifest.json
    dataset_manifest.json        # pointer to latest exported version
  scenarios/
  ground_truth/
    attempts/<run_id>/<scenario_id>[.attemptN].json
  evidence/
    raw/<prefix>/<suffix>.bin
    normalized/<scenario_or_scope>/<evidence_id>.json
  scanner_results/
    baseline/<run_id>.json
    corvus/<run_id>.json
  reviews/
    cases/<scenario_id>.json
    decisions/<scenario_id>/<role>__<reviewer>[.serialN].json
    adjudications/<scenario_id>/<adjudicator>[.serialN].json
    sampling_queue.json
  dataset/
    <version>/                   # e.g. 1.0.0, 1.0.0-r2, 1.0.0-r3
    latest_version.txt
  evaluation/
    evaluation.json
    evaluation_report.md
  reports/
    run_summary.json
    final_report.md
  state/
    experiment_state.json
    experiment.lock
    history/
  logs/
```

Datasets are versioned and never silently overwrite an existing version:
without `--overwrite-dataset` a second export of the same base version becomes
`<version>-r2`, `-r3`, etc. Each version directory is immutable after writing;
`manifest/dataset_manifest.json` and `dataset/latest_version.txt` point to the
latest export. `--overwrite-dataset` explicitly permits replacing a derived
version directory (never raw evidence or historical archives).

## 2. Version directory contents

Every export writes these files (with actual SHA-256 and size recorded in the
manifest):

| File | Content |
| --- | --- |
| `scenarios.json` | Versioned catalog snapshot (`scenario_count`, `scenarios`). |
| `scenarios.jsonl` | One catalog scenario per line. |
| `oracle_results.json` | Canonicalized oracle results, `duplicate_rows_collapsed`, `excluded_conflicts`. |
| `ground_truth.jsonl` | One joined dataset row per scenario (same rows as `dataset.jsonl`). |
| `scanner_results_baseline.jsonl` | One line per baseline application run with status and findings. |
| `scanner_results_corvus.jsonl` | One line per CORVUS application run with status and findings. |
| `reviews.jsonl` | One line per scenario review state (or empty if none). |
| `dataset.csv` | Flat CSV of joined rows; missing/null values are empty cells, not zero/false. |
| `dataset.jsonl` | One joined row per line. |
| `dataset.json` | `{schema, dataset_version, generated_at, row_count, rows}`. |

## 3. Joined row fields

Each row links scenario, application, category, oracle, evidence, baseline,
CORVUS, review, run IDs, and dataset version.

Identity/scenario:

- `dataset_version`, `scenario_id`, `scenario_version`, `application`,
  `vulnerability_category`, `target_endpoint`, `http_method`, `parameter`,
  `expected_design` (design hypothesis only), `execution_status`

Oracle/evidence:

- `oracle_status`, `oracle_label`, `oracle_reason`, `evidence_sufficient`
- `required_evidence_missing_json`, `evidence_refs_json`
- `evidence_entry_count`, `evidence_capture_status_counts_json`
- `dataset_record_status`: `AVAILABLE` when an oracle result row exists for the
  scenario, otherwise `NOT_AVAILABLE`

Baseline:

- `baseline_run_id`, `baseline_detected` (bool when baseline run exists for the
  app, else null), `baseline_finding_count`, `baseline_finding_ids_json`

CORVUS:

- `corvus_run_id`, `corvus_detected`, `corvus_finding_count`,
  `corvus_finding_ids_json`, `corvus_validation_statuses_json`
- `corvus_decision`: `POSITIVE`, `NEGATIVE`, `ABSTAIN`, or null
- `corvus_validation_prediction`: bool or null (null for abstentions)
- CORVUS validation semantics: positive only when a matching finding is
  `CONFIRMED`; negative only when `REJECTED`; `LIKELY`/`INCONCLUSIVE`/
  `UNVALIDATED` are abstentions.

Human review:

- `review_status`, `reviewer_a_decision`, `reviewer_b_decision`,
  `adjudicator_decision`, `adjudication_pending`, `final_human_label`

## 4. Dataset manifest

`manifest/dataset_manifest.json` records:

- `schema`, `generated_at`, `harness_version`
- `dataset_version`, `dataset_directory`
- `status`: `EMPTY` (0 oracle-available rows), `PARTIAL` (some), or `AVAILABLE`
  (all selected scenarios have oracle results)
- counts: `row_count`, `scenario_count`, `oracle_result_count`,
  `oracle_available_row_count`, `oracle_not_available_row_count`,
  `baseline_run_count`, `corvus_run_count`, `review_decision_count`,
  `duplicate_rows_collapsed`
- `experiment_run_id`, `catalog_sha256`
- `evidence_manifest` and `environment_manifest` paths/links (and SHA-256 when
  files exist)
- `files`: every exported file with relative `path`, actual `sha256`, and
  `size_bytes`
- `separate_from_historical`:
  - `historical_v7_included: false`
  - `phase10_http_experiment_included: false`
  - explicit note that the historical 44 v7 findings/archives are untouched and
    remain `INCONCLUSIVE`
- `format_notes`

## 5. Missing data semantics

- Scenarios with no oracle result still appear in the dataset with catalog
  fields, `dataset_record_status = "NOT_AVAILABLE"`, `oracle_label = null`, and
  no fabricated values. If a baseline/CORVUS run exists for the application,
  detection/decision is computed from matched findings for that scenario;
  absent runs leave those fields null.
- In JSON, missing values are `null`. In CSV, `null` is written as an empty cell;
  booleans are `true`/`false`.
- The current real export (`1.0.0`) is `EMPTY`: 100 catalog rows, 0
  oracle-available rows, because the lab was unreachable (Docker absent).

## 6. Duplicate and conflict handling

- Oracle rows are canonicalized by `scenario_id`: duplicates are collapsed
  (latest timestamp wins) and counted in `duplicate_rows_collapsed`.
- Conflicting duplicate labels for the same scenario are excluded from canonical
  results and listed in `excluded_conflicts`.
- Scanner findings are matched to scenarios; multiple duplicate findings for the
  same scenario do not create additional scenario rows or independent samples.

## 7. Separation from historical data

- The historical v7 findings archive and manual CSV are not imported, modified,
  or linked as ground truth.
- Required v7 status remains: 24 findings in Manual Review, 20 without usable
  final AI validation (19 unvalidated + 1 validation error `COR-20ECFC`), all 44
  `INCONCLUSIVE`.
- Phase 10 HTTP validation experiment under `experiments/http_validation` is not
  included in this dataset.
- Random Forest remains `ADVISORY_ONLY` and is never exported as a label source.

## 8. Current exported artifact (2026-12-31)

From the actual pipeline run:

- `manifest/dataset_manifest.json`: `dataset_version = 1.0.0`,
  `status = EMPTY`, `row_count = 100`, `oracle_available_row_count = 0`
- 10 files listed with real SHA-256 values in `manifest.files`
- `evaluation/evaluation.json`: `status = NOT_AVAILABLE`
- `reviews/sampling_queue.json`: 100 queued scenarios, reason `ORACLE_NOT_RUN`
- `reviews/cases/`: 100 blinded case files, 0 fabricated decisions
