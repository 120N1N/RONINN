# Keterbatasan yang Diketahui (30 Desember 2026)

## Ilmiah / evaluasi

- **Belum ada evaluasi akurasi validasi HTTP berlabel manusia.** Eksperimen Phase 10 belum berjalan karena dataset berlabel manusia belum ada; tidak ada klaim precision/recall/F1/FPR/akurasi HTTP.
- **Angka DS5 adalah metrik source-domain.** Model RF dilatih dan diuji pada DiverseVul (kode sumber C/C++): accuracy 58,66%; precision 7,22%; recall 52,39%; F1 12,69%; FPR 40,96%; baseline mayoritas 94,27%. Tidak berlaku untuk validasi temuan HTTP.
- **RF sebagai validator HTTP / pengurang false positive: NOT VERIFIED.** RF sekarang `ADVISORY_ONLY`; field `predicted_class` legacy dipertahankan hanya untuk kompatibilitas.
- **Live v7 tidak memiliki bukti mentah.** Seluruh 44 temuan v7 berstatus `INCONCLUSIVE`; `COR-C6200D` (SQLi High, adapter Loxs) tetap `INCONCLUSIVE`. 24 Manual Review, 19 unvalidated, 1 validation_error; 0 confirmed/rejected. Angka historis tidak diubah.
- **Benchmark legacy 100 temuan / 92,80%** memiliki provenance tidak diketahui dan dianggap simulasi; klaim 92,80% tetap ditarik.
- **Q12 similarity/Turnitin: NOT AVAILABLE.** Status keseluruhan paket submisi: **NOT READY FOR SUBMISSION**.

## Teknis

- Collector lama (custom checks, VulnCore, Loxs, FFuf) belum semuanya menyimpan header/body/`Set-Cookie`/baseline mentah; temuan tanpa bukti mentah akan abstain (`INCONCLUSIVE`) sampai dipindai ulang dengan collector yang menyimpan bukti.
- Parser FFuf menyimpan metadata adapter dan status/length/redirect, tetapi perintah FFuf belum memakai `-ac`/auto-calibration penuh; baseline soft-404 belum tersedia untuk semua scan.
- `ExistenceChecker` lama masih berjalan sebagai advisory; penghapusan diam-diam temuan sudah dihentikan, tetapi baseline multi-path yang lebih kuat belum diimplementasikan.
- Hash dedup kanonik `rstrip("/").lower()` masih menyebabkan tabrakan path yang hanya berbeda trailing slash/kapitalisasi (mis. `/cgi-bin` vs `/cgi-bin/`, `/phpmyadmin` vs `/phpMyAdmin`). Perilaku ini dipertahankan untuk kompatibilitas dan dicatat sebagai kandidat perbaikan lanjutan; rekonsiliasi mencatat setiap record yang dilebur (`MERGED_AS_DUPLICATE`).
- `caido_profile` fallback masih memakai nilai placeholder 1000/100/[200]; field ini ditandai `PLACEHOLDER_DEFAULT`, bukan telemetry, dan hanya memengaruhi diagnostik advisory RF.
- Ringkasan legacy di database tidak dimigrasikan; koreksi dilakukan saat pembacaan (`legacy_summary` dipertahankan). `unvalidated_count` legacy mencakup `unvalidated + validation_error`.
- Frontend: kartu RF sudah netral; beberapa halaman lama masih memiliki label warisan yang perlu dibaca sebagai "belum terkonfirmasi" bila `validation_status` tidak ada.
- `scripts/inject_reports.py` (baris 102) masih memuat logika `predicted_class` legacy dengan ambang 0,70. Skrip ini sudah diaudit (30 Des 2026): merupakan helper demo/benchmark sintetis, tidak dipanggil oleh API, pipeline scan, pytest, maupun harness Phase 10, dan **tidak diubah** agar artefak benchmark historis tidak termutasi. Skrip ini tidak boleh dipakai untuk klaim validasi HTTP atau sebagai sumber status validasi.
- Provenance DB live PostgreSQL dan isi tabel fingerprint tidak tersedia lokal; DB snapshot `CORVUSTEST/corvus_red.db` menunjukkan DS4 `is_active=1`/DS5 `is_active=0` sementara perilaku live memakai DS5; jalur pemilihan model DB belum terbukti penuh.
- Skrip batch asli DS5 14 fitur tidak ditemukan; reproduksi bergantung pada arsip `_repro_split.py`/`_repro_ds5.py`.
- Q14 berstatus `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`; rekap Q final: 11 `VERIFIED` (Q2-Q11, Q15; Q9 untuk integrasi teknis, Q15 untuk desain final), 3 `PARTIALLY VERIFIED` (Q1, Q13, Q14), 1 `NOT AVAILABLE` (Q12). Draf email berisi 4 pertanyaan spesifik sudah tersedia (`author-action-q14-organizer-email-2026-12-30.md`) tetapi belum dikirim; balasan resmi organizer belum ada.
- Surat izin tertulis dipegang penulis dan tidak diverifikasi asisten; satu-satunya bukti di repositori adalah `docs/authorizations/USER_ATTESTATION_2026-12-26.md` yang mencatat izin lisan dan surat tertulis masih diproses pada 26 Des 2026. Status: `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`.
- Identitas/afiliasi/email/ORCID/persetujuan tertulis seluruh penulis belum terverifikasi; PDF eXpress/EDAS `NOT_EXECUTED`; laporan Turnitin Q12 `NOT AVAILABLE - INTENTIONALLY DEFERRED`.
- `.env` lokal berisi nilai berpola API key; tidak dicetak/dibagikan/di-package dan tidak masuk manifest/deliverable.
