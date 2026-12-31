# Prosedur Pelabelan Manusia dan Tinjauan Independen (Phase 10)

**Status:** protokol siap; dataset berlabel manusia belum ada; seluruh metrik HTTP tetap `NOT_AVAILABLE` / `null`.

Dokumen operasional lengkap ada di `experiments/http_validation/HUMAN_LABELING_PROTOCOL.md` di repositori CORVUS. Ringkasan untuk jejak audit finalisasi:

## Alur kerja yang telah ditetapkan
1. **Sample freeze:** daftar `finding_id` dari scan baru berizin (bukan 44 temuan v7) dibekukan beserta hash bukti sebelum pelabelan.
2. **Evidence collection:** request/response mentah, baseline soft-404, bukti DOM/eksekusi, dan hasil tool dikumpulkan; redaksi memakai `backend/utils/redaction.py`; bukti tidak aman di-`EXCLUDED`.
3. **Blinded human labeling:** pelabel manusia tidak melihat verdict CORVUS, RF advisory, atau label peninjau lain. Kolom wajib: `human_label` (`TRUE_POSITIVE`/`FALSE_POSITIVE`/`UNCERTAIN`/`EXCLUDED`), `human_label_evidence`, `reviewer_id` manusia, `reviewed_at`, `label_provenance=HUMAN_MANUAL_REVIEW`, `dataset_origin`.
4. **Independent review:** minimal dua peninjau manusia per baris; hitung kesepakatan (persentase/Cohen's kappa) tanpa mengarang angka; adjudikasi oleh peninjau ketiga; audit minimal 10% atau seluruh baris `CONFIRMED`/`REJECTED`.
5. **Kunci dataset:** hash CSV + manifest dikunci; perubahan setelah kunci = versi baru.
6. **Eksekusi harness:** `scripts/evaluate_http_validation_experiment.py` menolak kolom RF/AI dan provenance non-manusia; tanpa dataset keluar dengan status `NOT_AVAILABLE`, `metrics: null`.
7. **Pelaporan:** metrik CORVUS hanya pada subset diputuskan (`CONFIRMED`→POSITIVE, `REJECTED`→NEGATIVE), dengan coverage/abstain (`LIKELY`/`INCONCLUSIVE`) dan paired baseline scanner pada subset yang sama.

## Keputusan yang tidak boleh diubah tanpa bukti baru
- RF bukan validator HTTP dan tidak boleh menjadi prediktor/ground truth eksperimen.
- Label AI/LLM tidak boleh menggantikan label manusia.
- Angka v7 (44 temuan, semuanya `INCONCLUSIVE`) dan metrik DS5 (DiverseVul) tidak boleh dipakai sebagai hasil eksperimen HTTP.

## AUTHOR ACTION REQUIRED
Penulis perlu menyediakan target/lab, bukti mentah teredaksi, dua peninjau manusia, adjudikasi, dan menjalankan harness sebelum metrik HTTP dapat dilaporkan.
