# Ground Truth Labeling Protocol

**Modul:** `backend/core/evidence_review.py`  
**API:** `backend/api/evidence.py`  
**Prinsip:** ground truth hanya lahir dari reviewer manusia independen yang melihat evidence; validator deterministik dan Random Forest bukan ground truth.

## 1. Label yang diizinkan

Hanya empat label:

| Label | Arti operasional |
|---|---|
`CONFIRMED` | Bukti raw yang tersedia dan dapat diverifikasi menunjukkan klaim kerentanan benar |
`REJECTED` | Bukti raw menunjukkan klaim kerentanan salah / tidak terjadi (termasuk false positive) |
`LIKELY` | Bukti mengarah kuat tetapi belum sepenuhnya konklusif |
`INCONCLUSIVE` | Bukti tidak cukup untuk memutuskan |

Label seperti `TRUE_POSITIVE`, `FALSE_POSITIVE`, `TP`, `FP` ditolak oleh API (`400`) dan tidak boleh dipakai sebagai ground truth label. (Label Phase 5 `TRUE_POSITIVE`/`FALSE_POSITIVE` adalah konteks historis single-reviewer, bukan ground truth final.)

## 2. Syarat bukti sebelum review

Reviewer harus merujuk evidence record yang ada (`evidence_refs` berisi id record) dan menuliskan `rationale`. Bukti yang dipakai harus memenuhi requirement kategori (lihat `evidence-completeness-protocol.md`). Yang **tidak cukup**:

- payload saja, HTTP 200, severity, confidence scanner, nama vulnerability, OWASP mapping, atau prediksi RF;
- ringkasan scanner (mis. baris Loxs) tanpa raw request/response/diferensial;
- `COMPLETE` completeness tanpa penilaian validitas.

## 3. Alur reviewer

1. **Assign** (opsional): owner/admin `POST /api/scans/{scan_id}/findings/{finding_id}/review/assign` dengan `reviewer_username`, role opsional.
2. **Reviewer A** submit via `POST /api/findings/{finding_id}/review` (`decision`, `rationale`, `confidence` opsional 0..1, `evidence_refs`, `assignment_id` opsional).
3. Status menjadi `SINGLE_REVIEW_PENDING_SECOND_REVIEW`. **Satu reviewer tidak menghasilkan ground truth** (`ground_truth_label = null`, `ground_truth_ready = false`).
4. **Reviewer B** (user berbeda, independen) submit. Sistem otomatis menugaskan role `REVIEWER_B`; user yang sama tidak bisa mengisi slot B; reviewer ketiga ditolak (`409`).
5. Hasil:
   - label sama → `TWO_REVIEWERS_AGREEMENT`, `ground_truth_label` = label tersebut.
   - label beda → `TWO_REVIEWERS_DISAGREEMENT_PENDING_ADJUDICATION`, belum ada ground truth.
6. **Adjudikasi**: `POST /api/findings/{finding_id}/adjudication` oleh user yang **bukan** Reviewer A/B; `final_label` salah satu dari empat label; `rationale` wajib. Status menjadi `ADJUDICATED`, `ground_truth_label = final_label`.

## 4. Independensi

- Reviewer A dan Reviewer B harus user berbeda.
- Adjudicator tidak boleh salah satu reviewer.
- Satu akun tidak dapat mengubah vote reviewer lain; submit ulang hanya membuat versi baru untuk keputusan milik sendiri.
- Keputusan lama tidak dihapus: `superseded_by` menunjuk versi baru, `version` naik. Audit log mencatat `REVIEW_SUBMITTED` dengan `supersedes`.
- Menugaskan Reviewer B ke slot yang sudah diisi user lain ditolak (`IndependenceError` → 409).

## 5. Versi dan audit

- Setiap submit menulis `ReviewerDecision` baru dengan `version`; keputusan aktif = yang `superseded_by is null`.
- `ReviewerAssignment` diperbarui status `COMPLETED` + `completed_at`.
- Audit log: `REVIEWER_ASSIGNED`, `REVIEW_SUBMITTED`, `ADJUDICATION_RECORDED`.
- Adjudikasi memiliki `version` bertambah bila diulang.

## 6. Status review state

| Status | Syarat | Ground truth? |
|---|---|---|
`NO_REVIEW` | 0 keputusan | Tidak |
`SINGLE_REVIEW_PENDING_SECOND_REVIEW` | 1 reviewer | Tidak |
`TWO_REVIEWERS_AGREEMENT` | 2 reviewer, label sama | Ya (label sama) |
`TWO_REVIEWERS_DISAGREEMENT_PENDING_ADJUDICATION` | 2 reviewer, label beda | Tidak |
`ADJUDICATED` | adjudikasi oleh pihak ketiga | Ya (`final_label`) |

## 7. Larangan

- Jangan membuat reviewer/adjudikasi fiktif.
- Jangan memakai RF (`ADVISORY_ONLY`, dilatih pada DiverseVul C/C++ source code) atau validator (`finding_validation.py`) sebagai reviewer.
- Jangan mengubah label Phase 5 17 findings menjadi ground truth tanpa Reviewer B + adjudikasi.
- Jangan mengubah verdict resmi 44 findings (TP 6, FP 0, IC 8, OOS 2, BLOCKED 1) dari protokol ini.

## 8. Implementasi API

| Endpoint | Peran | Catatan |
|---|---|---|
`POST /api/scans/{scan_id}/findings/{finding_id}/review/assign` | owner/admin | 404 user tidak ada; 409 konflik independensi |
`POST /api/findings/{finding_id}/review` | user terautentikasi | 400 label/rationale invalid; 409 independensi |
`POST /api/findings/{finding_id}/adjudication` | pihak ketiga | 400 butuh 2 reviewer; 409 adjudicator = reviewer |
`GET /api/findings/{finding_id}/review` | owner/admin/reviewer | state lengkap |

## 9. Kesiapan saat ini

`HUMAN_GROUND_TRUTH_COMPLETE = NO`. Hanya ada 17 label `AUTHOR-PROVIDED` single-reviewer (10 TP / 7 FP) untuk 17 dari 44 findings; 27 findings unlabeled; Reviewer B `PENDING_NOT_ASSIGNED`; adjudikasi `PENDING`.
