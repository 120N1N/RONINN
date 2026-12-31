# Phase 5 - Status Otorisasi Target dan Draft Permintaan Izin Tertulis (30 Desember 2026)

**Status:** `WRITTEN AUTHORIZATION NOT AVAILABLE - AUTHOR ACTION REQUIRED`
**Status terkait (klaim dokumen):** sudah dikoreksi terkontrol ke wording berbasis atestasi izin lisan penulis; surat izin tertulis belum tersedia/terverifikasi.

## 1. Bukti yang Tersedia di Repositori

| Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|
| Surat izin tertulis target | Ada, ditandatangani pemberi izin berwenang | Tidak ditemukan | `docs/authorizations/` hanya berisi `USER_ATTESTATION_2026-12-26.md` | `BLOCKED` |
| Atestasi penulis | Ada | Ada, atestasi izin lisan | `docs/authorizations/USER_ATTESTATION_2026-12-26.md` | `VERIFIED` (hanya sebagai atestasi lisan) |
| Ruang lingkup atestasi | Konsisten dengan scan yang dijalankan | Kontradiksi: atestasi menyatakan hanya baseline non-intrusif; `docs/TARGET_AUTHORIZATION.md` mencatat scan aktif `57a83320-32a6-4375-9338-8aad5a2a303c` 494.833 dtk 44 temuan dan live v7 lima scanner | Kedua dokumen | `BLOCKED` |
| Klaim izin tertulis di paper EN/ID | Didukung bukti | Tidak didukung; sudah dikoreksi ke izin lisan yang diatribusikan penulis | `content_en.py`, `content_id.py`; register revisi | `VERIFIED` (koreksi) |
| Klaim izin tertulis di TA | Didukung bukti | Tidak didukung; sudah dikoreksi | `_revise_ta_final_2026-12-30.py`; register revisi | `VERIFIED` (koreksi) |
| Klaim izin di Audit Report (Q9) | Sinkron dengan revisi | Baris bukti Q9 diperbarui | `build_audit_final_2026-12-30.py` | `VERIFIED` (koreksi) |

## 2. Kontradiksi yang Masih Terbuka

- `USER_ATTESTATION_2026-12-26.md` menyatakan izin lisan hanya untuk baseline non-intrusif.
- `docs/TARGET_AUTHORIZATION.md` mencatat scan aktif dan live v7 sudah dijalankan pada target yang sama (5 scanner; 44 temuan; 704,957 dtk pada v7).
- Satu-satunya bukti adalah atestasi lisan penulis yang ditulis sendiri; tidak ada surat tertulis, email persetujuan, atau kontak pemberi izin yang terverifikasi.
- Revisi terkontrol ini tidak menghapus fakta historis scan; dokumen sekarang menyatakan status izin secara jujur (izin lisan yang diatribusikan penulis; surat tertulis belum tersedia).

## 3. Revisi Terkontrol yang Sudah Diterapkan

Generator: `output/work_files/_revise_phase5_authorization_2026-12-30.py`
Register: `output/work_files/_phase5_controlled_revision_register_2026-12-30.json`
Backup: `output/work_files/pre_phase5_papers_backup_2026-12-30/` dan `output/work_files/pre_phase5_ta_reports_backup_2026-12-30/`

| Artefak | Perubahan | Ukuran lama -> baru | SHA-256 lama | SHA-256 baru |
|---|---|---|---|---|
| Paper EN DOCX | Abstract/izin: "written authorization" -> "author-attested oral permission (written letter unverified)"; paragraf izin: izin tertulis -> izin lisan + surat tertulis belum tersedia; metadata subject: hapus nama venue | 268.868 -> 268.946 B | `60ABE9D83C7D2AE792220E7F5E7868C890EAB9528D05B9C23A6875DA4E4B7020` | `1C7AA6986E814A54F5710DD4D30D858ED7A070853FC2505A7A403E957B6BC86B` |
| Paper EN PDF | Regenerasi Word COM; 6 halaman; metadata subject tanpa nama venue | 366.648 -> 366.975 B | `17CC441D3522F177F48AFC837B3AABC90DB45468466135E93FE0AEBD4829450A` | `84C355C6CF5E1B8FD781D958571A6F887333498CE611194D037D6FC6B91ED1EC` |
| Paper ID DOCX | Padanan Bahasa Indonesia dari koreksi yang sama; metadata subject tanpa nama venue | 265.031 -> 265.102 B | `9A6A308B8F152D8C1BA43F1A4648903E703402CB95476212B89910A53B9A0B39` | `D2DBC4E53B0A2A2242D8E3F1C8371BF08FC7934A90690B5C628062002C4A17C3` |
| Paper ID PDF | Regenerasi Word COM; 6 halaman | 363.192 -> 363.345 B | `592B17080EA1C861464610ACD84585F9CAF6D83EEF702976AC440921B59A5042` | `84425ED81F19C691B1B6FC51F66FFE08A05ED94613F16AC4B26FC87C97095244` |
| TA DOCX | 12 penggantian teks izin tertulis -> izin lisan (atestasi penulis); metadata title/keywords diselaraskan dengan judul TA terkoreksi (menghapus klaim "Random Forest untuk Reduksi False Positive") | 1.181.813 -> 1.180.981 B | `769252444F12D73C69BE78818E4F500D8543397ABDE62A1040EE698255E73CB1` | `821EE259D08C481CC198950DB11CCF525E1C483943E5E6FA7C052C3B7038F176` |
| TA PDF | Regenerasi Word COM + refresh TOC; 106 -> 107 halaman; 0 halaman kosong | 1.693.842 -> 1.695.415 B | `9EB6958C8611C2A1FB48C7D2D1B4968B56C1872716A472921656A2F2FFF166B9` | `E9B1D589EAAEA62D15D6C5552E0BFE87AF0C0304ADD4DFF0B0503A64CF0BA4B0` |
| Audit Report DOCX | Baris bukti Q9: klaim izin tertulis tidak terverifikasi; paper/TA dikoreksi terkontrol (Phase 5) | 47.899 -> 47.939 B | `48BD7FF97825E7517B23FA8A8DFABBB487DEB785EF93F36537286B3239EDC95E` | `223E6BD3ECB5BA9D5C7522A99F0ABE339A0A820A2877AF43739E52DE4DFE50D9` |
| Audit Report PDF | Regenerasi Word COM; 6 halaman | 390.213 -> 390.268 B | `5E1B1741269DD95084CECED79BA880C592F5A62387D7B404C3D972DEA8E8811B` | `93F619AF7D5E24133F5F2EBE95FC361DA604006F886A8A7F1D033DD3947F912C` |

Dampak klaim: klaim bahwa organisasi target "memberikan izin tertulis" dan bahwa "surat izin dipegang penulis dan akan dilampirkan" ditarik dari paper EN/ID dan TA; diganti dengan pernyataan faktual tentang atestasi izin lisan dan status surat tertulis yang belum diverifikasi. Daftar isi TA di-refresh; struktur TA 676 paragraf/34 tabel/16 inline shape tetap.

## 4. Draft Permintaan Izin Tertulis ke Organisasi Target (BELUM DIKIRIM)

**Status:** `AUTHOR ACTION REQUIRED - NOT SENT`. Penulis harus mengirim dari email resmi penulis, menyimpan bukti kirim/balasan, dan melampirkan surat tertulis pada lampiran TA.

**Subjek:** Permohonan konfirmasi tertulis izin penggunaan data pengujian keamanan untuk publikasi akademik

> Kepada Yth. [NAMA PEMBERI IZIN]
> [JABATAN]
> PT Bakrie Pipe Industries
>
> Dengan hormat,
>
> Saya, [NAMA PENULIS], mahasiswa Program Studi Teknik Informatika Universitas Telkom Kampus Purwokerto, sedang menyusun Tugas Akhir dan artikel konferensi mengenai orkestrasi alat pengujian keamanan web (CORVUS). Pada tanggal 26 Desember 2026, saya melaksanakan pengujian non-intrusif dan pemindaian kerentanan non-destruktif pada situs [DOMAIN TARGET] berdasarkan izin lisan yang saya peroleh dari staf dan manajer saat magang. Nilai saat ini tidak ada surat izin tertulis yang saya pegang.
>
> Sehubungan dengan itu, saya memohon konfirmasi tertulis mengenai:
> 1. Apakah Bapak/Ibu mengonfirmasi izin untuk pengujian non-intrusif dan pemindaian kerentanan non-destruktif yang telah dilakukan pada 26 Desember 2026 (ID scan: [SCAN ID])?
> 2. Apakah Bapak/Ibu mengizinkan hasil agregat yang telah dianonimkan (jumlah temuan per kategori/severity, statistik waktu, tanpa data sensitif atau kredensial) digunakan dalam Tugas Akhir dan artikel konferensi?
> 3. Apakah surat konfirmasi tertulis dapat diterbitkan (termasuk tanggal, nama, dan jabatan penandatangan) untuk dilampirkan pada lampiran Tugas Akhir?
> 4. Apakah terdapat batasan penggunaan data yang perlu kami patuhi?
>
> Kami tidak akan mempublikasikan data mentah, kredensial, atau bukti respons sensitif. Terima kasih atas perhatian Bapak/Ibu.
>
> Hormat saya,
> [NAMA PENULIS]
> [NIM]
> [EMAIL RESMI]
> [NOMOR TELEPON]

Catatan: nama pemberi izin, jabatan, tanggal, dan scan ID aktual harus diisi penulis dari data yang benar; jangan mengarang. Template surat formal juga tersedia di `docs/TARGET_AUTHORIZATION_TEMPLATE.md` (jangan menandai sudah ditandatangani sebelum ada bukti).

## 5. Tindakan Pemilik Proyek (`AUTHOR ACTION REQUIRED`)

1. Kirim permintaan izin tertulis di atas ke pihak target dan simpan bukti kirim/balasan.
2. Bila surat/email konfirmasi tertulis diperoleh: simpan di `docs/authorizations/`, perbarui `docs/TARGET_AUTHORIZATION.md`, dan catat perubahan klaim pada dokumen baru (jangan mengubah bukti historis).
3. Bila tidak diperoleh: pertahankan wording izin lisan di paper/TA dan siapkan pernyataan keterbatasan; jangan mengklaim izin tertulis.
4. Putuskan apakah data live v7 tetap dipakai di TA/paper jika izin tertulis tidak dapat diperoleh; keputusan dan alasannya harus terdokumentasi.
