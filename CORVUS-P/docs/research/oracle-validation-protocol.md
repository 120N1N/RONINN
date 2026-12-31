# Oracle Validation Protocol

- Date: 2026-12-31
- Module: `experiment_harness/oracle.py`
- Wrapper: `ground_truth_oracle.py`
- Catalog: `experiments/automated_ground_truth/scenario_catalog.json`

## 1. Independence requirements

The independent oracle:

- issues its own HTTP requests via `requests.Session` against the allowlisted
  lab origin,
- never reads scanner output, baseline findings, CORVUS findings/statuses,
  Random Forest scores, or scanner severity,
- treats `expected_design` (`POSITIVE`/`NEGATIVE`) and `expected_state` in the
  catalog as design hypotheses only,
- records `evidence_independence.uses_scanner_output = false` in results,
- captures its own evidence via `EvidenceCapture`.

Every request and redirect passes `LabAllowlist`. Redirect `Location` headers
are resolved and re-checked; external redirects are rejected.

## 2. Labels and status mapping

| Condition | `ground_truth_label` | `oracle_status` | Binary-eligible |
| --- | --- | --- | --- |
| Verified vulnerable | `CONFIRMED` | `VERIFIED` | Yes, if evidence sufficient and captured refs exist |
| Verified not vulnerable | `REJECTED` | `VERIFIED` | Yes, with the same evidence conditions |
| Partial/non-conclusive support | `LIKELY` | `INCONCLUSIVE` | No |
| Oracle cannot decide | `INCONCLUSIVE` | `INCONCLUSIVE` | No |
| Request/handler failure | `INCONCLUSIVE` | `ORACLE_ERROR` | No |

If required evidence is incomplete, a would-be binary label is downgraded to
`LIKELY` or `INCONCLUSIVE` with `evidence_sufficient = false`. Exceptions in a
verification handler are caught and reported as `ORACLE_ERROR` /
`INCONCLUSIVE`.

## 3. Handlers and decision rules

### 3.1 Header policy (`header_policy`)

- Requests the target endpoint and inspects actual response headers
  (case-insensitive).
- Confirms when required security headers are missing/empty; rejects when all
  required headers are present per scenario parameters.
- Evidence: HTTP request, response headers, response body.

### 3.2 Server banner disclosure (`server_banner_disclosure`)

- Checks actual response headers for named disclosure headers with non-empty
  values (for example `Server`, `X-Powered-By`).
- Confirms when a disclosure header with a value is present; rejects when none
  are present.
- Never infers banner disclosure from page body text alone.

### 3.3 Cookie flag policy (`cookie_flag_policy`)

- Parses actual `Set-Cookie` headers from the response.
- Checks required flags (`HttpOnly`, `Secure`, etc.) for the target cookie.
- Distinguishes cookie absent vs. cookie present with missing flags; captures
  the raw exchange.

### 3.4 Exposed file (`exposed_file`)

- Requests the target path and a baseline/identical missing path (`baseline_path`)
  to distinguish real exposure from soft-404/generic pages.
- Confirms when expected content markers are present (and response is not
  equivalent to the baseline); rejects when markers absent or only baseline
  behavior is observed.
- Evidence: HTTP exchange plus baseline request.

### 3.5 Directory listing (`directory_listing`)

- Requests target directory and baseline path.
- Confirms only when listing signatures are present and response differs from
  the baseline (not soft-404). Rejects when content matches baseline/generic
  not-found or no listing signature appears.
- Six directory-listing catalog scenarios are `UNSUPPORTED` and are not run.

### 3.6 SQL injection boolean differential (`sqli_boolean_differential`)

- Sends a control input, a true-condition payload, and a false-condition payload,
  repeating true/false requests (default repeats = 2) to check stability.
- Confirms only when the true responses are stable, the false responses are
  stable, and true/false fingerprints show a reproducible differential.
- SQL syntax error pages/500 responses alone are never treated as confirmation.
- Evidence includes all request/response exchanges.

### 3.7 SQL injection login bypass (`sqli_login_bypass`)

- Sends a control login with invalid credentials and a test login with the
  injection payload in the identity field.
- Confirms only when the control fails and the payload yields a usable
  authenticated response (for example a Juice Shop authentication token or
  equivalent success indicator per scenario parameters).
- Captures both exchanges.

### 3.8 Login attempt (`login_attempt`)

- Compares control and candidate credential behavior according to scenario
  parameters; does not perform credential stuffing or external attacks.

### 3.9 Authentication required (`auth_required`)

- Requests a protected endpoint without credentials and checks whether
  protected content markers (for example `email`, `password`) are exposed in the
  response.
- Confirms when protected content is served to an unauthenticated client;
  rejects when access is denied/redirected to login without those markers.

### 3.10 Access control paired accounts (`access_control_pair`)

- Uses paired lab accounts from environment credential profiles (for example
  `CORVUS_LAB_JUICE_ADMIN_*` / `CORVUS_LAB_JUICE_CUSTOMER_*`,
  `CORVUS_LAB_DVWA_ADMIN_*` / `CORVUS_LAB_DVWA_LOW_*`).
- Logs in as each role and compares access to the target resource. A control
  (low-privilege) response showing protected content that should be restricted
  confirms broken access control; denial rejects.
- Missing credentials produce `INCONCLUSIVE`/`LIKELY` rather than fabricated
  confirmation. Ten DVWA access-control scenarios requiring extra accounts/state
  are `UNSUPPORTED`.

### 3.11 XSS reflection (`xss_reflection`)

1. Sends a control input and the XSS payload; inspects the response body.
2. If the payload is not reflected, rejects (when evidence is sufficient and
   browser is not required to confirm absence).
3. If reflected, checks reflection context. Reflection inside non-executable
   context (for example escaped/HTML-encoded or inside a non-executable region)
   is not confirmed as XSS.
4. If reflection is in an executable context, runs a browser probe when
   available (`use_browser`).
5. `CONFIRMED` requires browser execution evidence: `browser_dom_snapshot` and
   `browser_console_log` (for example dialog/alert evidence), with optional
   network log and screenshot.
6. If the browser probe is unavailable or artifacts are missing, the label is
   downgraded to `LIKELY` with `oracle_status = INCONCLUSIVE` and
   `evidence_sufficient = false`. It is never `CONFIRMED` from reflection alone.

## 4. Evidence sufficiency

`verify_scenario` computes required evidence for the scenario from
`required_evidence` and the evidence the handler captured. It then:

- checks each required type has `CAPTURED` status,
- lists missing/unavailable evidence in `required_evidence.missing`,
- sets `evidence_sufficient` accordingly,
- records `evidence_refs` (only actually captured IDs associated with the
  scenario) and links them via `capture.link_oracle_result(...)`.

The evaluation engine additionally requires at least one referenced evidence ID
to exist in the manifest with `capture_status == "CAPTURED"`.

## 5. Error handling

- Network errors, timeouts, redirect rejections, or handler exceptions produce
  `oracle_status = ORACLE_ERROR`, `ground_truth_label = INCONCLUSIVE`, and a
  recorded `CAPTURE_FAILED`/unavailable evidence entry where appropriate.
- Failed oracle results are never converted into `CONFIRMED` or `REJECTED`.
- Attempt files are immutable; a rerun creates a new `.attemptN.json` file.

## 6. Test coverage

`tests/test_automated_ground_truth_harness.py` exercises every major handler
against a local threaded HTTP fixture on `127.0.0.1`:

- header policy confirms missing CSP and rejects present CSP;
- exposed file, directory listing vs. soft-404, banner, cookie flags;
- SQLi boolean differential and login bypass;
- XSS without browser → `LIKELY`/`INCONCLUSIVE`; with browser probe →
  `CONFIRMED` plus DOM/console/screenshot evidence;
- auth-required and negative exposed-file cases;
- unreachable target → `ORACLE_ERROR` and `CAPTURE_FAILED` evidence, never
  confirmed.
