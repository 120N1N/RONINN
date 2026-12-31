# Metodologi Validasi Temuan CORVUS

Dokumen ini menjelaskan engine validasi temuan berbasis bukti yang diimplementasikan di `backend/core/finding_validation.py` dan alur triage arsip di `backend/core/finding_triage.py`. Engine bersifat deterministik, **tanpa jaringan**, dan tidak pernah mengarang request, response, header, body, baseline, atau bukti lain.

## 1. Empat status validasi

Status validasi adalah dimensi terpisah dari **severity** dan dari skor **Random Forest**.

| Status | Arti | Kapan diberikan |
|---|---|---|
| `CONFIRMED` | Bukti mentah/reproduksi langsung memenuhi klaim | Dump header menunjukkan header yang diklaim hilang benar-benar absen; `Set-Cookie` mentah menunjukkan flag yang diklaim hilang absen; body/HTML memuat signature eksposur/script tanpa integrity; output SQLMap terkonfirmasi; DOM `unescaped`; bukti akses tanpa otorisasi + data terekspos. |
| `LIKELY` | Bukti kuat sebagian, satu komponen belum lengkap | Body 200 memuat signature eksposur tetapi baseline soft-404 belum ada; payload XSS mentah di body tetapi eksekusi DOM belum terbukti; akses tanpa otorisasi ada tetapi data objek lain belum terbukti; dll. |
| `INCONCLUSIVE` | Bukti tidak cukup | **Default** untuk klaim yang hanya berupa deskripsi scanner, status HTTP biasa (403/401/301/302/200 tanpa body+baseline), output tool satu baris, atau heuristik. Bukan label false positive. |
| `REJECTED` | Bukti yang ada menentang klaim | Respons cocok dengan baseline soft-404; header/flag yang diklaim hilang ternyata ada; payload ter-escape di body; akses tanpa otorisasi ditolak; semua script eksternal memiliki `integrity`; output SQLMap menyatakan tidak injectable. |

Aturan penting:

- Bukti hilang **tidak pernah** menjadi `REJECTED`; selalu `INCONCLUSIVE` dengan daftar `missing_evidence`.
- `REJECTED` hanya diberikan bila ada bukti positif yang menentang klaim.
- `severity` tidak diubah oleh engine; field `severity_label` hanya cerminan. Saran severity LLM disimpan terpisah di `ai_suggested_severity`.
- Engine bekerja pada salinan temuan (input tidak dimutasi) dan mempertahankan field historis (`ai_brain_validation`, `rf_validation`, `manual_label`, dll.).

## 2. Bukti yang dibaca engine

Hanya field yang sudah ada pada temuan:

- Observasi HTTP: `http_status`/`status_code`, `length`, `redirect`, `body_hash`.
- Header mentah: `response_headers` (dict/string/JSON), `raw_headers`, `raw_response_headers`, `raw.headers`.
- Cookie: `set_cookie`, `raw_set_cookie`, header `Set-Cookie` di header mentah.
- Body/request mentah: `raw_response_body`, `response_body`, `raw_response`, `raw_html`, `body_excerpt`, `raw_request`, `request`.
- Baseline soft-404: `baseline`/`soft_404_baseline`/`baseline_404` (dict atau field datar `baseline_status`, `baseline_length`, `baseline_hash`, `baseline_redirect`).
- Bukti terstruktur: `dom_validation` (`state`, `score`), `reflection_context`, `access_control_test`/`idor_proof`, `xxe_proof`, `rate_limit_test`, `differential`/`sqli_evidence`, `ssti_proof`, `refuted`.
- Output tool: `raw` (string/objek) atau `sqlmap_output`/`tool_output`.

`collect_evidence()` mengembalikan `missing` (`raw_request`, `raw_response_body`, `raw_response_headers`, `soft_404_baseline`) dan `observed_evidence` berisi boolean kehadiran bukti. Tidak ada field bukti yang ditambahkan ke temuan; hanya metadata validasi.

## 3. Aturan per kategori

| Kategori | Aturan ringkas |
|---|---|
| `directory_discovery` (FFuf) | 401/403 → `INCONCLUSIVE` (akses ditolak bukan eksposur). 301/302/303/307/308 → `INCONCLUSIVE`; redirect trailing-slash dicatat `redirect_trailing_slash`. 200/204 tanpa body → `INCONCLUSIVE`; dengan body + signature sensitif → `LIKELY` (tanpa baseline) / `LIKELY` (baseline berbeda); cocok baseline soft-404 → `REJECTED`. |
| `sql_injection` | Output SQLMap dengan `is vulnerable` / `Parameter:` + `Type:` + parameter → `CONFIRMED`; diferensial ditolak → `REJECTED`; indikator diferensial tanpa respons mentah → `INCONCLUSIVE`/`LIKELY`; satu baris `[VULN]` tanpa request/response → `INCONCLUSIVE`. |
| `security_headers` (termasuk HSTS, clickjacking) | Tanpa dump header mentah → `INCONCLUSIVE`. Dengan header mentah: klik jacking `REJECTED` bila `X-Frame-Options: DENY/SAMEORIGIN` atau CSP `frame-ancestors`; selain itu `CONFIRMED`. Header lain: `REJECTED` bila semua klaim ada; `CONFIRMED` bila ada yang absen. |
| `cors` | Butuh header mentah; ACAO `*` + credentials atau merefleksikan origin uji → `CONFIRMED`; `*` tanpa credentials → `INCONCLUSIVE`; ACAO terbatas/absen → `REJECTED`. |
| `cookie` | Tanpa `Set-Cookie` mentah → `INCONCLUSIVE`. Flag diparse hanya dari atribut setelah `;` pada segmen cookie yang dituju (bukan dari nilai cookie). Flag absen → `CONFIRMED`; semua flag ada → `REJECTED`. |
| `xss` | Butuh payload + konteks. DOM `unescaped`/skor ≥ 0.99 → `CONFIRMED`; DOM `escaped` atau payload ter-escape di body → `REJECTED`; payload HTML mentah di body tanpa bukti eksekusi → `LIKELY`; canary alfanumerik saja atau tanpa body/konteks → `INCONCLUSIVE`. |
| `idor`/`bola` | Tanpa bukti akses tanpa otorisasi → `INCONCLUSIVE`. Bukti akses tanpa otorisasi + data terekspos/dua identitas → `CONFIRMED`; akses ditolak → `REJECTED`; hanya akses tanpa data → `LIKELY`. |
| `xxe` | Heuristik form/upload saja → `INCONCLUSIVE`; XML/DTD ditolak → `REJECTED`; ekspansi entity/file/OOB → `CONFIRMED`; XML diterima + diferensial → `LIKELY`. |
| `rate_limit` | Klaim tanpa uji → `INCONCLUSIVE`; 429/throttle terdeteksi → `REJECTED`; endpoint sensitif + ≥20 request tanpa 429 → `LIKELY`; endpoint publik saja → `INCONCLUSIVE`. |
| `tech_disclosure` | Butuh header mentah; banner cocok dengan `Server`/`X-Powered-By` → `CONFIRMED`; header ada tanpa banner → `REJECTED`; tanpa header → `INCONCLUSIVE`. |
| `sri` | Butuh HTML mentah; script eksternal tanpa `integrity` → `CONFIRMED`; semua ber-`integrity` → `REJECTED`; tanpa HTML → `INCONCLUSIVE`. |
| `info_disclosure`/`admin_exposure` | Butuh body mentah; signature sensitif/form login → `LIKELY` (baseline belum ada); cocok soft-404 → `REJECTED`; tanpa body → `INCONCLUSIVE`. |
| `ssti`/`generic` | Tanpa bukti evaluasi/diferensial → `INCONCLUSIVE`; `refuted=true` → `REJECTED`; evidence mentah generik → `LIKELY`. Kategori tak dikenal tetap `INCONCLUSIVE` kecuali ada `refuted`. |

## 4. Baseline / soft-404

- Baseline dianggap cocok bila status sama dan (redirect sama, atau length sama, atau hash body sama). Hash dihitung engine dari body bila tersedia, atau diambil dari `body_hash`.
- Respons yang cocok baseline adalah `REJECTED` untuk kategori eksposur (`directory_discovery`, `admin_exposure`) dengan rule `soft_404_baseline_match`.
- `ExistenceChecker` lama tidak lagi menghapus temuan di orkestrator; hasilnya hanya disimpan sebagai `existence_check_passed` + catatan. Penghapusan diam-diam dihentikan agar tidak ada temuan tanpa status.

## 5. Deduplikasi dan korelasi

- **Dedup** tetap di `backend/utils/normalizer.py`: hash `endpoint|tipe-kanonik|parameter`. Alias baru: `Exposed Directory or File`/`directory_discovery`/`directory_listing` → `directory_discovery`; `insecure_cookie_attributes`/`cookie_security` → `cookie_security`; `security_header`/`missing_header` → `missing_security_headers`. Metadata konsensus digabung; bukti mentah dari scanner lain hanya diisi bila field kosong (tidak pernah ditimpa/dikarang).
- **Korelasi** di `correlate_findings()`: menandai `correlation_key`, `correlation_group` (`VG-xxxxxxxx`), `related_finding_ids`, `correlation_group_size`. Contoh: tiga temuan cookie `PHPSESSID` (Secure, HttpOnly, atribut umum) berada di grup `cookie_flags:phpsessid`; temuan header/HSTS/clickjacking pada host yang sama berada di grup `security_headers:<host>`. Korelasi **tidak menghapus atau menggabungkan** temuan.

## 6. Random Forest sebagai advisory

`rf_validation`, `confidence_score`, `p_rf` hanya dilaporkan di `rf_advisory` dengan:

- `advisory_only: true`
- `used_for_validation: false`
- `ground_truth_for_http: false`
- `domain_note`: model dilatih pada DiverseVul (kode sumber statis C/C++), bukan ground truth temuan HTTP.

Engine tidak memakai RF untuk menaikkan status. Orkestrator juga tidak lagi menggabungkan RF ke `ai_brain_valid`/`is_tp`; refusal LLM tidak lagi menjadi True Positive; `adjusted_severity` LLM tidak menimpa `severity`.

## 7. Integrasi pipeline

1. Phase 5 custom checks: `ExistenceChecker` hanya anotasi (`existence_check_passed`, `existence_check_note`); temuan tetap masuk.
2. Phase 6.5 LLM: verdict advisory; refusal → `ai_brain_valid=None`, `ai_brain_verdict="Manual Review"`; saran severity disimpan terpisah.
3. Phase 6.55 (`finding_validation`): `validate_findings(findings, target=target)` lalu `correlate_findings(...)`; hasil ringkasan (`validation_summary`) disimpan di `scan.ai_summary`.
4. Frontend: `findingHelper.js` memprioritaskan `validation_status`; hanya `CONFIRMED` dihitung true positive; `AIBrainValidationCard.jsx` menampilkan status, alasan, bukti hilang, peringatan cakupan, dan RF advisory; tidak lagi default `isValid=true`/False Positive untuk yang belum diputuskan.

## 8. Triage arsip live v7

`scripts/triage_findings_validation.py` membaca `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` **read-only**, memverifikasi SHA-256 sebelum/sesudah, dan menulis artefak terpisah ke `output/work_files/`:

- `finding-validation-triage-report.md`
- `finding-validation-triage-2026-12-30.csv` (kolom asli + kolom triage; kolom manual tetap kosong)

Baris CSV dipetakan ke tipe internal (`infer_type_from_name`) dan hanya bukti teks arsip yang dipakai. Karena arsip tidak memuat body/header/`Set-Cookie`/baseline/request-response mentah, seluruh 44 temuan berstatus `INCONCLUSIVE`. Hasil ini **bukan ground truth manual** dan tidak boleh dihitung sebagai presisi/recall/F1.

## 9. Batasan

- Engine tidak melakukan scanning atau reproduksi aktif; ia hanya menilai bukti yang sudah dikumpulkan.
- Untuk `CONFIRMED` yang layak laporan penelitian, bukti mentah tetap perlu direproduksi manual oleh reviewer dan disimpan pada salinan lembar verifikasi baru.
- Perbaikan parser/collector (FFuf `-ac`, penyimpanan header/body mentah pada custom check/VulnCore) bersifat tambahan; sebagian temuan lama tetap `INCONCLUSIVE` sampai dipindai ulang dengan collector yang menyimpan bukti mentah.
- Dataset DiverseVul, model `.pkl`, lembar CSV manual, dokumen paper/TA, dan hasil historis tidak diubah.

## 10. Pembaruan 30 Desember 2026 (Phase 2, 3, 4, 7, 10)

- **Phase 2 (AI-BRAIN):** keluaran LLM divalidasi melalui `parse_validation_response()` dan `validate_validation_schema()` dengan kode error aman; retry korektif maksimum satu kali (`request_validation(max_attempts=2)`). Kegagalan parse/skema/unavailable/exception menjadi `validation_error` eksplisit (`ai_brain_validation_error=True`), bukan Manual Review dan bukan False Positive. Refusal tidak pernah menjadi True Positive. Manual Review tidak dihitung sebagai `validated_count`; `count_verdicts()` memisahkan `validated = tp + fp` dan `reviewed = tp + fp + manual`.
- **Phase 3 (RF):** output RF kini `ADVISORY_ONLY` dengan field terpisah `raw_model_prediction`, `model_confidence`, `advisory_status`, `advisory_label`, `evidence_validation_status`; `rf_validation`/`rf_advisory` tidak dipakai engine bukti atau LLM untuk memutuskan validitas. Lihat `docs/development/rf-advisory-integration-2026-12-30.md`.
- **Phase 4 (redaksi):** `backend/utils/redaction.py` meredaksi kredensial/token/cookie pada salinan hasil validasi tanpa menghapus struktur bukti; detail di `docs/development/evidence-redaction-and-reconciliation-2026-12-30.md`.
- **Phase 7 (rekonsiliasi):** `backend/core/scanner_reconciliation.py` memetakan setiap record raw ke temuan kanonik atau memberi `exclusion_reason`; laporan disimpan di `scan.tool_outputs["scanner_reconciliation"]`. Parser menyimpan `adapter_version`, `parsing_status`, `raw_scanner_reference`.
- **Phase 10 (eksperimen):** harness terpisah `backend/core/http_validation_experiment.py` dan `scripts/evaluate_http_validation_experiment.py`; dataset berlabel manusia belum tersedia sehingga status `NOT_AVAILABLE` dan tidak ada metrik HTTP yang diklaim. Lihat `docs/development/phase-10-http-experiment-status-2026-12-30.md`.
