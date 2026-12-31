# Audit Provenance Bukti v7 (`caido_*`, AI-BRAIN, placeholder)

Tanggal: 2026-12-30
Objek: arsip `scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b` (44 temuan final).
Prinsip: hanya bukti yang dapat dilacak ke sumber aktual yang boleh disebut bukti; placeholder dan profil heuristik harus ditandai dan tidak boleh diperlakukan sebagai telemetri.

## 1. Asal field `caido_*`

### 1.1 Rantai kode

1. `backend/utils/caido_profiler.py` menyediakan `CaidoProfiler` (telemetri) dan `HeuristicProfiler`. `HeuristicProfiler` menghasilkan estimasi berbasis struktur endpoint (verb, jumlah parameter, content type, kedalaman) dengan `source="heuristic"`; ukuran respons tidak difabrikasi (0.0) dan `status_codes_seen=[]`.
2. `backend/core/normalizer.py` (`Normalizer.deduplicate`) membaca `tools_output/<scan_id>/caido_profile.json`. Untuk tiap temuan:
   - cari profil exact `caido_profile.get(endpoint)`;
   - jika tidak ada, cari key yang **base path**-nya sama (`key.split("?")[0].rstrip("/") == endpoint.split("?")[0].rstrip("/")`);
   - jika tetap tidak ada, pakai fallback hardcoded: `request_verb="GET"`, `param_count=0`, `auth_headers_present=0`, `content_type="other"`, `response_size_mean=1000.0`, `response_size_std=100.0`, `status_codes_seen=[200]`, `endpoint_depth=depth`.
3. Field `caido_*` lalu disalin ke finding. Nilai ini juga pernah masuk prompt AI-BRAIN melalui `real_caido_profile` di `backend/core/orchestrator.py` dan `AIBrainValidator.build_validation_prompt`.
4. `backend/core/confidence.py` memakai `caido_*` sebagai fitur RF, tetapi pada model `rf_ds5_est100.pkl` importance fitur-fitur tersebut 0.0 (lihat `docs/v7-rf-inference-audit.md`).

### 1.2 Isi `caido_profile.json` v7

- Jumlah entri: **523**.
- `source`: **523/523 `"heuristic"`**; tidak ada entri `"caido"` atau sumber telemetri aktual.
- `response_size_mean`: **0/523** bernilai non-nol (semua 0.0).
- `response_size_std`: semua 0.0.
- `status_codes_seen`: **0/523** berisi status code (semua `[]`).
- Contoh: `https://suarapipa.com` → `{GET, param_count 0, auth 0, content_type other, mean 0.0, std 0.0, status [], depth 0, source heuristic}`.

### 1.3 Provenance 44 temuan v7

| Provenance | Jumlah | Penjelasan |
|---|---:|---|
| `ACTUAL_TELEMETRY` | 0 | Tidak ada temuan yang `caido_*`-nya berasal dari traffic Caido aktual. |
| `HEURISTIC_PROFILE` | 14 | 13 temuan non-FFuf + 1 temuan FFuf (`COR-4B8E4D`, `/index.php`) yang mendapat profil heuristic `index.php?fuseaction=tri` melalui pencocokan base path. Nilai umumnya `0.0/0.0/[]`; `COR-4B8E4D` dapat `param_count=1`, `content_type=form`; `COR-84FC60` `param_count=1`, `form`; `COR-6B1448` depth 3; `COR-C6200D` depth 0. |
| `PLACEHOLDER_DEFAULT` | 30 | Temuan FFuf yang endpoint-nya tidak ada di profile; memakai fallback `GET/0/0/other/1000.0/100.0/[200]/depth`. Termasuk `COR-34B966`, `COR-486FB8`, `COR-284BB3`, dll. |
| `UNKNOWN` | 0 | — |
| **Total** | **44** | |

Verifikasi: 0 dari 31 endpoint FFuf di `findings.json` cocok persis dengan key `caido_profile.json`; 30 di antaranya memakai placeholder. Satu (`COR-4B8E4D`) cocok via base path — ini bukan telemetri endpoint `/index.php` itu sendiri, melainkan profil query `index.php?fuseaction=tri` yang dipakai karena normalizer mencocokkan base path. Ini merupakan mis-atribusi halus yang harus dibaca sebagai `HEURISTIC_PROFILE`, bukan bukti.

### 1.4 Dampak

- RF: tidak mengubah `p_rf` pada model ini karena importance 0.0.
- AI-BRAIN: prompt lama menyajikan nilai `1000±100`, `[200]`, verb/param/depth seolah-olah "Traffic Profile (Caido CLI)". Beberapa reasoning LLM mengutip angka tersebut (mis. `200/1000±100`). Itu bukan bukti traffic aktual dan tidak boleh dijadikan dasar verifikasi.
- `confidence_score`: dihitung dari composite RF/`s_tool`/`v_dom`, bukan dari caido. Namun caido tetap memengaruhi narasi AI.

## 2. Koreksi provenance yang diterapkan

- `Normalizer.deduplicate` sekarang menetapkan:
  - `evidence_provenance`: `ACTUAL_TELEMETRY` (hanya bila `profile.source` ∈ `caido`, `caido_cli`, `caido-cli`, `http_telemetry`, `actual`), `HEURISTIC_PROFILE` (source `heuristic`), `PLACEHOLDER_DEFAULT` (fallback hardcoded), atau `UNKNOWN`;
  - `evidence_source`: mis. `caido_profile:heuristic`, `caido_profile:caido`, `placeholder_default`;
  - `caido_profile_source`, `caido_evidence_is_placeholder`.
- `orchestrator.py` hanya membentuk `real_caido_profile` untuk prompt AI bila `evidence_provenance == "ACTUAL_TELEMETRY"`; heuristic/placeholder/unknown tidak dikirim sebagai Traffic Profile.
- `ai_brain.py` menampilkan `Evidence Provenance` dan `Evidence Source` pada bagian Traffic Profile bila ada.
- Placeholder tetap disimpan sementara untuk kompatibilitas skema, tetapi ditandai eksplisit dan tidak boleh disebut bukti.

## 3. AI-BRAIN dan `validation_error`

- Ringkasan historis v7: `validated_count=24`, `manual_review_count=24`. Semua 24 memiliki `ai_brain_validation` dengan `is_valid=False`, verdict `Manual Review`, `ai_brain_manual_review=True`. `Manual Review` **bukan** hasil validasi final.
- 20 temuan lain tidak memiliki `ai_brain_validation`:
  - 19 `unvalidated`;
  - 1 `validation_error`: `COR-20ECFC` (`https://suarapipa.com/.well-known/acme-challenge`), `ai_brain_status="Heuristic fallback: Expecting ',' delimiter: line 6 column 597 (char 763)"`. Log menunjukkan `Validation error for Exposed Directory or File: Expecting ',' delimiter...`. Ini kegagalan parsing JSON respons LLM (25 percobaan; 24 sukses, 1 error), bukan validasi heuristik.
- Kode kini:
  - `classify_validation_state`/`count_validation_states` di `backend/core/ai_verdict.py` membedakan lima state: `validated_confirmed`, `validated_rejected`, `manual_review_required`, `unvalidated`, `validation_error`.
  - State `validation_error` dikenali dari status/marker error (`Validation error`, `Heuristic fallback`, `fallback`, `unavailable`, `error`) atau `ai_brain_validation_error=True`.
  - Error baru ditulis `Validation error: ...` dan `ai_brain_validation_error=True` (bukan "Heuristic fallback").
  - Ringkasan (`orchestrator.py`, `routes.py`) tidak lagi menghitung Manual Review sebagai `validated_count`; histori lama diberi representasi terkoreksi tanpa menghapus `legacy_summary`.

Angka v7 terkoreksi:

| State | Jumlah |
|---|---:|
| `validated_confirmed` | 0 |
| `validated_rejected` | 0 |
| `manual_review_required` | 24 |
| `validation_error` | 1 (`COR-20ECFC`) |
| `unvalidated` | 19 |
| Total | 44 |

Pernyataan pelaporan: **"24 temuan masuk ke antrean Manual Review, sedangkan 20 temuan lainnya belum memiliki hasil validasi AI yang dapat digunakan sebagai keputusan final."** (20 = 19 unvalidated + 1 validation error).

## 4. Bukti historis tidak diubah

- `findings.json`, `scan.json`, `caido_profile.json`, `loxs.txt`, `sqlmap.txt` tidak dimodifikasi; hash tetap sama seperti di `docs/v7-forensic-anomaly-audit.md`.
- Rekonsiliasi `output/work_files/v7-finding-reconciliation.csv` menambahkan kolom `analysis_caido_evidence_provenance`, `analysis_caido_evidence_source`, `analysis_caido_profile_source`, `analysis_ai_brain_validation_state`, dan kolom analisis lain tanpa menimpa field asli.
- Tidak ada temuan yang dipromosikan atau ditolak; semua 44 tetap `INCONCLUSIVE` dan belum tervalidasi manual.
