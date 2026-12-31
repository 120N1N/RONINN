# Laporan Audit Konsistensi Paper Conference EN/ID — 30 Desember 2026

**Berkas:** `D:\jurnal\conference\output\draft_conference_english.docx/.pdf` dan `draft_conference_indo.docx/.pdf`
**Status audit:** `VERIFIED — KONSISTEN DENGAN CANONICAL METRICS`; catatan kepatuhan penulis tetap `AUTHOR ACTION REQUIRED`.

## 1. Hash dan Ukuran Final

| Berkas | Ukuran | SHA-256 |
|---|---|---|
| `draft_conference_english.docx` | 268.868 B | `60ABE9D83C7D2AE792220E7F5E7868C890EAB9528D05B9C23A6875DA4E4B7020` |
| `draft_conference_english.pdf` | 366.648 B | `17CC441D3522F177F48AFC837B3AABC90DB45468466135E93FE0AEBD4829450A` |
| `draft_conference_indo.docx` | 265.031 B | `9A6A308B8F152D8C1BA43F1A4648903E703402CB95476212B89910A53B9A0B39` |
| `draft_conference_indo.pdf` | 363.192 B | `592B17080EA1C861464610ACD84585F9CAF6D83EEF702976AC440921B59A5042` |

Kedua paper tidak diubah pada finalisasi ini; hash di atas sama dengan hash paper final 30 Desember 2026.

## 2. Metadata dan Struktur

| Item | EN | ID | Status |
|---|---|---|---|
| Judul | *Multi-Tool Orchestration with Evidence-Based Validation and Advisory Random Forest for Web Security Testing* | *Orkestrasi Multi-Tool dengan Validasi Berbasis Bukti dan Random Forest Advisori untuk Pengujian Keamanan Website* | Sesuai |
| Penulis | Darrel Khayru Adityansah (corresponding); Rakhmad Maulidi; Dedi Agung Prabowo | idem | Sesuai builder; verifikasi penulis AUTHOR ACTION REQUIRED |
| Afiliasi | Informatics Engineering, Telkom University, Purwokerto Campus, Indonesia | Program Studi Teknik Informatika, Universitas Telkom, Kampus Purwokerto | Sesuai builder |
| Halaman PDF | 6 | 6 | Sesuai batas 6 halaman |
| Paragraf | 100 | 100 | Simetris |
| Tabel | 3 | 3 | Tabel I–III |
| Gambar | 3 | 3 | Fig. 1–3 / Gambar 1–3 |
| Referensi | 30 | 30 | Semua [1]–[30] tersitasi di badan; 0 referensi tak tersitasi; 0 sitasi di luar 1–30 |
| Template | IEEE A4 resmi `conference-template-a4.docx` | idem | Template tidak diubah |
| Halaman kosong | 0 | 0 | — |

## 3. Pemeriksaan Klaim terhadap Canonical Metrics

| Klaim | EN | ID | Status |
|---|---|---|---|
| Jumlah pengujian | 120 tests, one warning | 120 pengujian, 1 peringatan | VERIFIED (`_corvus_pytest_2026-12-30_final.log`) |
| Live v7 | 704.957 s; 44 findings; 135 logs; 11 tool_outputs keys | 704,957 dtk; 44 temuan; 135 log; 11 kunci tool_outputs | VERIFIED |
| Status validasi | All 44 findings remain INCONCLUSIVE | Seluruh 44 temuan INCONCLUSIVE | VERIFIED |
| Ringkasan terkoreksi | 0 validated, 24 manual review, 19 unvalidated, 1 validation_error | 0 tervalidasi, 24 manual review, 19 belum tervalidasi, 1 validation_error | VERIFIED |
| Ringkasan legacy | 44 total, 24 entries marked validated, …, superseded | 44 total, 24 tervalidasi, …, digantikan | Dikontekstualisasi sebagai legacy/superseded; bukan klaim aktif |
| Temuan High | COR-C6200D, INCONCLUSIVE, not a confirmed vulnerability | COR-C6200D, INCONCLUSIVE, bukan kerentanan terkonfirmasi | VERIFIED |
| RF | ADVISORY_ONLY; not an HTTP validator; `used_for_validation=false`; `ground_truth_for_http=false` | ADVISORY_ONLY; bukan validator HTTP | VERIFIED |
| Metrik model | DiverseVul 330,492 rows/14 features; 66,099 test rows; accuracy 58.66%, precision 7.22%, recall 52.39%, F1 12.69%, FPR 40.96%; baseline 94.27%; DS-05/92.80% withdrawn | angka sama (format desimal koma); DS-05/92,80% ditarik | VERIFIED sebagai **source-domain**; bukan metrik HTTP |
| Benchmark 100 temuan | historical synthetic CSV of unknown provenance; illustrative only; τ=0.70 → 62.00% to 10.26% explicitly not field/RF performance | CSV sintetis historis berprovenance tidak diketahui; ilustratif; 62,00% → 10,26% bukan kinerja lapangan/RF | VERIFIED sebagai ilustrasi historis |
| Metrik HTTP | NOT_AVAILABLE without human-labeled dataset | NOT_AVAILABLE tanpa dataset berlabel manusia | VERIFIED |
| OWASP mapping | AI-assisted, not independent validation | AI-assisted, bukan validasi independen | VERIFIED |
| Target | Tidak ada nama/domain target di paper (0 kemunculan `suarapipa`) | idem | VERIFIED |
| Nama venue | Tidak ada nama/domain venue target di paper (0 kemunculan `icsintexa`) | idem | VERIFIED |
| Tunnel exposure | Diungkap di Metodologi (pelanggaran prosedural 26 Des 2026) | idem | VERIFIED (sudah diungkap) |

## 4. Konsistensi EN–ID

- Jumlah paragraf, tabel, gambar, halaman, dan referensi identik (100/3/3/6/30).
- Judul, abstrak, kata kunci, struktur bagian (Introduction/Pendahuluan → Related Work/Tinjauan Pustaka → Research Methodology/Metodologi Penelitian → Results and Discussion/Hasil dan Pembahasan → Conclusion/Kesimpulan), dan lampiran ucapan terima kasih selaras.
- EN memakai “Loxs-compatible adapter”; ID memakai “adapter kompatibel-Loxs” (bukan mengklaim Loxs asli sebagai bagian platform).
- Semua angka di EN dan ID cocok (format desimal titik/koma sesuai bahasa).

## 5. Catatan dan AUTHOR ACTION REQUIRED

1. **Izin tertulis:** Paper EN/ID menyatakan “written authorization; the letter is held by the author and will be attached to the thesis appendix” (ID: “izin tertulis; surat izin dipegang penulis…”). Pernyataan ini berasal dari atestasi penulis; berkas surat izin tertulis **tidak ditemukan** di repositori untuk diverifikasi asisten (`docs/authorizations/USER_ATTESTATION_2026-12-26.md` mencatat izin lisan dan surat tertulis “masih dalam proses” pada 26 Des 2026). Penulis wajib menyediakan surat tertulis dan memastikan pernyataan paper akurat; bila surat tidak terbit, klaim “written authorization” harus direvisi sebelum submisi.
2. **Penulis/ORCID:** tidak ada ORCID di paper; metadata penulis dan persetujuan seluruh penulis belum terverifikasi (lihat `author-administrative-verification-2026-12-30.md`).
3. **Q12 Turnitin:** belum ada laporan similarity; paper tidak boleh diklaim lolos ≤30% sebelum ada hasil resmi.
4. **Q14:** paper belum memuat pernyataan prior publication TA; status `PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING`.
5. **PDF eXpress/EDAS:** belum dijalankan (`NOT_EXECUTED`).
6. **Gaya selera:** paper memuat beberapa istilah teknis internal (nama berkas/skrip) yang lazim untuk reproducibility; penulis dapat meninjau kepadatan gaya sebelum final, tanpa mengubah angka/klaim.

**Kesimpulan:** paper EN/ID konsisten dengan canonical metrics, batas halaman, jumlah referensi, dan tidak memuat klaim terlarang. Tidak ada perubahan berkas paper pada finalisasi ini.
