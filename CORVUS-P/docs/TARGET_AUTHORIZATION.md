# Otorisasi Target Eksternal — CORVUS

Berkas ini adalah **gerbang** sebelum pemindaian target eksternal dijalankan.
Skrip pemindaian live menolak berjalan bila baris wajib tidak lengkap atau
berkas bukti tidak ditemukan.

## Status

IZIN DINYATAKAN PENULIS (LISAN) — surat tertulis masih dalam proses.

- Pemberi izin menurut penulis: **staff dan manager PT Bakrie Pipe Industries**,
  diperoleh saat penulis menjalani magang. Nama/jabatan belum dicantumkan.
- Atestasi: `docs/authorizations/USER_ATTESTATION_2026-12-26.md`.
- Baseline non-intrusif sudah dijalankan 26 Des 2026
  (`output/work_files/_corvus_live_suarapipa_baseline_2026-12-26.log`).
- Pemindaian kerentanan aktif **sudah** dijalankan sekali: normal mode, 26 Des 2026 09:41Z, scan 57a83320-32a6-4375-9338-8aad5a2a303c, 494,833 dtk, 44 temuan level scanner (Nuclei 0 match; SQLMap 0 terkonfirmasi pada 3 endpoint GET; Dalfox timeout pada 2 endpoint; FFuf 31 match mayoritas 403/301 dan duplikat soft-404; adapter Loxs 2 indikasi SQLi pada email/password yang belum terkonfirmasi). Tidak ada kerentanan yang diklaim terkonfirmasi dari scan ini.

## Data izin (diisi sesuai atestasi pengguna)

```
TARGET: https://suarapipa.com
AUTHORIZED_BY: Staff dan Manager PT Bakrie Pipe Industries (nama belum dicantumkan)
AUTHORIZATION_DATE: 2026-12-26
SCOPE: pemindaian kerentanan aktif non-destruktif pada https://suarapipa.com (Nuclei, Dalfox payload terbatas, FFuf, SQLMap level 1/risk 1, adapter kompatibel-Loxs, probe DOM Playwright) atas instruksi penulis 26 Des 2026
WINDOW: 2026-12-26 (baseline + scan live); hentikan bila target melambat/error
CONTACT: Darrel Khayru Adityansah (penulis)
EVIDENCE_FILE: docs/authorizations/USER_ATTESTATION_2026-12-26.md
```

## Ketentuan yang tetap berlaku

- Uji hanya pada jam yang disetujui; hentikan bila target melambat/error.
- Tidak ada eksploitasi data, upload webshell, atau DoS.
- Tidak memakai tunnel atau mengekspos lab.
- Semua bukti disimpan di `output/work_files/` dan dilaporkan apa adanya;
  temuan yang tidak terkonfirmasi tidak diklaim sebagai kerentanan.
- Baseline non-intrusif bukan bukti kerentanan; ketiadaan header keamanan
  dicatat sebagai observasi konfigurasi, bukan eksploitasi.

## Cara memperbarui ke izin tertulis penuh

Setelah surat terbit:

1. Simpan PDF surat di `docs/authorizations/`.
2. Perbarui `AUTHORIZED_BY` dengan nama dan jabatan, `SCOPE` dengan daftar uji
   yang disetujui, dan `WINDOW` dengan tanggal/jam.
3. Ubah `EVIDENCE_FILE` ke berkas surat tersebut.
4. Jalankan `output/work_files/_corvus_live_suarapipa.sh` dengan `MODE=quick`
   (paling ringan) atau mode lain hanya bila disetujui.
