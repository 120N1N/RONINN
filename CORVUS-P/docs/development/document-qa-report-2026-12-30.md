# Laporan QA Dokumen Final CORVUS - 30 Desember 2026

**Skrip:** `output/work_files/_qa_final_docs_2026-12-30.py` (salinan di `output/final_submission/08_Quality_Assurance/`)
**Log:** `output/work_files/_qa_final_docs_2026-12-30.log`
**Sumber acuan:** `docs/development/canonical-metrics-2026-12-30.json`
**Putusan:** `LULUS` - **PASS=153, FAIL=0**

## 1. Cakupan Pemeriksaan

- Hash dan ukuran (bila ada di canonical): TA DOCX/PDF, paper EN/ID DOCX/PDF, Audit DOCX/PDF, Validation Report DOCX/PDF, model DS5, worksheet manual immutable.
- Struktur DOCX: TA 676 paragraf/34 tabel/16 gambar; paper EN/ID 100 paragraf/3 tabel/3 gambar; Audit 57 paragraf/9 tabel; Validation Report 57 paragraf/11 tabel.
- PDF: TA 106 halaman dengan 0 halaman kosong; paper EN/ID 6 halaman; Audit 6 halaman; Validation Report 5 halaman; tidak ada halaman kosong.
- Referensi paper EN/ID: 30 entri, seluruh `[1]`-`[30]` tersitasi, tidak ada sitasi di luar rentang.
- Istilah wajib dan terlarang di TA, paper EN/ID, Audit, Validation Report.
- Worksheet manual immutable 44 baris/15 kolom dengan 0 label; template kerja 44 baris/20 kolom dengan seluruh kolom keputusan kosong.
- Log bukti: pytest final (`120 passed`), build frontend, secret scan, consistency scanner.
- Laporan kesiapan 27 bagian, status Q12/Q14, gate Turnitin `EXCLUDED`.
- Paket `output/final_submission/`: 8 subfolder + README, salinan dokumen utama identik hash, tidak ada `.env`/database/model/berkas 0 byte.

## 2. Hasil Pemeriksaan

```
QA DOKUMEN FINAL CORVUS - 2026-12-30
Sumber: D:\folsrc\RONINN\CORVUS-P\docs\development\canonical-metrics-2026-12-30.json

[PASS] canonical JSON schema :: corvus-canonical-metrics-2026-12-30
[PASS] canonical status overall :: NOT READY FOR SUBMISSION — AUTHOR ACTION REQUIRED
[PASS] hash:TA DOCX :: 769252444F12D73C...
[PASS] size:TA DOCX :: 1181813 vs 1181813
[PASS] hash:TA PDF :: 9EB6958C8611C2A1...
[PASS] size:TA PDF :: 1693842 vs 1693842
[PASS] hash:Paper EN DOCX :: 60ABE9D83C7D2AE7...
[PASS] hash:Paper EN PDF :: 17CC441D3522F177...
[PASS] hash:Paper ID DOCX :: 9A6A308B8F152D8C...
[PASS] hash:Paper ID PDF :: 592B17080EA1C861...
[PASS] hash:Audit DOCX :: 48BD7FF97825E751...
[PASS] hash:Audit PDF :: 5E1B1741269DD950...
[PASS] hash:Validation DOCX :: ABDD1B44B23C271A...
[PASS] hash:Validation PDF :: DD991819D25CD1C5...
[PASS] hash:Model DS5 :: A9C8DC0138E929C8...
[PASS] size:Model DS5 :: 6441161 vs 6441161
[PASS] hash:Worksheet manual :: 590DA86C3B4EEACB...
[PASS] TA DOCX paragraphs=676 :: 676
[PASS] TA DOCX tables=34 :: 34
[PASS] TA DOCX inline_shapes=16 :: 16
[PASS] TA term:120 unit/component/integration test :: 
[PASS] TA term:44/44 :: 
[PASS] TA term:INCONCLUSIVE :: 
[PASS] TA term:ADVISORY_ONLY :: 
[PASS] TA term:NOT_AVAILABLE :: 
[PASS] TA no stale:107 halaman :: 
[PASS] TA no stale:678 paragraf :: 
[PASS] TA no stale:validator hibrida :: 
[PASS] TA no unmarked stale:is_tp = is_valid_LLM OR valid_RF :: 0
[PASS] Paper EN DOCX paragraphs=100 :: 100
[PASS] Paper EN DOCX tables=3 :: 3
[PASS] Paper EN DOCX shapes=3 :: 3
[PASS] Paper EN term:ADVISORY_ONLY :: 
[PASS] Paper EN term:INCONCLUSIVE :: 
[PASS] Paper EN term:120 :: 
[PASS] Paper EN term:validation_error :: 
[PASS] Paper EN term:NOT_AVAILABLE :: 
[PASS] Paper EN term:DiverseVul :: 
[PASS] Paper EN term:58.66% :: 
[PASS] Paper EN term:94.27% :: 
[PASS] Paper EN no forbidden:24 validated :: 
[PASS] Paper EN no forbidden:65 test :: 
[PASS] Paper EN no forbidden:Turnitin :: 
[PASS] Paper EN no forbidden:Q12 :: 
[PASS] Paper EN no forbidden:Q14 :: 
[PASS] Paper EN no forbidden:suarapipa :: 
[PASS] Paper EN no forbidden:icsintexa :: 
[PASS] Paper EN references=30 :: 30
[PASS] Paper EN citations cover 1..30 :: missing=[] extra=[]
[PASS] Paper ID DOCX paragraphs=100 :: 100
[PASS] Paper ID DOCX tables=3 :: 3
[PASS] Paper ID DOCX shapes=3 :: 3
[PASS] Paper ID term:ADVISORY_ONLY :: 
[PASS] Paper ID term:INCONCLUSIVE :: 
[PASS] Paper ID term:120 :: 
[PASS] Paper ID term:validation_error :: 
[PASS] Paper ID term:NOT_AVAILABLE :: 
[PASS] Paper ID term:DiverseVul :: 
[PASS] Paper ID term:58,66% :: 
[PASS] Paper ID term:94,27% :: 
[PASS] Paper ID no forbidden:24 validated :: 
[PASS] Paper ID no forbidden:65 test :: 
[PASS] Paper ID no forbidden:Turnitin :: 
[PASS] Paper ID no forbidden:Q12 :: 
[PASS] Paper ID no forbidden:Q14 :: 
[PASS] Paper ID no forbidden:suarapipa :: 
[PASS] Paper ID no forbidden:icsintexa :: 
[PASS] Paper ID references=30 :: 30
[PASS] Paper ID citations cover 1..30 :: missing=[] extra=[]
[PASS] Audit DOCX paragraphs=57 :: 57
[PASS] Audit DOCX tables=9 :: 9
[PASS] Audit term:11 VERIFIED :: 
[PASS] Audit term:3 PARTIALLY VERIFIED :: 
[PASS] Audit term:106 halaman :: 
[PASS] Audit term:676 paragraf :: 
[PASS] Audit term:120 passed :: 
[PASS] Audit term:NOT READY FOR SUBMISSION :: 
[PASS] Audit no stale:107 halaman :: 
[PASS] Audit no stale:bagian H :: 
[PASS] Audit no stale:13 VERIFIED :: 
[PASS] VR DOCX paragraphs=57 :: 57
[PASS] VR DOCX tables=11 :: 11
[PASS] VR term:ADVISORY_ONLY :: 
[PASS] VR term:NOT_AVAILABLE :: 
[PASS] VR term:INCONCLUSIVE :: 
[PASS] VR term:44/44 :: 
[PASS] VR term:NOT READY FOR SUBMISSION :: 
[PASS] VR term:Q12: NOT AVAILABLE :: 
[PASS] VR term:Q14: PARTIALLY VERIFIED :: 
[PASS] TA PDF pages=106 :: 106
[PASS] TA PDF empty pages=0 :: []
[PASS] Paper EN PDF pages=6 :: 6
[PASS] Paper EN PDF empty pages=0 :: []
[PASS] Paper EN PDF has text :: 
[PASS] Paper ID PDF pages=6 :: 6
[PASS] Paper ID PDF empty pages=0 :: []
[PASS] Paper ID PDF has text :: 
[PASS] Audit PDF pages=6 :: 6
[PASS] Audit PDF empty pages=0 :: []
[PASS] Audit PDF has text :: 
[PASS] Validation PDF pages=5 :: 5
[PASS] Validation PDF empty pages=0 :: []
[PASS] Validation PDF has text :: 
[PASS] worksheet rows=44 :: 44
[PASS] worksheet labels filled=0 :: 0
[PASS] template rows=44 :: 44
[PASS] template cols=20 :: 20
[PASS] template decisions empty :: 0
[PASS] log:pytest final log 120 passed :: ok
[PASS] log:frontend build log :: ok
[PASS] log:secret scan log :: ok
[PASS] log:consistency log :: ok
[PASS] readiness report has 27 sections :: 
[PASS] readiness term:120 passed :: 
[PASS] readiness term:44/44 :: 
[PASS] readiness term:INCONCLUSIVE :: 
[PASS] readiness term:ADVISORY_ONLY :: 
[PASS] readiness term:NOT_AVAILABLE :: 
[PASS] readiness term:PARTIALLY VERIFIED :: 
[PASS] readiness term:NOT READY FOR SUBMISSION :: 
[PASS] readiness term:INTENTIONALLY DEFERRED :: 
[PASS] readiness term:ORGANIZER CONFIRMATION PENDING :: 
[PASS] readiness gate table excludes Turnitin as passed :: 
[PASS] readiness includes QA script name :: 
[PASS] readiness includes manifest path :: 
[PASS] final_submission exists :: 
[PASS] package dir:01_Thesis :: 
[PASS] package dir:02_Conference_English :: 
[PASS] package dir:03_Conference_Indonesian :: 
[PASS] package dir:04_Audit_Report :: 
[PASS] package dir:05_Validation_Report :: 
[PASS] package dir:06_Administrative :: 
[PASS] package dir:07_Research_Evidence :: 
[PASS] package dir:08_Quality_Assurance :: 
[PASS] package README exists :: 
[PASS] package README term:NOT READY FOR SUBMISSION :: 
[PASS] package README term:NOT AVAILABLE - INTENTIONALLY DEFERRED :: 
[PASS] package README term:PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING :: 
[PASS] package README term:AUTHOR ACTION REQUIRED :: 
[PASS] package copy hash:01_Thesis/TA DARREL .docx :: 
[PASS] package copy hash:01_Thesis/TA DARREL .pdf :: 
[PASS] package copy hash:02_Conference_English/draft_conference_english.docx :: 
[PASS] package copy hash:02_Conference_English/draft_conference_english.pdf :: 
[PASS] package copy hash:03_Conference_Indonesian/draft_conference_indo.docx :: 
[PASS] package copy hash:03_Conference_Indonesian/draft_conference_indo.pdf :: 
[PASS] package copy hash:04_Audit_Report/Audit_Klarifikasi_15_Pertanyaan.docx :: 
[PASS] package copy hash:04_Audit_Report/Audit_Klarifikasi_15_Pertanyaan.pdf :: 
[PASS] package copy hash:05_Validation_Report/Validation_Report.docx :: 
[PASS] package copy hash:05_Validation_Report/Validation_Report.pdf :: 
[PASS] package no forbidden files (.env/.db/.pkl/etc) :: []
[PASS] package no zero-byte files :: []
[PASS] package has files in 01-08 :: files=63
[PASS] package README has hash table rows :: rows=65

TOTAL PASS=153 FAIL=0
```

## 3. Catatan Batas

- QA ini memeriksa konsistensi internal dan keutuhan berkas; bukan verifikasi independen atas kebenaran ilmiah, bukan persetujuan pembimbing, dan bukan jaminan penerimaan venue.
- Status keseluruhan tetap `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`; Q12 `NOT AVAILABLE - INTENTIONALLY DEFERRED`; Q14 `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`.
- QA lama `_qa_v7_docs_2026-12-26.py` (188 PASS pra-final) tidak dipakai lagi sebagai bukti final dan tidak diubah.
