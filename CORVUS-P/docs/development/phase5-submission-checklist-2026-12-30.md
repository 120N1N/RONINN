# Checklist Submisi ICSINTEXA 2027 - Revisi Phase 5 (30 Desember 2026)

**Status keseluruhan paket:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`
**Q12 (Turnitin/similarity):** `NOT AVAILABLE - INTENTIONALLY DEFERRED`
**Q14 (prior publication TA):** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`
**Edisi dokumen:** menggantikan checklist pra-revisi; versi lama ada di `output/work_files/pre_phase5_docs_backup_2026-12-30/`.

## Venue dan tenggat (terverifikasi dari situs resmi 30 Des 2026)
- ICSINTEXA 2027, Universitas Balikpapan, 14-15 April 2027; IEEE Conference Number `73781X`.
- Full Paper 15 Jan 2027; Acceptance 15 Feb 2027; Registration 1 Mar 2027; Camera-ready 10 Mar 2027.
- PDF eXpress ID `73781X`; EDAS `N35125`; maks. 6 halaman; template IEEE A4; bahasa Inggris; similarity <=30% (final <30%); 1 registrasi = 1 paper.

## Naskah dan dokumen final (revisi terkontrol Phase 5)
- [x] Paper EN `draft_conference_english.docx/.pdf` revisi 30 Des 2026: 6 halaman; 3 tabel; 3 gambar; 30 referensi; klaim izin tertulis dikoreksi ke izin lisan yang diatribusikan penulis (surat tertulis belum diverifikasi); metadata subject tanpa nama venue. SHA-256 baru: DOCX `1C7AA698...6BC86B`, PDF `84C355C6...ED1EC`.
- [x] Paper ID `draft_conference_indo.docx/.pdf` revisi 30 Des 2026: 6 halaman; padanan koreksi yang sama; metadata subject tanpa nama venue. SHA-256 baru: DOCX `D2DBC4E5...A17C3`, PDF `84425ED8...95244`.
- [x] TA `TA DARREL .docx/.pdf` revisi 30 Des 2026: 676 paragraf, 34 tabel, 16 inline shape, 107 halaman PDF, 0 halaman kosong; klaim izin dikoreksi; metadata title/keywords diselaraskan (klaim lama "Random Forest untuk Reduksi False Positive" dihapus). SHA-256 baru: DOCX `821EE259...38F176`, PDF `E9B1D589...CF0BA4B0`.
- [x] Audit Report revisi (6 halaman) dan Validation Report (5 halaman; tidak berubah) sinkron dengan canonical metrics.
- [x] Preflight lokal kelima dokumen `PASS` (A4, font tertanam, 0 blok terpotong, 0 halaman kosong, tanpa komentar/tracked changes; paper tanpa nama target/venue) - lihat `phase5-pdf-express-and-edas-status-2026-12-30.md`.
- [x] Consistency scanner: PASS=67 FAIL=0 WARN=2.
- [ ] IEEE PDF eXpress (`73781X`) - `NOT_EXECUTED`; AUTHOR ACTION REQUIRED.
- [ ] EDAS (`N35125`) - `NOT_EXECUTED`; AUTHOR ACTION REQUIRED.
- [ ] Pemeriksaan akhir format IEEE oleh penulis - AUTHOR ACTION REQUIRED.

## Otorisasi target
- [ ] AUTHOR ACTION REQUIRED: kirim draft permintaan izin tertulis (`phase5-target-authorization-status-2026-12-30.md`) dan simpan bukti; surat tertulis belum tersedia.
- [x] Klaim izin tertulis di paper EN/ID, TA, dan Audit Report sudah dikoreksi terkontrol; backup versi lama tersimpan; hash lama/baru tercatat.
- [ ] Bila surat izin tertulis diperoleh: simpan di `docs/authorizations/` dan buat revisi terkontrol baru; bila tidak: putuskan pemakaian data live v7 di TA/paper.

## Metadata penulis dan deklarasi
- [ ] AUTHOR ACTION REQUIRED: konfirmasi nama, urutan penulis, afiliasi, email korespondensi (lihat `phase5-author-identity-and-approval-2026-12-30.md`).
- [ ] AUTHOR ACTION REQUIRED: ORCID dan verifikasi email belum tersedia/diverifikasi; jangan mencantumkan tanpa data penulis.
- [ ] AUTHOR ACTION REQUIRED: persetujuan tertulis penulis 2/3, pembimbing, dan pernyataan kontribusi (CRediT).
- [ ] AUTHOR ACTION REQUIRED: deklarasi COI, etik, funding, AI-use, data availability, kode/lisensi (`phase5-publication-declarations-2026-12-30.md`); tidak ada klaim yang dibuat sebelum konfirmasi.

## Kepatuhan ilmiah dan bukti
- [x] 44/44 temuan v7 `INCONCLUSIVE`; 0 label manusia; Reviewer A/B/adjudikasi `PENDING`; WSTG/ASVS/CWE `NOT_AVAILABLE`; CVSS hanya metadata scanner (audit 44 temuan: `phase5-human-ground-truth-audit-2026-12-30.md`).
- [x] `COR-C6200D` tetap `INCONCLUSIVE`; 44 temuan bukan 44 kerentanan terkonfirmasi; 24 manual review bukan 24 tervalidasi.
- [x] HTTP dataset Phase 5: schema 17 field + template 0 baris + validator; dataset `NOT_AVAILABLE`; Phase 10 `NOT_AVAILABLE`/`metrics: null`; RF `ADVISORY_ONLY`.
- [x] DS5 source-domain metrics (accuracy 58,66%; precision 7,22%; recall 52,39%; F1 12,69%; FPR 40,96%; baseline 94,27%) tetap; klaim 92,80% tetap ditarik; 13/14 fitur konstan dan perbedaan encoding training/inference dijelaskan.
- [x] Benchmark 100 temuan historis sintetis bukan kinerja lapangan; `caido_*` bukan telemetri aktual.
- [ ] Q12 Turnitin: `NOT AVAILABLE` - sengaja ditunda; jangan klaim lolos <=30%.
- [ ] Q14: draft email 4 pertanyaan BELUM DIKIRIM (`author-action-q14-organizer-email-2026-12-30.md`); tunggu balasan resmi sebelum mengubah status.

## QA, paket, dan manifest
- [x] Backend pytest Phase 5: 120 passed, 1 warning; frontend build: 1507 modules; secret scan: 9 hit non-kredensial (0 kredensial nyata).
- [x] API validation `PASS` (OpenAPI 40 path, `/api/health` 200, `/api/auth/me` 401 tanpa token; health `unhealthy` karena Redis/alat tidak tersedia di lingkungan ini).
- [x] Model artifact verification `PASS` (hash, ukuran, 14 fitur, metrik DS5 tereproduksi).
- [ ] Dependency security: `npm audit` melaporkan 16 kerentanan (1 low, 6 moderate, 8 high, 1 critical; termasuk dev-server Vite dan dependensi langsung axios/postcss/react-router-dom); `pip-audit` tidak terpasang; `pip check` melaporkan konflik numpy 1.26.4 vs requirement contourpy>=2.0. **AUTHOR ACTION REQUIRED** untuk keputusan pemutakhiran dependensi.
- [x] Paket `output/final_submission/` dibangun ulang dengan struktur 8 folder Phase 5 + README status/hash.
- [x] Manifest SHA-256 diperbarui; verifikasi 0 MISSING.

## Status keseluruhan
**NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED.** Jangan submit sampai butir AUTHOR ACTION REQUIRED selesai dan bukti resmi (izin, Q14, identitas/persetujuan, deklarasi, PDF eXpress, EDAS) tersedia.
