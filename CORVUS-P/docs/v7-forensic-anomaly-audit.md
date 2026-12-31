# Audit Forensik Anomali v7 (CORVUS)

Tanggal audit: 2026-12-30
Objek: arsip live scan v7 `scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b`
(target `https://suarapipa.com`, 44 temuan final).
Sifat audit: **read-only terhadap arsip historis**; tidak ada scan baru ke target eksternal, tidak ada data historis yang diubah/dihapus, tidak ada label manual yang dibuat.

> **Koreksi pelaporan wajib.** Gunakan pernyataan berikut:
> **"24 temuan masuk ke antrean Manual Review, sedangkan 20 temuan lainnya belum memiliki hasil validasi AI yang dapat digunakan sebagai keputusan final."**
>
> Dari 20 temuan tersebut, 19 berstatus `unvalidated` dan 1 berstatus `validation_error` (kegagalan parsing JSON LLM pada `COR-20ECFC`, bukan hasil validasi). Semua 44 temuan **belum tervalidasi manual**, dan **tidak satupun** boleh disebut False Positive hanya karena prediksi RF legacy.

## 1. Ringkasan eksekutif

| Anomali | Akar masalah (root cause) | Status koreksi |
|---|---|---|
| 1. RF: semua 44 "False Positive" | `predicted_class` legacy bukan `model.predict`, melainkan ambang composite confidence `cs >= 0.70`; dengan `s_tool=0.2` dan `v_dom=0.5` ceiling `cs=0.66`, sehingga FP dijamin secara struktural. Model hanya memakai fitur `owasp_category` (importance 1.0; 13 fitur lain 0.0). | Terkonfirmasi penuh; lihat `docs/v7-rf-inference-audit.md`. Prediksi historis tidak diubah. |
| 2. AI-BRAIN `validated_count=24` | `validated_count` dihitung dari `len(findings with ai_brain_validation/ai_validation)`, padahal 24 temuan itu berverdict `Manual Review`, `is_valid=False`. Satu temuan gagal parsing JSON tetapi dilabeli "Heuristic fallback". | Terminologi dan counter diperbaiki di kode; data historis direpresentasikan ulang tanpa menghapus `legacy_summary`. |
| 3. `caido_*` | Nilai `caido_*` bukan telemetri aktual: 30 temuan memakai placeholder default (`GET/0/other/1000±100/[200]`), 14 memakai `caido_profile.json` ber-source `heuristic` (523/523 entri heuristic, `response_size_mean=0`, `status_codes_seen=[]`). | Provenance eksplisit ditambahkan; placeholder/heuristic tidak lagi disodorkan ke LLM sebagai bukti traffic aktual. |
| 4. `is_duplicate=True` pada 43 temuan | Field legacy ini berarti "fingerprint sudah pernah terlihat pada scan lain" (`last_seen_scan_id != scan_id`), bukan duplikat dalam satu run. 43 hash cocok dengan scan sebelumnya `57a83320-...`; tidak ada duplikat di dalam 44 temuan final. | Semantik dipisah menjadi `is_duplicate`, `duplicate_candidate`, `duplicate_group_id`, `canonical_finding_id`, `deduplication_status`. |
| 5. `COR-C6200D` (SQLi, High) | Temuan berasal dari adapter Loxs (bukan binary upstream), line `[VULN] SQL Injection https://suarapipa.com (param=email; payload="'")`. Severity High ditetapkan hardcoded oleh `Parser.parse_loxs` untuk tipe `sql_injection/xss/lfi`. SQLMap hanya menguji 3 endpoint GET `index.php?fuseaction=...`; tidak ada parameter `email`/endpoint yang sama, sehingga SQLMap **tidak membuktikan** temuan Loxs salah. | Status tetap `INCONCLUSIVE`; perbandingan endpoint/parameter didokumentasikan. |
| 6. OWASP/scope | Mapping OWASP di CSV tambahan adalah klasifikasi berbantuan AI, bukan validasi. Dua temuan berada di host pihak ketiga. | Ditandai `AI-assisted classification, not validation`, `scope_status=OUT_OF_SCOPE` untuk 2 temuan, dan FFuf 33→31 direkonsiliasi. |

## 2. Bukti sumber (hash SHA-256)

| Artefak | SHA-256 |
|---|---|
| `.../scan_f4c63427-.../findings.json` | `A11AFD359BE2C11CD77AC9C4A3699E1A9815B430A0EBED47E8E12C4AAC27972F` |
| `.../scan_f4c63427-.../scan.json` | `5403FFB2A862F0AECA6055D2344ED9674E2E2AC99E4B4FEF918150850943856C` |
| `.../tools_output/ffuf.json` | `D8069B9E4470D1A53D439ED2E324B9CF85EBCD305B1DED0237C2D53D53241C22` |
| `.../tools_output/loxs.txt` | `FB2E61E8C08A773799E9F836F73D41F157B14442A6407843299E6F85B2862266` |
| `.../tools_output/sqlmap.txt` | `2CD86233FC9406CB5E11884750D342512DCB2519FBA040F08F1F0308E7398D89` |
| `.../tools_output/caido_profile.json` | `90B60A485E1B0E9FD3F9A7FB97CA419E51B3A5E31B4C553B84F60A4415A6B11F` |
| `scan_57a83320-.../findings.json` (scan sebelumnya) | `D40D699EA12633BFC7ECEA690CC837737E9D92C83E7E86FCAEAE060F6AFF822A` |
| `models/rf_ds5_est100.pkl` | `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1` |
| `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` (tidak diubah) | `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D` |

Artefak rekonsiliasi yang dihasilkan (kolom asli dipertahankan, kolom analisis ditambahkan terpisah):

- `output/work_files/v7-finding-reconciliation.csv` — 44 baris temuan + kolom analisis.
- `output/work_files/v7-ffuf-path-reconciliation.csv` — 33 path FFuf → disposisi.
- Generator: `scripts/audit_v7_forensics.py` (read-only).

## 3. Temuan per anomali

### 3.1 Anomali 1 — RF memprediksi 44/44 False Positive

Detail lengkap ada di `docs/v7-rf-inference-audit.md`. Ringkas:

- `backend/core/orchestrator.py` menghitung `cs = 0.50*p_rf + 0.30*s_tool + 0.20*v_dom`, lalu `pred_class = "Valid Finding" if cs >= 0.70 else "False Positive"` (ambang `OPERATIONAL_THRESHOLD=0.70`). Nilai ini **bukan** keluaran `model.predict`.
- Pada v7: 40 temuan `s_tool=0.2`, 4 temuan `s_tool=0.0`; 43 temuan `v_dom=0.5`, 1 temuan `v_dom=0.0`. Dengan `p_rf <= 1.0`, ceiling `cs` adalah `0.5 + 0.06 + 0.1 = 0.66` (atau 0.60 untuk `s_tool=0`). Semua di bawah 0.70, sehingga label "False Positive" **dijamin secara struktural**.
- Model `rf_ds5_est100.pkl` memang menerima fitur turunan temuan, bukan fallback kosong. Namun `feature_importances_`: `owasp_category=1.0`, 13 fitur lain `0.0`. Probabilitas kelas 1 hanya bergantung pada OWASP: A05=0.6409 (34 temuan), A08=0.7849 (1), A04=0.4366 (2), A06=0.3121 (1), A02=0.1145 (2), A03=0.0102 (3), A07=0.0 (1). `model.predict` akan memberi kelas 1 untuk 35 temuan (A05+A08) dan kelas 0 untuk 9 temuan — berbeda dari label legacy.
- Training DS5 (`323383750fb840628f27d7f0eb49e88e_train/test.csv`) memakai 14 fitur + label; 13 fitur non-OWASP konstan (mis. `severity_score=1`, `endpoint_depth=0`, `caido_response_size_mean=1000`, `caido_response_size_std=100`, `caido_status_codes_seen=1`), `owasp_category` bervariasi (623 nilai unik di train). Refit 100 pohon menghasilkan prediksi identik dengan model tersimpan; metrik test: accuracy 0.5866, precision 0.0722, recall 0.5239, F1 0.1269, FPR 0.4096 (`docs/evidence_v7_2026-12-26/_repro_ds5_result.json`).
- Dampak ke field lain: RF **tidak** mengubah `severity` final; `adjusted_severity` dari AI-BRAIN disimpan terpisah sebagai `ai_suggested_severity`. `confidence_score`/`confidence_level` dihitung dari composite `cs` di atas, sehingga 43 `LOW` dan 1 `MEDIUM`. RF hanya advisory dan bukan ground truth HTTP.
- Kesimpulan: 44 "False Positive" adalah artefak rumus legacy, **bukan** bukti bahwa 44 temuan FP. Ke-44 temuan tetap `INCONCLUSIVE` dan belum tervalidasi manual.

### 3.2 Anomali 2 — AI-BRAIN "validated_count=24"

Bukti:

- `scan.json`/`ai_brain_summary`: `total_findings=44`, `validated_count=24`, `tp_count=0`, `fp_count=0`, `manual_review_count=24`, `unvalidated_count=20`, `avg_confidence≈0.3962`.
- 24 temuan memiliki `ai_brain_validation` (semua `is_valid=False`, verdict `Manual Review`, `ai_brain_manual_review=True`). 20 lainnya tidak memiliki hasil validasi LLM.
- Log: 25 percobaan validasi (batas `max_validations=25` untuk mode core/standard). 24 berhasil diparse menjadi `Manual Review`; 1 gagal dengan `Expecting ',' delimiter: line 6 column 597 (char 763)` pada `COR-20ECFC`.
- `COR-20ECFC` menyimpan `ai_brain_status="Heuristic fallback: Expecting ',' delimiter..."`; ini menyesatkan karena tidak ada validasi heuristik — hanya error parsing JSON.
- `ai_brain_validation.adjusted_severity` tidak sama dengan `severity` pada 0 temuan (tidak ada perubahan severity tersimpan di v7).

Koreksi yang diterapkan di kode:

- `backend/core/ai_verdict.py`: tambah `classify_validation_state` dan `count_validation_states` dengan state `validated_confirmed`, `validated_rejected`, `manual_review_required`, `unvalidated`, `validation_error`. `Manual Review` tidak dihitung sebagai `validated`.
- `backend/core/orchestrator.py`: summary baru memakai state di atas; `validated_count` legacy kini hanya `validated_confirmed + validated_rejected`; `manual_review_count`, `unvalidated_count`, `validation_error_count`, `ai_reviewed_count` disediakan terpisah; error validasi ditulis `Validation error: ...` + `ai_brain_validation_error=True`.
- `backend/api/routes.py`: `ensure_ai_summary` untuk histori lama menambahkan state terkoreksi dan menyimpan summary asli di `legacy_summary` (tidak menghapus data historis).

Interpretasi v7 yang benar:

| State | Jumlah | Temuan |
|---|---:|---|
| `validated_confirmed` | 0 | — |
| `validated_rejected` | 0 | — |
| `manual_review_required` | 24 | 24 temuan dengan verdict Manual Review |
| `validation_error` | 1 | `COR-20ECFC` |
| `unvalidated` | 19 | 19 temuan tanpa percobaan validasi |
| **Total** | **44** | |

Dengan demikian pernyataan wajib di atas tepat: 24 masuk antrean Manual Review; 20 lainnya (19 unvalidated + 1 validation_error) belum punya hasil validasi AI final.

### 3.3 Anomali 3 — Asal `caido_*`

Detail lengkap ada di `docs/v7-evidence-provenance-audit.md`. Ringkas:

- `Normalizer.deduplicate` memuat `tools_output/<scan_id>/caido_profile.json`; jika endpoint tidak ada, dipakai fallback hardcoded `{GET, 0, 0, "other", 1000.0, 100.0, [200], depth}`.
- `caido_profile.json` v7 berisi 523 entri, **semuanya** `source="heuristic"`; seluruhnya `response_size_mean=0.0`, `std=0.0`, `status_codes_seen=[]`. Tidak ada telemetri Caido aktual.
- 0 dari 31 endpoint FFuf ditemukan persis di profile. 30 temuan FFuf memakai placeholder default 1000/100/[200] (sesuai dengan `caido_*` tersimpan). 1 temuan FFuf (`COR-4B8E4D`, `/index.php`) mendapat profil heuristic via pencocokan base-path `index.php?fuseaction=tri` (param_count=1, form, 0/0/[]). 13 temuan non-FFuf memakai profil heuristic exact-match (umumnya 0/0/[]; `COR-C6200D` depth 0; `COR-84FC60` param 1/form; `COR-6B1448` depth 3).
- Total provenance v7: **30 `PLACEHOLDER_DEFAULT` + 14 `HEURISTIC_PROFILE` = 44**. Tidak ada `ACTUAL_TELEMETRY`.
- Caido hanya memengaruhi RF lewat fitur yang importance-nya 0.0; tetapi nilai ini pernah masuk prompt AI-BRAIN dan dikutip dalam reasoning (mis. "200/1000±100"). Setelah perbaikan, hanya `evidence_provenance == "ACTUAL_TELEMETRY"` yang dikirim ke LLM sebagai Traffic Profile; heuristic/placeholder tidak.

### 3.4 Anomali 4 — Deduplikasi

Detail lengkap ada di `docs/v7-deduplication-audit.md`. Ringkas:

- `is_duplicate=True` (43 temuan) diset oleh `Normalizer.deduplicate` ketika fingerprint sudah ada di DB dari scan lain (`fingerprint.last_seen_scan_id != scan_id`); `original_scan_id` diisi `first_seen_scan_id`. Ini penanda **cross-scan previously seen**, bukan duplikat dalam satu run.
- 43 dari 44 temuan v7 cocok hash legacy dengan scan sebelumnya `57a83320-...` (44 temuan, semua `is_duplicate=False`). Satu-satunya yang baru adalah `COR-84FC60` (`fonts.googleapis.com`).
- Di dalam 44 temuan final v7, 44 hash legacy unik — tidak ada duplikat internal. Rekonsiliasi 47 raw → 44 final:
  - 33 path FFuf → 31 temuan: `/cgi-bin` (301) melebur ke `/cgi-bin/` (403, `COR-486FB8`); `/phpmyadmin` (301) melebur ke `/phpMyAdmin` (301, `COR-284BB3`) karena hash legacy `rstrip("/").lower()`.
  - 1 temuan VulnCore A05 `missing_security_headers` melebur ke temuan heuristic-core `COR-B6B5FE` (source `None`, `tools_detected=['vulncore-module-a05:2021']`).
  - 35 lainnya (5 heuristic-core + 7 VulnCore tersisa + 1 Loxs + 31 FFuf) = 44. Tidak ada temuan yang hilang tanpa jejak.
- RF dievaluasi pada 47 raw findings; setelah dedup final menjadi 44. AI-BRAIN melakukan 25 percobaan pada urutan raw (log menunjukkan `/cgi-bin/` dan `/cgi-bin` keduanya divalidasi), lalu final hanya menyimpan kanonik `/cgi-bin/`.

### 3.5 Anomali 5 — `COR-C6200D` (Loxs SQL Injection)

Bukti:

- `findings.json`: `id=COR-C6200D`, `type=sql_injection`, `name=Sql Injection`, `endpoint=https://suarapipa.com`, `severity=High`, `source=loxs`, `owasp_code=A03:2021`, `confidence_score=16.5`, `confidence_level=LOW`, `ai_brain_validation=None`, `is_duplicate=True`.
- `tools_output/loxs.txt`: `[VULN] SQL Injection https://suarapipa.com (param=email; payload="'")` dan `[loxs-adapter] checks completed: endpoints=5 requests=31 findings=1 (adapter checks, not upstream coffinxp/loxs binary)`.
- `scripts/loxs_cli.py`: adapter melakukan `_discover(base_url)` (link berparameter + form + base URL berquery), lalu untuk tiap endpoint/parameter mengirim baseline dan payload `SQLI_PAYLOADS = ["'", '"', "' OR '1'='1"]`; temuan dicatat bila body memuat pola error SQL dan baseline tidak. `Parser.parse_loxs` menetapkan `severity = 'HIGH'` untuk `sql_injection`, `xss`, `lfi` — jadi **High adalah konstanta parser berdasarkan tipe, bukan bukti dampak**.
- `tools_output/sqlmap.txt` hanya memuat command target3: `sqlmap -u https://suarapipa.com/index.php?fuseaction=berita_det&id=10 ...`; log scan menunjukkan SQLMap menguji tiga target GET:
  1. `https://suarapipa.com/index.php?fuseaction=tri`
  2. `https://suarapipa.com/index.php?fuseaction=berita_det&id=12`
  3. `https://suarapipa.com/index.php?fuseaction=berita_det&id=10`
  Ketiganya dilaporkan tidak ada parameter injectable. `tools_output/sqlmap/target{1,2,3}/suarapipa.com/target.txt` berisi command tersebut; direktori log target kosong.
- Perbandingan: Loxs melaporkan endpoint root `https://suarapipa.com` dengan parameter `email` (kemungkinan dari form), sedangkan SQLMap hanya menguji parameter query `fuseaction`/`id` pada `index.php`. **Tidak ada overlap endpoint+parameter**. Karena itu SQLMap tidak menguji parameter `email`, sehingga tidak dapat dipakai untuk mengonfirmasi maupun menolak temuan Loxs. Klaim "SQLMap membuktikan Loxs salah" tidak valid.
- Catatan tambahan: payload `'` pada request tersebut hanya memicu pola error SQL menurut adapter; bukti mentah response body tidak tersimpan di finding (hanya baris `[VULN]`). Karena itu status evidence-based tetap `INCONCLUSIVE`; diperlukan verifikasi manual/terkontrol (mis. pengujian terotorisasi pada form `email` dengan bukti response/DB Error) sebelum konfirmasi.

### 3.6 Anomali 6 — OWASP mapping, scope, dan FFuf 33 vs 31

- Mapping OWASP pada `docs/validasi_owasp_top10_v7_2026-12-30.md` / `_owasp_mapping_v7_2026-12-30.csv` adalah **AI-assisted classification, not validation**; confidence-nya Medium 8, Low 31, Unknown 5 (COR-20ECFC, COR-B58C43, COR-BF184E, COR-4B8E4D, COR-DB4E4B). Mapping ini tidak boleh menaikkan status validasi. OWASP code scanner di findings: A05=34, A03=3, A02=2, A04=2, A06/A07/A08=1.
- Scope: target `https://suarapipa.com`. Dua temuan di host pihak ketiga:
  - `COR-84FC60`: `reflected_xss_potential`, endpoint `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7` (VulnCore-Module-A03), `dom_validation.state=none`, score 0.0; tidak ada bukti eksekusi XSS.
  - `COR-6B1448`: `predictable_resource_id`, endpoint `http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan` (VulnCore-Module-A04).
  Keduanya ditandai `scope_status=OUT_OF_SCOPE` dan `scope_warning`; temuan host pihak ketiga tidak boleh dinyatakan sebagai temuan target tervalidasi. Validator menurunkan klaim CONFIRMED/LIKELY menjadi `INCONCLUSIVE` dengan `missing_evidence=evidence_within_target_scope` dan rule `scope_out_of_target`.
- FFuf: `ffuf.json` memuat 33 hasil; findings final memuat 31 temuan source `ffuf`. Dua path tidak menjadi temuan terpisah karena merupakan varian redirect yang melebur dalam hash legacy:
  - `https://suarapipa.com/cgi-bin` (301 → `/cgi-bin/`) melebur dengan `https://suarapipa.com/cgi-bin/` (403, `COR-486FB8`).
  - `https://suarapipa.com/phpmyadmin` (301 → `/phpmyadmin/`) melebur dengan `https://suarapipa.com/phpMyAdmin` (301, `COR-284BB3`).
  Keduanya bukan "hilang"; keduanya duplikat path setelah normalisasi. Namun perlu dicatat: `COR-284BB3` adalah redirect 301 (bukan 200), sementara sebagian reasoning LLM menyebut "HTTP 200" — contoh lain bahwa reasoning AI tidak boleh dianggap bukti.

## 4. Status akhir dan batasan

- Semua 44 temuan: `validation_status=INCONCLUSIVE`, `analysis_independently_verified=NO`, `analysis_manual_ground_truth=UNVERIFIED_NO_MANUAL_LABEL`.
- Tidak ada temuan yang disebut `REJECTED` tanpa bukti; tidak ada temuan yang dipromosikan `CONFIRMED` tanpa bukti.
- Tidak ada perubahan pada `findings.json`, `scan.json`, CSV verifikasi manual, atau artefak arsip lain. Perubahan hanya pada kode aplikasi, tes, dokumen audit, dan artefak rekonsiliasi baru.
- Keterbatasan: raw 47-finding pre-dedup tidak tersimpan sebagai file; rekonstruksi 47→44 didasarkan pada log validasi (25 percobaan), `tools_detected` pada `COR-B6B5FE`, dan hash 44 temuan final. Tidak ada angka presisi/recall/F1 live yang dapat diklaim dari v7.
