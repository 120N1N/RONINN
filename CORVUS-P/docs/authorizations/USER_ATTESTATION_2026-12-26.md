# Atestasi Izin Pengujian — suarapipa.com

Dibuat: 26 Desember 2026

## Pernyataan pengguna (atestasi)

Penulis menyatakan bahwa izin penggunaan/pengujian `suarapipa.com` telah
diberikan secara lisan oleh **staff dan manager PT Bakrie Pipe Industries**
pada saat penulis menjalani magang di perusahaan tersebut. Surat izin tertulis
dinyatakan masih dalam proses.

Atestasi ini **bukan** surat izin resmi dan tidak menggantikan surat tertulis.
Isinya adalah rekaman apa adanya dari pernyataan pengguna, agar status izin
tidak hilang tanpa jejak.

## Ruang lingkup yang dijalankan sejauh ini

Hanya baseline non-intrusif pada 26 Desember 2026:

- resolusi DNS,
- HTTP HEAD/GET halaman publik (homepage),
- header respons,
- sertifikat TLS,
- `robots.txt`.

Tidak ada SQLMap, Dalfox, FFuf, Nuclei, fuzzing parameter, atau eksploitasi
yang dijalankan terhadap situs produksi.

## Yang masih diperlukan sebelum pemindaian kerentanan

1. Nama dan jabatan pemberi izin (staff/manager) agar dapat dicantumkan.
2. Cakupan uji yang disetujui (mis. hanya XSS/SQLi pada parameter GET, atau
   recon saja).
3. Jendela waktu pengujian dan kontak penanggung jawab.
4. Surat izin tertulis (bila sudah terbit) untuk dilampirkan di
   `docs/authorizations/`.
