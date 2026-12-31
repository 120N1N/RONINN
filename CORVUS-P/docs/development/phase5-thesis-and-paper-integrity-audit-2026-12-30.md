# Phase 5 - Audit Integritas Tesis dan Paper (30 Desember 2026)

**Status:** `PASS - LOCAL INTEGRITY AUDIT` (bukan pengganti review manusia, PDF eXpress resmi, atau Turnitin)
**Dokumen diperiksa (revisi terkontrol):** Paper EN/ID DOCX+PDF, TA DOCX+PDF, Audit Report DOCX+PDF, Validation Report DOCX+PDF, `canonical-metrics-2026-12-30.json`.

## 1. Ringkasan Pemeriksaan

| Area | Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|---|
| Format paper | Jumlah halaman | <= 6 | 6 (EN dan ID) | `_phase5_pdf_preflight_2026-12-30.json` | `VERIFIED` |
| Format paper | Ukuran halaman | A4 | A4 semua halaman | Preflight | `VERIFIED` |
| Format paper | Font tertanam | Semua | Semua tertanam | Preflight | `VERIFIED` |
| Format paper | Terpotong/overflow | 0 blok di luar halaman | 0 | Preflight | `VERIFIED` |
| Format paper | Tabel/gambar | 3 tabel, 3 gambar | 3 tabel, 3 gambar | Preflight/DOCX | `VERIFIED` |
| Format paper | Referensi | 30 referensi bernomor | [1]-[30] hadir; 30 tersitasi | Preflight; `build_papers.py` output `cited 30 uncited []` | `VERIFIED` |
| Format paper | Komentar/tracked changes | Tidak ada | Tidak ada `comments.xml`, tidak ada `w:ins`/`w:del` | Preflight | `VERIFIED` |
| Format paper | Nama target/venue | Tidak ada di paper | 0 hit `suarapipa`, `icsintexa`, `uniba-bpn` di teks & metadata | Preflight | `VERIFIED` |
| Format TA | Halaman/struktur | 676 paragraf, 34 tabel, 16 inline shape | 676/34/16; 107 halaman PDF; 0 halaman kosong | Preflight | `VERIFIED` |
| Format TA | A4/landscape | A4 portrait + landscape untuk tabel | Sesuai | Preflight | `VERIFIED` |
| Klaim izin | Tidak mengklaim izin tertulis tanpa bukti | Izin lisan yang diatribusikan penulis; surat tertulis belum diverifikasi | Sesuai di paper EN/ID, TA, Audit Q9 | Register revisi; consistency scanner | `VERIFIED` |
| Metadata | Tanpa nama venue di paper | Subject EN `Conference manuscript (camera-ready candidate)`; ID `Terjemahan referensi paper konferensi (versi Indonesia)` | Sesuai | Preflight | `VERIFIED` |
| Metadata TA | Judul tidak memuat klaim "Reduksi False Positive" yang ditarik | Judul: "Orkestrasi Multi-Tool dengan Validasi Berbasis Bukti dan Random Forest Advisori untuk Pengujian Keamanan Website" | Sesuai di DOCX/PDF title & keywords | Preflight | `VERIFIED` |

## 2. Konsistensi Klaim Ilmiah

| Klaim / Angka | Status | Bukti aktual |
|---|---|---|
| RF `ADVISORY_ONLY`, bukan validator HTTP, bukan ground truth | `VERIFIED` | Canonical `rf.role=ADVISORY_ONLY`, `used_for_validation=false`, `ground_truth_for_http=false`; consistency scanner PASS; dokumen memuat istilah wajib |
| Metrik DS5 source-domain: accuracy 58,66%; precision 7,22%; recall 52,39%; F1 12,69%; FPR 40,96%; baseline 94,27% | `VERIFIED` | Model verification mereproduksi metrik & confusion matrix (TN 36.788, FP 25.522, FN 1.804, TP 1.985) |
| 13/14 fitur konstan; `owasp_category` dominan; encoding training CWE 1-626 vs inference MD5 hash bucket | `VERIFIED` | Canonical `rf.constant_features=13`, `dominant_feature=owasp_category`, `train_encoding`, `inference_encoding`; dijelaskan di paper/TA/dokumen keterbatasan |
| Klaim 92,80% DS-05 ditarik | `VERIFIED` | Canonical `withdrawn_claims`; consistency scanner memastikan kemunculan hanya dalam konteks penarikan |
| Benchmark 100 temuan historis sintetis bukan kinerja lapangan/RF validation | `VERIFIED` | Canonical `benchmark_100.status=HISTORICAL_ILLUSTRATIVE`; consistency scanner PASS |
| 44 temuan v7 bukan 44 confirmed vulnerabilities; 44/44 `INCONCLUSIVE`; 0 validated/24 manual review/19 unvalidated/1 validation_error | `VERIFIED` | Canonical `e2e_v7`; audit 44 temuan; consistency scanner (required terms) |
| 24 manual review bukan 24 validated | `VERIFIED` | Consistency scanner context-aware PASS (`24 validated` hanya dalam konteks legacy/dikoreksi) |
| `caido_*` bukan telemetri aktual | `VERIFIED` | Canonical telemetry 0 ACTUAL/14 HEURISTIC/30 PLACEHOLDER; audit 44 temuan; dokumen keterbatasan |
| `COR-C6200D` tetap `INCONCLUSIVE` | `VERIFIED` | Audit 44 temuan; canonical/paper/TA memuat; tidak ada bukti eksploitasi sah |
| HTTP Phase 10 hanya hasil independen nyata; saat ini `NOT_AVAILABLE`/`null` | `VERIFIED` | Evaluator exit 2 `NOT_AVAILABLE`, `metrics: null`; canonical |
| Angka abstrak/hasil/tabel/kesimpulan konsisten lintas dokumen | `VERIFIED` | Consistency scanner: `TOTAL PASS=67 FAIL=0 WARN=2` (2 WARN = hash findings/scan didelegasikan ke manifest) |
| Tidak ada DOI/referensi palsu | `VERIFIED` (terbatas pada pemeriksaan otomatis) | 30 referensi dari `content_en.py`/`content_id.py`; build melaporkan 30 cited, 0 uncited; tidak ada perubahan referensi pada revisi Phase 5 |

## 3. Perubahan Ilmiah pada Revisi Terkontrol Phase 5

- Tidak ada perubahan data, model, hasil eksperimen, atau angka ilmiah.
- Perubahan hanya pada wording izin (paper EN/ID, TA, baris bukti Q9 Audit Report), metadata paper (hapus nama venue dari subject), dan metadata TA (title/keywords diselaraskan dengan judul terkoreksi).
- Daftar isi TA di-refresh oleh Word COM; halaman TA berubah 106 -> 107 karena pembaruan TOC.
- Hash baru dan backup tercatat di `output/work_files/_phase5_controlled_revision_register_2026-12-30.json`.

## 4. Catatan Non-Klaim

- Audit ini adalah pemeriksaan lokal otomatis dan dokumenter; bukan review manusia independen, bukan penilaian similarity, dan bukan laporan resmi IEEE PDF eXpress.
- Status keseluruhan tetap `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`.
