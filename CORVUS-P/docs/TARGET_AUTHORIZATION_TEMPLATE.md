# Templat Otorisasi Target Eksternal

Salin blok berikut ke `docs/TARGET_AUTHORIZATION.md` (menggantikan isi status),
isi setiap nilai, lalu simpan surat izin asli di `docs/authorizations/`.
Skrip `_corvus_live_suarapipa.sh` akan menolak berjalan bila salah satu baris
tidak ada atau berkas bukti tidak ditemukan.

```
TARGET: https://suarapipa.com
AUTHORIZED_BY: 
AUTHORIZATION_DATE: 
SCOPE: 
WINDOW: 
CONTACT: 
EVIDENCE_FILE: docs/authorizations/
```

Catatan:

- `AUTHORIZED_BY` harus menyebut nama dan jabatan pemberi izin dari pihak
  pemilik target (bukan operator alat uji).
- `SCOPE` membatasi jenis pengujian; bila hanya recon pasif yang diizinkan,
  jangan menjalankan SQLMap/Dalfox/FFuf.
- `EVIDENCE_FILE` harus menunjuk berkas nyata (PDF/scan surat) di repositori.
