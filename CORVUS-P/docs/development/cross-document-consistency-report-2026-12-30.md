# Laporan Konsistensi Lintas Dokumen (Automated Scanner) — 30 Desember 2026

**Skrip:** `scripts/check_document_consistency_2026-12-30.py`  
**Sumber angka:** `docs/development/canonical-metrics-2026-12-30.json`  
**Log:** `output/work_files/_consistency_check_2026-12-30.log`  
**Putusan:** `LULUS` — **PASS=67, FAIL=0, WARN=2**

## 1. Tabel Canonical Metrics

| Metrik | Nilai Kanonik |
|---|---|
| Backend tests | 120 passed, 0 failed, 1 warning (`StarletteDeprecationWarning`) |
| Frontend build | Sukses (1507 modules) |
| Live v7 | scan `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`; 704,957 dtk; 44 temuan; 135 log; 11 tool_outputs |
| Validasi temuan v7 | 44/44 `INCONCLUSIVE`; 0 `CONFIRMED`; 0 `LIKELY`; 0 `REJECTED` |
| Status operasional | 0 validated; 0 TP; 0 FP; 24 `manual_review_required`; 19 `unvalidated`; 1 `validation_error` (`COR-20ECFC`) |
| RF | `ADVISORY_ONLY`; `used_for_validation=false`; `ground_truth_for_http=false` |
| Metrik DS5 (source-domain, N=66.099) | Acc 58,66%; Prec 7,22%; Recall 52,39%; F1 12,69%; FPR 40,96%; TN 36.788; FP 25.522; FN 1.804; TP 1.985; baseline 94,27% |
| Telemetri v7 | 0 `ACTUAL_TELEMETRY`; 14 `HEURISTIC_PROFILE`; 30 `PLACEHOLDER_DEFAULT` |
| Deduplikasi | 43/44 `is_duplicate=true` (cross-scan history); 44 hash unik |
| HTTP metrics | `NOT_AVAILABLE` / `null` |
| Human ground truth | `NOT_AVAILABLE` (worksheet 0 label) |
| Q12 Turnitin | `NOT AVAILABLE` (INTENTIONALLY DEFERRED) |
| Q14 prior publication | `PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING` |

## 2. Hasil Pemeriksaan

```
[PASS] Canonical JSON dimuat :: D:\folsrc\RONINN\CORVUS-P\docs\development\canonical-metrics-2026-12-30.json
[PASS] canonical:backend_tests.passed :: actual=120 expected=120
[PASS] canonical:backend_tests.warnings :: actual=1 expected=1
[PASS] canonical:e2e_v7.final_findings :: actual=44 expected=44
[PASS] canonical:e2e_v7.duration_seconds :: actual=704.957 expected=704.957
[PASS] canonical:e2e_v7.logs :: actual=135 expected=135
[PASS] canonical:e2e_v7.tool_outputs_keys :: actual=11 expected=11
[PASS] canonical:e2e_v7.validation.INCONCLUSIVE :: actual=44 expected=44
[PASS] canonical:e2e_v7.validation.CONFIRMED :: actual=0 expected=0
[PASS] canonical:e2e_v7.validation.LIKELY :: actual=0 expected=0
[PASS] canonical:e2e_v7.validation.REJECTED :: actual=0 expected=0
[PASS] canonical:operational.validated :: actual=0 expected=0
[PASS] canonical:operational.tp :: actual=0 expected=0
[PASS] canonical:operational.fp :: actual=0 expected=0
[PASS] canonical:operational.manual_review_required :: actual=24 expected=24
[PASS] canonical:operational.unvalidated :: actual=19 expected=19
[PASS] canonical:operational.validation_error :: actual=1 expected=1
[PASS] canonical:rf.role :: actual='ADVISORY_ONLY' expected='ADVISORY_ONLY'
[PASS] canonical:rf.used_for_validation :: actual=False expected=False
[PASS] canonical:rf.ground_truth_for_http :: actual=False expected=False
[PASS] canonical:rf.accuracy :: actual=0.58658981225132 expected=0.58658981225132
[PASS] canonical:rf.precision :: actual=0.07216344930381358 expected=0.07216344930381358
[PASS] canonical:rf.recall :: actual=0.523884930060702 expected=0.523884930060702
[PASS] canonical:rf.f1 :: actual=0.12685327198364008 expected=0.12685327198364008
[PASS] canonical:rf.fpr :: actual=0.4095971754132563 expected=0.4095971754132563
[PASS] canonical:rf.confusion.TN :: actual=36788 expected=36788
[PASS] canonical:rf.confusion.FP :: actual=25522 expected=25522
[PASS] canonical:rf.confusion.FN :: actual=1804 expected=1804
[PASS] canonical:rf.confusion.TP :: actual=1985 expected=1985
[PASS] canonical:http_validation.status :: actual='NOT_AVAILABLE' expected='NOT_AVAILABLE'
[PASS] canonical:http_validation.metrics :: actual=None expected=None
[PASS] canonical:human_ground_truth.status :: actual='NOT_AVAILABLE' expected='NOT_AVAILABLE'
[PASS] canonical:q12.status :: actual='NOT AVAILABLE' expected='NOT AVAILABLE'
[PASS] canonical:q14.status :: actual='PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING' expected='PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING'
[PASS] operational sum == total (0+24+19+1=44) :: 44
[PASS] validation sum == final_findings (44) :: 44
[PASS] HTTP metrics NOT_AVAILABLE/null
[PASS] RF advisory flags false
[PASS] hash:model :: match=True
[WARN] hash:findings.json :: path tidak dicek di skrip ini (diverifikasi manifest)
[WARN] hash:scan.json :: path tidak dicek di skrip ini (diverifikasi manifest)
[PASS] hash:worksheet :: match=True
[PASS] hash:paper EN DOCX :: match=True
[PASS] hash:paper EN PDF :: match=True
[PASS] hash:paper ID DOCX :: match=True
[PASS] hash:paper ID PDF :: match=True
[PASS] hash:TA DOCX :: match=True
[PASS] hash:TA PDF :: match=True
[PASS] hash:Audit DOCX :: match=True
[PASS] hash:Audit PDF :: match=True
[PASS] hash:Validation DOCX :: match=True
[PASS] hash:Validation PDF :: match=True
[PASS] required:TA DOCX :: missing=[]
[PASS] required:Paper EN DOCX :: missing=[]
[PASS] required:Paper ID DOCX :: missing=[]
[PASS] required:Audit Report DOCX :: missing=[]
[PASS] required:Validation Report DOCX :: missing=[]
[PASS] required:final-project-readiness-report.md :: missing=[]
[PASS] required:submission-checklist-2026-12-30.md :: missing=[]
[PASS] no-sensitive:Paper EN DOCX:suarapipa.com
[PASS] no-sensitive:Paper EN DOCX:icsintexa.uniba-bpn.ac.id
[PASS] no-sensitive:Paper EN DOCX:icsintexa
[PASS] no-sensitive:Paper ID DOCX:suarapipa.com
[PASS] no-sensitive:Paper ID DOCX:icsintexa.uniba-bpn.ac.id
[PASS] no-sensitive:Paper ID DOCX:icsintexa
[PASS] context-aware scan selesai :: semua kemunculan istilah terlarang berada dalam blok (paragraf/sel) dengan konteks penarikan/legacy/ilustratif
[PASS] status_overall :: NOT READY FOR SUBMISSION — AUTHOR ACTION REQUIRED
[PASS] Q12 status NOT AVAILABLE
[PASS] Q14 status :: PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING
TOTAL PASS=67 FAIL=0 WARN=2
```

## 3. Catatan Scanner

- Pemeriksaan konteks bersifat block-aware: setiap paragraf atau sel tabel adalah satu blok; istilah lama hanya lulus bila blok yang sama memuat konteks penarikan/legacy/riwayat/ilustratif.
- Paper EN/ID dan Tugas Akhir diperiksa dari DOCX aktual; Audit/VR dari DOCX yang dibangun ulang dari canonical metrics.
- Hash diverifikasi terhadap canonical JSON: 4 berkas paper, model, worksheet, TA DOCX/PDF, Audit DOCX/PDF, serta Validation Report DOCX/PDF.
- Temuan `WARN` (bila ada) adalah pemeriksaan yang sengaja didelegasikan ke manifest dan bukan kegagalan.
