# Laporan Audit Master Random Forest CORVUS (A-G)

Tanggal: 30 Desember 2026 (WIB). Dokumen ini merangkum audit forensik model, penilaian validitas ilmiah, metodologi yang direkomendasikan, rencana revisi naskah, risiko, sisa pekerjaan, dan verdict akhir. Laporan pendukung: `v7-forensic-anomaly-audit.md`, `v7-rf-inference-audit.md`, `v7-evidence-provenance-audit.md`, `v7-deduplication-audit.md`, `v7-finding-reconciliation.csv` (44 baris, 75 kolom, 193.229 B, SHA-256 `EAE8E7A30344FFE2BF6BACD60C8D2C71A82C3BA6A15B7F28B134A5C0BBCADA20`), dan `v7-ffuf-path-reconciliation.csv` (33 path, 7.054 B, SHA-256 `63DEFC69F32240B11D020197E583D9B88266358317C0F83B0E9B65737AAB7F6F`), seluruhnya di `D:\jurnal\conference\output\work_files\`. Keempat dokumen audit (forensik, RF inference, provenance, deduplikasi) diperluas oleh generator `scripts/audit_v7_forensics.py` (read-only) pukul 02:37-02:38 WIB; versi itu yang menjadi rujukan dalam laporan ini, dan rekonsiliasi 47->44 kini lengkap (termasuk penggabungan VulnCore A05 ke `COR-B6B5FE`).

Basis bukti: artefak live v7 (`scan f4c63427-0bd9-492e-a0d2-102a1aab4d5b`, 26 Desember 2026, 44 temuan), model `models/rf_ds5_est100.pkl`, dataset DiverseVul dan split preprocessed, kode sumber CORVUS-P (snapshot 30 Desember 2026; penulis masih menyunting beberapa berkas saat audit), arsip reproduksi `docs/evidence_v7_2026-12-26/`, lembar kerja manual 44 baris (kosong), triage evidence engine 30 Desember 2026, serta dokumen/artefak pendukung. Tidak ada dataset yang diganti, tidak ada data historis yang diubah, tidak ada scan jaringan baru, tidak ada klaim HTTP baru.

## A. Model Forensic Audit

### A.1 Identitas artefak

- `models/rf_ds5_est100.pkl`: 6.441.161 B; SHA-256 `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1`; `RandomForestClassifier` dengan `n_estimators=100`, `max_depth=15`, `criterion=gini`, `max_features=sqrt`, `class_weight=balanced`, `random_state=42`, `classes_=[0 1]`, `n_features_in_=14`, 100 estimator.
- Feature importance: `owasp_category = 1.0`; 13 fitur lain `0.0`.
- Venue bukti model: `docs/evidence_v7_2026-12-26/_repro_ds5_result.json`; hash dan ukuran cocok dengan yang tercatat di arsip README.

### A.2 Dataset, split, dan label

- Sumber: DiverseVul `datasets/diversevul_20230702.json` (736.915.162 B; SHA-256 `7937C26003C4C24A396747432487E8ABDD1C4622B5547AE93855BEE15266BD57`), 330.492 baris, 18.945 positif, 626 kategori CWE (623 di train).
- Split berstrata 80:20 `random_state=42`: train 264.393 (0=249.237; 1=15.156), test 66.099 (0=62.310; 1=3.789). Direproduksi identik oleh `_repro_split.py`.
- Fitur training: `owasp_category` = `pd.Categorical(cwe_str).codes + 1` (kode kategori CWE 1..626). 13 fitur lain konstan di train dan test: `severity_score=1.0`, `tool_source=1`, `endpoint_depth=0`, `has_payload=0`, `response_length=0`, `caido_request_verb=1`, `caido_param_count=0`, `caido_auth_headers_present=0`, `caido_content_type=1`, `caido_response_size_mean=1000.0`, `caido_response_size_std=100.0`, `caido_status_codes_seen=1`, `caido_endpoint_depth=1`.
- Label: 1 = fungsi kode sumber C/C++ vulnerable (DiverseVul), 0 = non-vulnerable. Bukan label validitas temuan scanner/HTTP.

### A.3 Metrik test internal (diverifikasi ulang)

Accuracy `0.58658981225132` (58,66%); precision `0.07216344930381358` (7,22%); recall `0.523884930060702` (52,39%); F1 `0.12685327198364008` (12,69%); FPR `0.4095971754132563` (40,96%); TN 36.788, FP 25.522, FN 1.804, TP 1.985. Proporsi prediksi positif 27.507/66.099 (41,61%) vs prevalensi test 5,73%; baseline mayoritas selalu-0 = 94,27%. Refit memberi 0/66.099 prediksi berbeda dan importance identik; perbedaan byte `.pkl` refit dijelaskan oleh versi library.

### A.4 Training vs inference

- `confidence.py:extract_finding_features`: `owasp_category` inference = `_stable_hash_bucket(owasp_code/category)` = MD5 mod 100 dari string OWASP (A05:2021 -> 79, A08:2021 -> 72, A03:2021 -> 96, A04:2021 -> 1, A02:2021 -> 46, A06:2021 -> 20, A07:2021 -> 58, A01:2021 -> 87, A09:2021 -> 33, A10:2021 -> 38). Tidak ada pemetaan CWE <-> OWASP. Kebetulan A04 -> 1 sama dengan kategori CWE pertama tanpa makna.
- 13 fitur lain bervariasi saat inference (severity score, hash source, path depth, caido fields) tetapi importance 0,0 sehingga tidak memengaruhi prediksi.
- Kesimpulan: satu-satunya fitur aktif mengalami **feature-space mismatch** dan **semantic mismatch**.

### A.5 Perilaku pada 44 temuan live v7

- Log live: "Random Forest Model active: Random Forest (rf_ds5_est100.pkl)"; "Random Forest evaluated 47 findings successfully" (pra-dedup; final 44). Rekonsiliasi 47 -> 44 lengkap: FFuf 33 -> 31 (2 tabrakan hash legacy), heuristic-core 5 -> 5, VulnCore Modular 8 -> 7 (1 temuan A05 `missing_security_headers` melebur ke kanonik heuristic-core `COR-B6B5FE`, `tools_detected=['vulncore-module-a05:2021']`), Loxs 1 -> 1. Rincian per path ada di `v7-ffuf-path-reconciliation.csv`; rincian per temuan ada di kolom `analysis_raw_dedup_absorbed` pada `v7-finding-reconciliation.csv`.
- Recompute 44/44 `p_rf` cocok dengan artefak (toleransi pembulatan 0,05 poin persen). `p_rf` hanya fungsi bucket OWASP: 7 nilai untuk 7 kategori (A05 64,1% n=34; A08 78,5% n=1; A04 43,7% n=2; A02 11,5% n=2; A06 31,2% n=1; A07 0,0% n=1; A03 1,0% n=3).
- Raw RF argmax = 1 untuk 35/44; 0 untuk 9/44. Namun `predicted_class` sistem = "False Positive" untuk 44/44 karena `CS >= 0.70`; `S_tool` 0,2 (40) / 0,0 (4); `S_DOM` 0,5 (43) / 0,0 (1). Untuk 44 temuan ini CS maksimum teoretis 0,66 < 0,70 -> "Valid Finding" mustahil.
- Contoh: `COR-E3FF05` p_rf 78,5% (raw class 1) tetapi CS 55,2 -> False Positive; `COR-C6200D` High SQLi p_rf 1,0% CS 16,5 -> False Positive; 34 FFuf A05 p_rf 64,1% CS 48,0 -> False Positive.
- Provenance `caido_*`: 0 temuan `ACTUAL_TELEMETRY`; 14 temuan `HEURISTIC_PROFILE` (13 non-FFuf + 1 FFuf `COR-4B8E4D` `/index.php` yang cocok via base path ke `index.php?fuseaction=tri`); 30 temuan FFuf `PLACEHOLDER_DEFAULT` (`GET/0/0/other/1000.0/100.0/[200]`). `caido_profile.json` berisi 523 entri, semuanya `source="heuristic"` dengan `response_size_mean=0.0`, `std=0.0`, `status_codes_seen=[]`; 0/31 endpoint FFuf cocok persis; status HTTP asli FFuf (301/403/401/302/200) diabaikan. Placeholder/heuristic tidak lagi dikirim ke LLM sebagai Traffic Profile setelah koreksi kode.
- `is_duplicate=True` 43/44 adalah cross-scan seen-before (hash cocok dengan scan `57a83320-...`); `COR-84FC60` (`fonts.googleapis.com`) satu-satunya hash baru. Di dalam 44 temuan final tidak ada hash ganda. Dedup intra-scan 47 -> 44 menyerap 3 temuan: 2 varian path FFuf (`/cgi-bin` -> `/cgi-bin/`, `/phpmyadmin` -> `/phpMyAdmin`) karena `rstrip("/").lower()`, dan 1 temuan VulnCore A05 ke `COR-B6B5FE`. Kode normalizer kini memisahkan `is_duplicate`, `duplicate_candidate`, `duplicate_group_id`, `canonical_finding_id`, `deduplication_status`.
- `ai_summary.validated_count=24` berarti 24 temuan diproses LLM dan semuanya berverdict `Manual Review` (`is_valid=False`); 20 lainnya = 19 `unvalidated` + 1 `validation_error` (`COR-20ECFC`, kegagalan parsing JSON, bukan validasi heuristik). Kode kini membedakan lima state validasi (`validated_confirmed` 0, `validated_rejected` 0, `manual_review_required` 24, `validation_error` 1, `unvalidated` 19).

### A.6 Provenance yang belum tertutup

- Skrip batch asli DS5 tidak ditemukan; `scripts/preprocess_and_train_all.py` hanya DS1-DS4 (7 fitur heuristik, max_samples 80k). Reproduksi DS5 hanya via arsip `_repro_split.py`/`_repro_ds5.py`.
- DB live PostgreSQL tidak tersedia lokal; DB snapshot `CORVUSTEST/corvus_red.db` (188.416 B) punya DS4 `is_active=1`, DS5 `is_active=0`; DB `CORVUS-P/corvus_red.db` kosong untuk scan/fingerprint. Perilaku live = DS5; jalur pemilihan model DB tidak terbukti penuh.
- Benchmark legacy 100 baris (`docs/100_sampel_verifikasi_manual_bab4.csv`, SHA `871EC9CE...`) provenance tidak diketahui; `scripts/generate_bab4_dataset.py` (SHA `9DAFCC16...`) tidak mereproduksinya. Benchmark v2 seed 42 (SHA `B3241DA1...`) adalah simulasi sintetis.
- Ground truth manual 44 temuan: worksheet `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` (SHA `590DA86C...`, 44 baris) masih kosong. Triage evidence engine 30 Desember 2026: 44/44 `INCONCLUSIVE` (CSV triage SHA `1F987C63...`).
- Klaim 92,80% DS-05 (30.000 rekaman / split 24.000-6.000) tetap ditarik: tidak ada skrip/artefak.

### A.7 Ringkasan temuan forensik yang terkonfirmasi

1. Model hanya memakai kode CWE (importance 1.0) dan dilatih pada kode sumber, bukan HTTP.
2. Inference memakai hash bucket OWASP, bukan kode CWE; 13 fitur lain konstan saat training (importance 0) dan bervariasi saat inference.
3. Metrik internal 58,66% accuracy / 12,69% F1 berada di bawah baseline mayoritas 94,27%; bukan bukti performa baik.
4. Label 44/44 "False Positive" adalah artefak formula CS yang tidak dapat mencapai 0,70; 35/44 memiliki argmax RF 1.
5. Fitur `caido_*` adalah placeholder (30) atau profil heuristic (14), bukan telemetri aktual; `is_duplicate` adalah cross-scan seen-before (43/44); dedup 47 -> 44 menyerap 2 varian path FFuf dan 1 temuan VulnCore A05; "24 validated" adalah antrean Manual Review (19 unvalidated + 1 validation_error).
6. Tidak ada ground truth manual; semua 44 temuan `INCONCLUSIVE`; `COR-C6200D` `INCONCLUSIVE`.

## B. Scientific Validity Assessment

Definisi status yang dipakai di sini (untuk klaim ilmiah):
- **VERIFIED**: klaim terbukti dari artefak/kode/data yang dapat diperiksa ulang.
- **PARTIALLY VERIFIED**: sebagian terbukti, sebagian bergantung asumsi atau bukti tidak lengkap.
- **NOT VERIFIED**: bukti yang ada tidak mendukung, atau justru bertentangan dengan klaim.
- **NOT APPLICABLE**: tidak relevan untuk dinilai (mis. klaim yang tidak dibuat).
- **NOT AVAILABLE**: bukti belum ada/tidak dapat diakses.

| Klaim / pernyataan | Status ilmiah | Dasar ringkas |
|---|---|---|
| Dataset DiverseVul 330.492 baris, 14 fitur, split 80:20 berstrata, dapat direproduksi | VERIFIED | `_repro_split.py`, CSV hash, 6 equality flags |
| Model DS5 hash/konfigurasi sesuai artefak dan refit identik prediksinya | VERIFIED | inspeksi model + `_repro_ds5.py` (0 disagreements) |
| Metrik internal DS5 (accuracy 58,66%; precision 7,22%; recall 52,39%; F1 12,69%; FPR 40,96%) | VERIFIED sebagai metrik test DiverseVul | `_repro_ds5_result.json`; bukan metrik HTTP |
| Metrik DS5 menunjukkan performa baik / layak untuk deteksi kerentanan | NOT VERIFIED | accuracy 58,66% < baseline mayoritas 94,27%; precision 7,22%; F1 12,69% |
| Model DS5 mempelajari fitur HTTP/DAST (tool consensus, response, Caido, DOM) | NOT VERIFIED | 13 fitur konstan, importance 0,0; hanya kode CWE |
| Skema fitur training dan inference kompatibel | NOT VERIFIED | `owasp_category` CWE code vs MD5 OWASP bucket; 13 fitur lain konstan vs bervariasi |
| RF memvalidasi temuan HTTP atau menurunkan false positive HTTP | NOT VERIFIED | tidak ada evaluasi berlabel HTTP; domain/label/feature mismatch; label live 44/44 FP artefak CS |
| Raw RF argmax pada 44 temuan live = 1 untuk 35/44 (dapat direproduksi) | VERIFIED | recompute 44/44 p_rf cocok; predict 35 positif |
| Label `predicted_class="False Positive"` 44/44 sebagai status validitas | NOT VERIFIED | formula CS maksimum 0,66 < 0,70; kontradiksi dengan severity/argmax |
| Klaim penurunan FP benchmark 100 temuan (62% -> 10,26%, precision 89,74%, F1 90,91%) sebagai hasil lapangan | NOT VERIFIED | provenance CSV tidak diketahui; skrip ada tidak mereproduksi; alternatifnya sintetis |
| Benchmark v2 seed 42 sebagai simulasi sintetis reproducible | VERIFIED (sebagai simulasi, bukan data lapangan) | manifest + CSV benchmark_v2 |
| Klaim DS-05 92,80% | NOT AVAILABLE (ditarik) | skrip/artefak batch asli tidak ditemukan |
| Integrasi teknis E2E live v7 (5 scanner, 44 temuan, 135 log, 704,957 dtk) | VERIFIED (dengan izin tertulis tidak diverifikasi asisten) | artefak live v7 + hash |
| 44 temuan live v7 sebagai ground truth / data lapangan tervalidasi | NOT VERIFIED | worksheet manual kosong; 44/44 INCONCLUSIVE; tidak ada label manusia |
| `COR-C6200D` adalah SQLi High terkonfirmasi | NOT VERIFIED | satu baris adapter; tanpa request/response; SQLMap tidak menguji parameter `email` |
| "24 validated" berarti 24 temuan tervalidasi TP/FP | NOT VERIFIED | 24 diproses LLM; semua Manual Review; 0 TP/0 FP |
| 43/44 `is_duplicate=True` adalah duplikat intra-scan | NOT VERIFIED | mekanisme cross-scan seen-before; 44 temuan unik secara hash |
| `caido_*` FFuf adalah traffic Caido nyata | NOT VERIFIED | 30/31 placeholder fallback 1000/100/[200]; 523 entri heuristic |
| Dua temuan out-of-scope dan pemetaan OWASP AI-assisted | VERIFIED | endpoint + mapping CSV |
| Q12 Turnitin/similarity | NOT AVAILABLE | belum ada laporan |
| Q14 (TA belum dipublikasikan; tidak ada kebijakan yang melarang TA belum selesai dijadikan paper) | VERIFIED (keputusan penulis) | **belum diterapkan** di dokumen; akan diterapkan pada pembaruan akhir |

Kesimpulan bagian B: satu-satunya klaim RF yang kokoh adalah bahwa **sebuah artefak Random Forest berhasil dilatih dan dievaluasi secara internal pada DiverseVul dengan metrik yang dapat direproduksi** - dan metrik itu sendiri lemah. Klaim bahwa RF berfungsi sebagai validator temuan HTTP atau pengurang false positive HTTP **tidak didukung bukti**. Klaim benchmark 92,80% tetap ditarik.

## C. Recommended Methodology (paling defensible)

Menggabungkan opsi A, B, C, dan D tanpa mengubah dataset, model, atau artefak historis:

1. **A - Pertahankan DiverseVul sebagai sumber data apa adanya.** DiverseVul tetap dipakai untuk melatih dan mengevaluasi pengklasifikasi source-domain (kode C/C++ / CWE), dengan pelaporan jujur: 14 fitur, 13 konstan, importance `owasp_category=1.0`, metrik test 58,66%/7,22%/52,39%/12,69%/40,96%, baseline mayoritas 94,27%. Tidak mengganti dataset, tidak membuat data sintetis sebagai pengganti data lapangan, tidak menghidupkan klaim 92,80%.
2. **B - Pisahkan tiga lapisan evaluasi secara eksplisit.**
   - **Lapisan 1 - Evaluasi internal source-domain DiverseVul:** klasifikasi kode C/C++ -> vulnerable/non-vulnerable. Metrik sah hanya untuk lapisan ini. Tidak ada klaim HTTP.
   - **Lapisan 2 - Bukti integrasi teknis CORVUS:** E2E live v7 pada target berizin (44 temuan, 5 scanner, Celery/Redis, DOM Playwright, 135 log, durasi 704,957 dtk), arsip hash, 44 temuan; ini membuktikan orkestrasi, normalisasi, dedup, dan pelaporan berjalan. Ini **bukan** ground truth dan tidak mengukur akurasi validitas.
   - **Lapisan 3 - Validasi temuan HTTP:** evidence-based validation engine 4 status (`CONFIRMED`/`LIKELY`/`INCONCLUSIVE`/`REJECTED`), bukti mentah, baseline soft-404, scope check, korelasi temuan. Pada 44 temuan live v7: 44/44 `INCONCLUSIVE` karena bukti mentah tidak tersimpan. Ground truth manual belum ada (worksheet kosong); AI-assisted OWASP mapping dan LLM triage dilabeli sebagai AI-assisted/antrean Manual Review, bukan ground truth.
3. **C - Posisikan RF sebagai komponen eksperimental/advisory source-code, bukan validator HTTP.** Dalam arsitektur CORVUS, RF dapat dilaporkan sebagai `rf_advisory` (`p_rf`, raw argmax, `advisory_only=true`, `ground_truth_for_http=false`) yang terpisah dari `validation_status` dan severity. Jangan memakai `CS >= 0.70` untuk memberi label "Valid Finding"/"False Positive". Jangan mengklaim RF mengurangi false positive HTTP. Jelaskan domain shift, label mismatch, dan feature mismatch (CWE codes vs MD5 OWASP bucket; 13 fitur konstan/importance 0).
4. **D - Pisahkan kontribusi nyata dari klaim berlebihan.** Kontribusi yang dapat dipertahankan: orkestrasi multi-tool terkontainerisasi (Katana, Nuclei, Dalfox, FFuf, Loxs-compatible adapter; plus SQLMap/kustom), normalisasi/dedup yang kini terdokumentasi beserta keterbatasannya, serta engine validasi temuan berbasis bukti 4 status dan alur triage read-only. RF tetap disebut sebagai implementasi/eksperimen pada DiverseVul dengan keterbatasan eksplisit; "Loxs-compatible adapter" disebut sesuai namanya (bukan binary upstream `coffinxp/loxs`).

Batas etis: jangan mengisi `manual_label` dengan AI; jangan mengubah `findings.json`/`scan.json`/model/dataset untuk membuat hasil tampak benar; rekomendasi perbaikan kode/future work dipisahkan dari artefak yang sudah ada; semua status tetap **NOT READY FOR SUBMISSION** sampai bukti yang hilang tersedia.

## D. Paper Revision Plan (belum diterapkan; menunggu proyek dibekukan)

Status: **BELUM DITERAPKAN**. Penulis masih menyunting kode proyek pada 30 Desember 2026 (orchestrator, ai_verdict, ai_brain, parser, normalizer, finding_validation, frontend). Revisi naskah dilakukan setelah snapshot kode stabil dikonfirmasi, kecuali bila penulis meminta lain. Kebutuhan format: EN dan ID identik substansinya; maksimal 6 halaman; template IEEE A4 tidak diubah; tanpa nama/domain target; `[...]` literal; "Loxs-compatible adapter"; tidak ada klaim 92,80%; tidak ada nama venue di paper.

| Bagian | Rencana revisi (EN & ID) |
|---|---|
| Title | Pertahankan fokus orkestrasi multi-tool; bila perlu subjudul/klaim RF dihapus atau dinetralkan (mis. "Multi-Tool Orchestration with an Evidence-Based Validation Engine and an Experimental Random Forest Component"). Jangan menjanjikan "False Positive Reduction" dari RF. |
| Abstract | Tulis ulang: tujuan orkestrasi + validasi berbasis bukti; sebut 5 scanner, normalisasi/dedup, engine 4 status, RF source-domain DiverseVul dengan metrik internal jujur (58,66% acc, 7,22% prec, 52,39% rec, 12,69% F1, 40,96% FPR; 14 fitur, 13 konstan, importance owasp 1.0) dan batas domain; 44 temuan live v7 `INCONCLUSIVE`; benchmark 100 sintetis/provenance tidak diketahui; 92,80% ditarik. |
| Introduction | Kontribusi: (1) platform orkestrasi multi-tool; (2) normalisasi/dedup dan dokumentasi keterbatasannya; (3) engine validasi temuan berbasis bukti 4 status; (4) pelajaran dari audit RF source-domain (domain/label/feature mismatch) sebagai pelajaran metodologis; hilangkan klaim RF menurunkan FP HTTP. |
| Related Work | Tambahkan pembahasan singkat source-domain vs target-domain ML untuk keamanan, perlunya ground truth manusia, bahaya label proxy/leakage, dan perbedaan DAST finding validation; tetap hemat ruang. |
| Methodology | Pisahkan arsitektur orkestrasi, normalisasi/dedup, engine validasi 4 status, dan jalur RF (CS, advisory). Jelaskan threshold 0,70 secara netral (atau hilangkan label Valid/FP dari CS); sebut keterbatasan bukti mentah yang tersedia. |
| Dataset & Preprocessing | DiverseVul: 330.492 baris, 18.945 positif, 626 CWE, split 264.393/66.099, 14 fitur; 13 fitur konstan; `owasp_category` = kode CWE di training vs hash OWASP di inference; sebut evidence engine/triage read-only untuk 44 temuan. |
| RF Development | Tabel konfigurasi model; metrik test + baseline mayoritas 94,27%; feature importance; batas: bukan HTTP labels; tidak ada kalibrasi; skrip batch asli DS5 tidak ditemukan; 92,80% ditarik; benchmark 100 provenance tidak diketahui; v2 sintetis. |
| Results | Tabel 3 lapisan: (1) internal DiverseVul; (2) E2E live v7 (44 temuan, 135 log, 704,957 dtk; 31 FFuf, 7 VulnCore, 5 heuristic-core, 1 Loxs; 24 manual review LLM, 19 unvalidated + 1 validation_error `COR-20ECFC`; 2 out-of-scope; 44/44 INCONCLUSIVE); (3) validasi manual belum ada. Laporkan 44/44 predicted_class FP sebagai artefak CS (35/44 raw argmax 1) atau hilangkan; jangan sajikan sebagai hasil validitas. |
| Discussion | Jelaskan mengapa RF source-domain tidak dapat memvalidasi temuan HTTP; koreksi interpretasi "24 validated"; cross-scan vs intra-scan dedup; placeholder Caido; implikasi untuk tool orchestration; posisi RF sebagai pelajaran/advisory. |
| Limitations | Domain shift, feature/label mismatch, tidak ada ground truth manual, bukti mentah tidak tersimpan, provenance benchmark/DB live, Q12 belum ada, izin tertulis dipegang penulis. |
| Conclusion | Simpulkan kontribusi orkestrasi + engine validasi + pelajaran metodologis; RF belum terbukti mengurangi FP HTTP; 44 temuan belum tervalidasi; arah kerja: pelabelan manual, koleksi bukti mentah, dan bila ingin ML HTTP: dataset berlabel manusia + fitur bukti nyata + kalibrasi. |

Klaim yang harus dihapus/dikoreksi di naskah (selain yang sudah ditarik):

| Klaim lama | Pengganti | Catatan |
|---|---|---|
| "RF mengurangi false positive" / "RF memvalidasi temuan" | "RF adalah komponen eksperimental source-domain; status validitas ditentukan evidence engine" | Semua bagian |
| "predicted_class False Positive 44/44" sebagai hasil | "Label tersebut adalah artefak ambang CS; 35/44 raw argmax RF = 1; status validasi INCONCLUSIVE" | Results/Discussion |
| "24 validated" | "24 temuan diproses LLM dan semuanya berstatus Manual Review; 20 unvalidated" | Abstract/Results |
| "43/44 duplikat" (bila ada) | "43/44 sudah pernah terlihat pada scan sebelumnya (cross-scan); 44 temuan unik" | Methodology/Results |
| "FFuf 33 temuan" tanpa penjelasan | "33 jalur mentah -> 31 temuan unik setelah dedup" | Results |
| "benchmark 100: 62% -> 10,26% FP" sebagai data lapangan | "hasil pada CSV simulasi/sintetis dengan provenance tidak diketahui; bukan data lapangan" | Abstract/Results |
| "92,80%" | Ditarik; tidak disebut kecuali sebagai klaim yang dicabut | Semua bagian |

## E. Risk Assessment

| Risiko | Tingkat | Mengapa | Mitigasi | Sisa risiko |
|---|---|---|---|---|
| Klaim RF menyesatkan (validitas HTTP / pengurangan FP) | Tinggi | Domain, label, fitur tidak cocok; 44/44 label FP artefak | Posisikan sebagai source-domain/advisory; tulis batas eksplisit di Abstract/Results/Limitations | Tinggi bila naskah tidak direvisi |
| Reviewer menemukan kontradiksi metrik (58,66% < baseline 94,27%) | Tinggi | Metrik lemah mudah dibantah | Laporkan apa adanya + baseline + interpretasi; jangan jadikan bukti keunggulan | Sedang |
| Tidak ada ground truth manual / bukti mentah | Tinggi | 44/44 INCONCLUSIVE; worksheet kosong | Nyatakan belum ada; jangan mengisi label dengan AI; business/author melakukan pelabelan manusia | Tinggi sampai label ada |
| Provenance benchmark legacy tidak diketahui | Tinggi | Angka 62% -> 10,26% tidak reproducible | Batasi sebagai simulasi/provenance tidak diketahui; jangan klaim lapangan | Sedang |
| Provenance DB live/pemilihan model | Sedang | DB snapshot DS4 aktif; DB live tidak ada | Catat bahwa perilaku = DS5, jalur DB tidak terbukti; arsipkan DB bila bisa | Rendah-sedang |
| Skrip batch DS5 hilang | Sedang | Reproduksi bergantung arsip `_repro_*` | Sebut keterbatasan; cari/arsipkan bila ada | Sedang |
| Kesalahan interpretasi dedup/placeholder/Caido | Sedang | Istilah ambigu | Ganti istilah, laporkan `seen-before` dan placeholder eksplisit | Rendah setelah revisi |
| Naskah 6 halaman tidak cukup | Sedang | Banyak koreksi baru | Prioritaskan tabel 3 lapisan, ringkas; EN/ID identik | Sedang |
| Kode berubah saat naskah ditulis | Sedang | Penulis masih menyunting 30 Des 2026 | Tunggu pembekuan; catat snapshot/hash | Rendah setelah beku |
| Q12 Turnitin belum ada | Sedang | Syarat submisi | Penulis menjadwalkan; status tetap NOT READY | Tinggi untuk submisi |
| Administrasi Q14 belum diterapkan | Rendah | Keputusan penulis sudah VERIFIED | Terapkan ke generator/dokumen, QA, manifest | Rendah |
| Scope out-of-scope & OWASP AI-assisted disalahartikan | Rendah-sedang | 2 temuan di luar host; mapping AI | Cantumkan scope warning; label AI-assisted | Rendah |
| Secret/credential bocor di artefak/dokumen | Rendah | Riwayat scan/secret scan | Secret scan ulang sebelum final; jangan cetak API key | Rendah |

## F. Remaining Work

| # | Pekerjaan | Pemilik | Dependensi | Kriteria selesai |
|---|---|---|---|---|
| F1 | Bekukan snapshot kode proyek (hash/daftar berkas; tanpa commit Git sesuai instruksi) dan konfirmasi ke asisten | Penulis | Perbaikan kode selesai | Daftar hash kode + konfirmasi "beku" |
| F2 | Terapkan keputusan Q14 -> VERIFIED pada generator Audit/VR/ringkasan dan dokumen; ubah rekap 13/1/1 -> 14 VERIFIED / 0 PARTIALLY / 1 NOT AVAILABLE (Q12) | Asisten | F1 | Audit/VR/doc rebuild, QA PASS |
| F3 | Revisi paper EN & ID sesuai Bagian D (6 halaman, IEEE A4, EN-ID identik, tanpa nama/domain target, `[...]`, Loxs-compatible adapter) | Asisten | F1 | DOCX/PDF 6 hal, QA konten |
| F4 | Sinkronkan BAB IV, BAB V, panduan verifikasi, README evidence, Validation Report, Audit Q&A, generator terkait | Asisten | F1, F3 | Dokumen repo + Audit/VR konsisten |
| F5 | Perbarui dokumentasi generator/hash/QA/manifest/worklog; secret scan; pastikan root output tepat 8 file final + `work_files` | Asisten | F2-F4 | QA ALL_PASS, manifest OK, secret scan 0 hit, root output 8 file |
| F6 | Pelabelan manual 44 temuan oleh manusia (manual_label/manual_notes/reviewer/reviewed_at) - bukan AI | Penulis/reviewer | Bukti mentah/panduan | Worksheet terisi manusia; jika belum, tetap kosong dan dinyatakan |
| F7 | Uji Turnitin/similarity (Q12) | Penulis | Naskah final | Laporan similarity <= 30% |
| F8 | (Opsional) Arsipkan dump DB live/fingerprint dan cari skrip batch DS5 asli | Penulis/asisten | Akses lingkungan | Artefak baru terarsip dengan hash |
| F9 | (Opsional) Perbaiki sisa legacy kode: `predicted_class` CS, `is_tp_finding` RF, `confidence.py` fallback 1000/200, lookup placeholder caido | Penulis | Persetujuan pemilik kode | Test lulus + tidak ada label validitas dari RF |

## G. Final Verdict

**Status keseluruhan paket: NOT READY FOR SUBMISSION.** Alasan: Q12 similarity/Turnitin belum ada; ground truth manual 44 temuan belum ada (44/44 INCONCLUSIVE); provenance benchmark legacy tidak diketahui; naskah dan dokumen belum direvisi setelah audit RF; Q14 belum diterapkan ke dokumen; kode proyek masih dalam perbaikan saat audit.

**Status ilmiah RF:** evaluasi internal DiverseVul **VERIFIED sebagai artefak source-domain** (metrik reproducible, tetapi lemah: accuracy 58,66% < baseline 94,27%; F1 12,69%); penggunaan RF sebagai validator temuan HTTP / pengurang false positive **NOT VERIFIED**; klaim 92,80% **NOT AVAILABLE/ditarik**; benchmark 100 temuan **NOT VERIFIED** sebagai data lapangan.

**Status administrasi pertanyaan:** setelah pembaruan Q14 yang diputuskan penulis (TA belum dipublikasikan; tidak ada kebijakan yang melarang TA belum selesai dijadikan paper), status menjadi **14 VERIFIED (Q1-Q11, Q13-Q15) / 0 PARTIALLY VERIFIED / 1 NOT AVAILABLE (Q12)** - belum diterapkan ke dokumen per tanggal laporan ini.

**Gerbang berikutnya:** (1) penulis membekukan kode; (2) terapkan Q14 + rebuild Audit/VR; (3) revisi paper EN/ID; (4) sinkronkan dokumen repo; (5) QA/manifest/worklog/secret scan; (6) penulis melengkapi Turnitin dan (bila memungkinkan) pelabelan manual. Sampai itu selesai, keputusan tetap **NOT READY FOR SUBMISSION**.
