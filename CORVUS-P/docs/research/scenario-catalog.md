# Scenario Catalog

- Date: 2026-12-31
- File: `experiments/automated_ground_truth/scenario_catalog.json`
- Generator: `scripts/generate_scenario_catalog.py`
- Schema: `corvus-automated-ground-truth-scenario-catalog/1.0`
- Catalog version: `1.0.0`

## 1. Summary counts

| Dimension | Juice Shop | DVWA | Total |
| --- | ---: | ---: | ---: |
| Scenarios | 50 | 50 | 100 |
| `expected_design = POSITIVE` | 25 | 25 | 50 |
| `expected_design = NEGATIVE` | 25 | 25 | 50 |
| `execution_status = DEFINED` | 47 | 37 | 84 |
| `execution_status = UNSUPPORTED` | 3 | 13 | 16 |

`expected_design` is a design hypothesis only and is never used as ground truth.
Actual labels come from oracle verification.

## 2. Category distribution (all 100 scenarios)

| Vulnerability category | Count |
| --- | ---: |
| Access Control | 20 |
| Security Misconfiguration | 20 |
| Security Headers | 16 |
| Authentication | 12 |
| Exposed Files | 10 |
| SQL Injection | 8 |
| Cross-Site Scripting | 8 |
| Directory Listing | 6 |

HTTP methods: 92 `GET`, 8 `POST`.

## 3. Oracle type distribution

| Oracle type | Count |
| --- | ---: |
| `header_policy` | 27 |
| `access_control_pair` | 20 |
| `exposed_file` | 14 |
| `auth_required` | 9 |
| `xss_reflection` | 8 |
| `sqli_boolean_differential` | 7 |
| `directory_listing` | 6 |
| `server_banner_disclosure` | 4 |
| `login_attempt` | 3 |
| `sqli_login_bypass` | 1 |
| `cookie_flag_policy` | 1 |

## 4. Scenario fields

Each scenario includes:

- `scenario_id` (e.g. `SCN-JS-001`, `SCN-DVWA-001`), `title`, `application`,
  `vulnerability_category`, `target_endpoint`, `http_method`, `parameter`
- `initial_application_state`, `expected_state`, `expected_design`
  (`POSITIVE`/`NEGATIVE`), `oracle_type`, `oracle_params`
- `verification_method` (`independent_oracle`), `required_evidence`
- `scenario_version`, `setup_script`, `teardown_script`, `timeout`
- `execution_status` (`DEFINED`/`UNSUPPORTED`), `supported`,
  `unsupported_reason`
- `match_key` for matching scanner/CORVUS findings to scenarios

## 5. Unsupported scenarios (16)

- `SCN-JS-017`, `SCN-JS-018`, `SCN-JS-019` — Juice Shop Directory Listing
  scenarios not applicable to the standard Juice Shop container.
- `SCN-DVWA-017`, `SCN-DVWA-018`, `SCN-DVWA-019` — DVWA Directory Listing
  scenarios not reliable/defined in the pinned DVWA image configuration.
- `SCN-DVWA-031` through `SCN-DVWA-040` — 10 DVWA Access Control scenarios that
  require additional accounts/state not provisioned by the local lab setup.

Unsupported scenarios remain in the catalog for coverage accounting, are marked
`UNSUPPORTED`, carry an `unsupported_reason`, and are excluded from binary
metric eligibility. They are included in the human review sampling queue so the
exclusion is visible rather than silent.

## 6. Selection semantics

`filter_scenarios(catalog, apps, scenario_count)`:

- `--apps both` interleaves Juice Shop and DVWA selections so small counts stay
  balanced (for example, 10 scenarios = 5 + 5).
- `--apps juice-shop|dvwa` restricts to that application.
- `--scenarios N` selects N catalog rows (1–100), validating bounds.

## 7. Scenario controls

`setup_script` / `teardown_script` reference
`experiments/automated_ground_truth/lab/scripts/scenario_control.py` where a
scenario needs lab lifecycle support. The script only controls the isolated
compose lab; `reset` requires `--confirm-local-reset`. The oracle and pipeline do
not perform destructive actions against targets.

## 8. Catalog validation in tests

`tests/test_automated_ground_truth_harness.py::test_catalog_has_100_balanced_scenarios_and_supported_counts`
asserts:

- exactly 100 scenarios
- 50 per application, 25 POSITIVE / 25 NEGATIVE each
- 84 `DEFINED`, 16 `UNSUPPORTED` with non-empty reasons
- balanced `apps=both` filtering (10 → 5 + 5)
