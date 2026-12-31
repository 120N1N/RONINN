# Phase 3 - Written Authorization Evidence Audit (Phase 7)

**Date:** 30 December 2026  
**Status:** `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`  
**Scope:** Re-search of accessible repository and package files for a written target-authorization letter, reconciliation with the oral attestation, and required author action.

## 1. Re-Search Result

The accessible authorization area contains only:

- `docs/authorizations/USER_ATTESTATION_2026-12-26.md` (1,243 bytes).

No signed letter, letterhead PDF, scanned permission, permission email, or approval message from the target organization was found in `docs/authorizations/` or elsewhere in the accessible working files. The paper package includes the attestation only as an attestation, not as a written authorization letter.

The attestation itself states:

- Permission was given **orally** by staff and a manager of PT Bakrie Pipe Industries during the author's internship.
- A written letter was "still in process" as of 26 December 2026.
- The attestation is **not** an official permission letter and does not replace a written letter.

Therefore, the evidence status is:

`AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`

## 2. Scope Contradiction Requiring Author Clarification

The attestation's "Ruang lingkup yang dijalankan sejauh ini" states that only non-intrusive baseline work was performed on 26 December 2026 (DNS, HTTP HEAD/GET homepage, headers, TLS certificate, `robots.txt`) and explicitly says "Tidak ada SQLMap, Dalfox, FFuf, Nuclei, fuzzing parameter, atau eksploitasi yang dijalankan terhadap situs produksi."

However, `docs/TARGET_AUTHORIZATION.md` records that an active non-destructive scan **was** run in normal mode on 26 December 2026 at 09:41 UTC, scan ID `57a83320-32a6-4375-9338-8aad5a2a303c`, duration 494.833 seconds, with 44 scanner-level findings (Nuclei 0 matches, SQLMap 0 confirmed on three GET endpoints, Dalfox timeouts on two endpoints, FFuf 31 matches, Loxs-compatible adapter 2 SQLi indications). The archived live v7 run also used the five-scanner pipeline (scan ID `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`).

This is a material inconsistency in the authorization record. The assistant cannot resolve it or certify which scope was actually authorized. The author must clarify:

1. Who authorized the active scans (name, role, organization)?
2. What exact scope, tools, endpoints, and time window were approved?
3. Was the hard-copy/electronic written letter issued after 26 December 2026?
4. Does the attestation wording need correction so it does not imply baseline-only activity?

## 3. Manuscript Claim Risk

Both conference papers state that the target organization granted **written authorization**, that the letter is held by the author, and that it will be attached to the thesis appendix. The accessible evidence does not support that statement as an independently verifiable fact at this time.

Required action (choose one, truthfully):

- **If a written letter exists:** provide a redacted copy in `docs/authorizations/` with issuer name/title, scope, window, and contact details; update `TARGET_AUTHORIZATION.md` to reference it; verify that the thesis appendix actually contains it; record the new evidence hash. Do not publish personal data or target-sensitive details in the conference package.
- **If no written letter exists:** do not claim written authorization in the paper/thesis; correct the wording through a new controlled document version (preserving the historical hash), disclose the actual authorization basis, and reassess whether the reported live scan may be retained under the applicable ethics/authorization standard.

The assistant will not fabricate a letter, signature, issuer identity, or authorization statement.

## 4. Written Authorization Checklist / Template

The author may complete this template in a separate file only with real issuer information; blank brackets below are not evidence.

| Field | Required value |
|---|---|
| Target/organization | `[TARGET ORGANIZATION]` |
| Authorized by (name, title) | `[ISSUER NAME AND TITLE]` |
| Author's relationship | `[INTERNSHIP / OTHER]` |
| Authorization date / validity window | `[DATE AND WINDOW]` |
| Scope (tools, endpoints, limits) | `[EXPLICIT SCOPE]` |
| Non-destructive constraints | `[CONSTRAINTS]` |
| Contact/verification channel | `[CONTACT]` |
| Signature/letterhead/date | `[PRESENT ON ORIGINAL LETTER]` |
| Redacted repository filename | `docs/authorizations/[FILE]` |
| SHA-256 | `[COMPUTED FROM ACTUAL FILE]` |

## 5. Status

| Item | Status |
|---|---|
| Written authorization evidence | `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND` |
| Attestation exists | `YES` - oral permission, explicitly not a letter |
| Scope contradiction | `OPEN` - requires author clarification |
| Manuscript statement about written authorization | `NOT_VERIFIED` - must be supported or corrected |

**Phase 7 written-authorization conclusion:** the evidence remains open and is a submission blocker.
