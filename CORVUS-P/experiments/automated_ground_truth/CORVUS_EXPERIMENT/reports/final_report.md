# Automated Ground-Truth Experiment Run Report

- Generated: 2026-12-31T02:40:44.640018+00:00
- Experiment run: `RUN-20261231T024024Z-76f36ec6`
- Harness: `automated-ground-truth-harness/1.0.0`
- Apps: both
- Scenario count requested: 100 (selected: 100)
- Environment status: `BLOCKED`
- Environment blockers: DOCKER_COMPOSE_NOT_AVAILABLE, SCANNER_BINARIES_NOT_AVAILABLE

## Phase statuses
- `preflight`: `COMPLETED`
- `lab`: `BLOCKED`
- `oracle`: `BLOCKED`
- `capture`: `NOT_AVAILABLE`
- `baseline`: `BLOCKED`
- `corvus`: `BLOCKED`
- `evaluate`: `NOT_AVAILABLE`
- `export`: `COMPLETED`

## Evaluation and export
- Evaluation: `{"status": "NOT_AVAILABLE", "evaluation_path": "evaluation/evaluation.json", "report_path": "evaluation/evaluation_report.md", "generated_at": "2026-12-31T02:40:44.325314+00:00", "eligible_binary_scenarios": 0}`
- Export: `{"dataset_version": "1.0.0", "dataset_directory": "dataset/1.0.0", "status": "EMPTY", "row_count": 100, "oracle_available_row_count": 0, "generated_at": "2026-12-31T02:40:44.631890+00:00"}`

## Honest limitations
- BLOCKED phases mean the environment lacked the prerequisite (for example Docker or scanner binaries).
- NOT_AVAILABLE metrics mean no eligible data exists; values are null, not zero.
- No ground-truth labels, evidence hashes, or scanner results are fabricated by this report.
