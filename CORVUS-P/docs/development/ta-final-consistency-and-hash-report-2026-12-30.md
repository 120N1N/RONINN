# Laporan Konsistensi dan Hash Tugas Akhir Final - 30 Desember 2026

**Berkas:** `D:\jurnal\conference\TA DARREL .docx` dan `D:\jurnal\conference\TA DARREL .pdf`
**Status:** `VERIFIED - HASIL REVISI & REFRESH WORD SELESAI` (bukan berarti TA bebas revisi pembimbing; verifikasi ini hanya konsistensi internal terhadap bukti final).

## 1. Hash dan Ukuran Berkas

| Tahap | Berkas | Ukuran | SHA-256 |
|---|---|---:|---|
| Backup pra-revisi | `output/work_files/pre_final_ta_backup_2026-12-30/TA DARREL .docx` | 1.065.216 B | `380F355D900FF16A4CF817D12EAD0642F09207D33797A1FB93459EDE72790C40` |
| Sebelum refresh Word (setelah patch skrip final; nilai dicetak skrip sebelum Word Save) | `TA DARREL .docx` | - | `3698EE6FF5A59F504AEF06A3D93638779D53219A3CCA756366B7328FBF3076B8` |
| **Final DOCX** | `TA DARREL .docx` | 1.181.813 B | `769252444F12D73C69BE78818E4F500D8543397ABDE62A1040EE698255E73CB1` |
| **Final PDF** | `TA DARREL .pdf` | 1.693.842 B | `9EB6958C8611C2A1FB48C7D2D1B4968B56C1872716A472921656A2FFF166B9` |

PDF dihasilkan melalui `output/work_files/_word_refresh_and_pdf.ps1` (Word COM: update TOC/TOF/fields, `Save()`, export PDF). Output skrip: `updated=TOC exported D:\jurnal\conference\TA DARREL .pdf`.
Hash final di atas adalah hash setelah refresh Word terakhir; hash sebelum refresh (`3698EE...`) hanya tahap antara. Semua rujukan hash TA di dokumen lain (canonical metrics, phase 2 baseline, manifest, readiness report, paket final) memakai hash final.

## 2. Ringkasan Perubahan Naskah

Skrip revisi idempoten: `output/work_files/_revise_ta_final_2026-12-30.py` (selalu mulai dari backup pra-revisi).

- **49 paragraf** diganti: judul, abstrak ID/EN, keywords, rumusan/tujuan/manfaat/batasan (Bab I), bagian LLM/CS (Bab II), metodologi (Bab III), pengujian/AI-BRAIN/E2E/RF (Bab IV), kesimpulan/keterbatasan/saran (Bab V).
- **8 paragraf sisipan**:
  - 4 paragraf Bab III di bawah heading baru "Validasi Berbasis Bukti, RF Advisory, dan Kerangka Eksperimen HTTP": engine empat status, payload RF advisory, telemetri/deduplikasi, harness Phase 10.
  - 4 paragraf Bab IV: 44/44 `INCONCLUSIVE` + ringkasan terkoreksi, telemetri/deduplikasi, ceiling legacy RF/argmax, Phase 10 `NOT_AVAILABLE`.
- **10 sel tabel** diperbarui (T6R3, T9R7, T9R9, T21R0-R5; istilah indeks tabel internal skrip).
- **5 tabel cuplikan kode diselaraskan** dengan implementasi final:
  - `emit_log` + ringkasan blok pemanggilan Nuclei (tabel 10) - sesuai `backend/core/orchestrator.py`;
  - `generate_finding_hash` (tabel 11) - sesuai `backend/utils/normalizer.py`;
  - `extract_finding_features` (tabel 14) - sesuai `backend/core/confidence.py`;
  - `analyze_findings` (tabel 17) - default `high_threshold=80.0`/`medium_threshold=50.0`, payload `ADVISORY_ONLY` (`advisory_status`, `advisory_only`, `used_for_validation=false`, `ground_truth_for_http=false`, `raw_model_prediction`, `model_confidence`) dan label legacy dari argmax; cuplikan lama `p_val >= 0.50` dihapus;
  - `DOMValidator` (tabel 32) - `_inject_payload`, `validate_xss_detail`, `validate_xss` - sesuai `backend/core/dom_validator.py`.
- **Pembersihan tata letak:** dua paragraf page-break kosong (sebelum "Rencana rancangan dashboard" dan sebelum "BAB V") dihapus; page-break dipindahkan ke paragraf berikutnya. Tidak ada halaman kosong tersisa.
- **Hasil struktur akhir:** 676 paragraf; 34 tabel; 16 inline shape; 106 halaman PDF; TOC/TOF telah di-refresh.

## 3. Pemindaian Istilah Stale (context-aware)

Pemindaian dilakukan pada seluruh paragraf dan sel tabel DOCX final. Semua sisa istilah lama hanya muncul dalam konteks **riwayat/ditarik/legacy/tidak dipakai**:

| Istilah | Jumlah | Konteks aktual |
|---|---|---|
| `65 test` / `65 unit` | 2 (`65 test`), 0 (`65 unit`) | "Penambahan dari 65 test sebelumnya." (riwayat); "Angka 48 test dan 65 test pada naskah versi sebelumnya hanya riwayat; angka final adalah 120 test." |
| `24 validated` | 1 | "(ringkasan legacy 44 total/24 validated/20 unvalidated tidak dipakai lagi)" |
| `20 unvalidated` | 1 | idem, dalam tanda kurung legacy |
| `validator hibrida` | 0 | tidak ada |
| `is_tp = is_valid_LLM` | 1 | "Klaim lama is_tp = is_valid_LLM OR valid_RF dan ai_brain_valid = True pada refusal ditarik." |
| `ai_brain_valid = True` | 1 | idem |
| `92,80` / `92.80` | 11 + 1 (abstrak EN) | Semua dalam pernyataan "klaim DS-05 92,80% ditarik" atau penjelasan artefak DS-05 tidak ditemukan; paragraf 283 menyebut nilai narasi sumber lalu menegaskan artefak tidak memuat DS-05 dan klaim ditarik |
| `41,20 detik` | 0 | dihapus |
| `10,26` / `62,00` / `61,00` | 5 / 4 / 5 | Semua dalam konteks benchmark sintetis berprovenance tidak diketahui atau estimasi asumsi tanpa log; tidak diklaim sebagai hasil lapangan |
| `p_val >= 0.50` (cuplikan kode lama) | 0 | cuplikan kode tabel telah diselaraskan ke implementasi final (`high_threshold=80.0`, `medium_threshold=50.0`) |
| `max_depth 15` | 4 | Deskripsi artefak model yang benar (bukan klaim 7 fitur) |
| `DS-05` / `DS5` / `30.000` | 17 / 16 / 11 | Konteks "tidak ditemukan/ditarik"; tidak ada klaim aktif sebagai dataset terverifikasi |

Tidak ditemukan lagi klaim aktif `ai_brain_valid=True`, `is_tp = is_valid_LLM OR valid_RF`, atau "validator hibrida".

## 4. Verifikasi Isi dan Struktur PDF

- Jumlah halaman PDF: **106**.
- Halaman dengan teks <60 karakter: **tidak ada** (0 halaman kosong); seluruh halaman berisi teks atau gambar.
- Halaman berisi istilah kunci:
  - Heading "Validasi Berbasis Bukti, RF Advisory, dan Kerangka Eksperimen HTTP" tercantum di Daftar Isi (halaman PDF 7 / naskah vii, menuju halaman naskah 35) dan di badan naskah mulai halaman PDF 45.
  - "120 unit/component/integration test" -> halaman PDF 2, 3, 30, 36, 52, 54, 92, 100.
  - "0 tervalidasi, 0 TP, 0 FP, 24 manual review" -> halaman PDF 68 dan 93.
  - "NOT_AVAILABLE" -> halaman PDF 2, 3, 15, 26, 30, 36, 46, 68, 102.
  - Tabel 4.5 (hiperparameter) -> halaman PDF 74; Tabel 4.13 (benchmark sintetis) -> halaman PDF 87.
- TOC, Daftar Pustaka, dan LAMPIRAN terdeteksi.
- Gambar/inline shape utuh (16 object); tabel 34; tidak ada tabel kosong yang terdeteksi pada ekstraksi.
- Cuplikan kode dalam PDF memuat `high_threshold: float = 80.0`, `validate_xss_detail`, `directory_discovery`, dan baris `advisory_status`/`RF_ADVISORY_STATUS` (nilai dipecah Word pada baris kode, terverifikasi di DOCX).

## 5. Catatan Batas Verifikasi

- Verifikasi ini tidak menggantikan bimbingan/persetujuan dosen pembimbing TA.
- Surat izin tertulis tidak tersedia untuk diverifikasi asisten; TA memuat pernyataan bahwa izin tertulis dipegang penulis.
- Semua hash final di atas telah dimasukkan ke canonical metrics dan manifest final pada refresh manifest 30 Desember 2026.
