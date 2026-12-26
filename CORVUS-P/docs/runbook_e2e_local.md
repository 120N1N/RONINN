# Runbook: Run CORVUS + Collect Authentic Run Evidence

Tanggal: 26 Desember 2026.

Tujuan: menjalankan stack CORVUS (Docker) terhadap **lab target lokal** yang
berizin, lalu mengumpulkan bukti run nyata (scan id, log, temuan, durasi,
`parameters.json`) tanpa memalsukan data dan tanpa menyerang pihak ketiga.

> **Etika & keamanan:** hanya scan target milik sendiri atau yang ada izin
> tertulis. Jangan memakai `tunnel` (Cloudflare) untuk lab ini. Jangan scan
> situs publik hanya untuk "mengisi log".

## Status lingkungan (26 Dec 2026, dicek nyata)

- Host Windows: Docker **tidak ada** di PATH; `nuclei`, `dalfox`, `ffuf`,
  `sqlmap`, `loxs` **tidak ada** di PATH.
- WSL Ubuntu: `docker` **29.10.2** + `docker compose` **v5.8.1** tersedia dan
  engine berjalan; `sqlmap` tersedia; `nuclei`, `dalfox`, `ffuf`, `loxs` belum.
- Image `api` (Dockerfile) memasang `subfinder`, `httpx`, `nuclei`, `katana`,
  `gau`, `ffuf`, `dalfox`, `sqlmap`, Playwright Chromium, dan (sejak 26 Dec)
  wordlist `/app/wordlists/common.txt` untuk fase FFuf.
- **Perbaikan SQLMap (26 Dec):** repo `sqlmapproject/sqlmap` hanya berisi
  `sqlmap.py`; orchestrator memanggil perintah `sqlmap`. Dockerfile kini
  membuat symlink `/usr/local/bin/sqlmap -> /opt/sqlmap/sqlmap.py` agar
  `shutil.which("sqlmap")` berhasil. Image harus di-build ulang setelah
  perubahan ini.
- **Mode scan:** mode `quick` melewati seluruh fase external tools. Fase 3
  (nuclei/dalfox/ffuf/sqlmap/loxs) hanya berjalan pada mode `core`/`deep`/`full`.
  `dalfox` dan `sqlmap` hanya dijalankan jika ada endpoint berparameter
  (`param_candidates`); `nuclei` selalu; `ffuf` butuh wordlist.
- **Loxs (26 Dec):** upstream `coffinxp/loxs` v2.1.0 adalah menu interaktif
  (prompt `input()`/`prompt_toolkit`) dan tidak punya flag `-u`, sedangkan
  orchestrator memanggil `loxs -u <url>`. Dockerfile kini memasang adapter
  CLI non-interaktif `scripts/loxs_cli.py` sebagai symlink
  `/usr/local/bin/loxs`. Adapter ini **bukan binary upstream Loxs**; ia
  menjalankan pengecekan payload sendiri (SQLi error signature, reflected XSS,
  open redirect, LFI signature) dan mencetak format `[VULN] ...` yang
  diparse `Parser.parse_loxs`. Jangan mengklaim "menjalankan upstream Loxs".
- **River provider opsional:** `river-client` (semua versi) mensyaratkan
  `numpy>=2.0.0`, bentrok dengan pin `numpy==1.26.4`/`scikit-learn==1.4.1.post1`.
  Karena itu `river-client` dipindah ke `requirements-river.txt`; kode provider
  mengimpor `river_client` secara lazy dan fallback ke provider lain.
- **Konsekuensi:** di dalam container (setelah rebuild), kelima tool fase 3
  (nuclei, dalfox, ffuf, sqlmap, dan `loxs` via adapter) tersedia di PATH.
  Fase katana di recon juga tersedia di image.

Jalankan pemeriksaan kapan saja:

```bash
python scripts/check_e2e_readiness.py --json-out readiness.json
```

## 1. Jalankan stack di WSL (tanpa tunnel)

Dari WSL Ubuntu:

```bash
cd /mnt/d/folsrc/RONINN/CORVUS-P

# Izinkan HANYA origin lab lokal (default kosong = blokir tetap aktif).
export CORVUS_ALLOWED_LAB_TARGETS="http://lab:8888,http://127.0.0.1:8888"

docker compose --profile lab up -d --build api db redis lab
```

Catatan:
- Service `web` (frontend) dan `tunnel` tidak ikut dinyalakan. Tambahkan `web`
  hanya jika perlu UI (`http://localhost`).
- `--build` pertama akan mengunduh image, Go tools, dan Chromium; butuh waktu
  dan koneksi internet.
- `.env` berisi kunci asli; jangan commit/ekspor isinya. Jika ingin mematikan
  panggilan LLM eksternal saat uji lab, kosongkan sementara
  `OPENROUTER_API_KEY`/`QWEN_API_KEY`/`GEMINI_API_KEY` di `.env` (atau pakai
  salinan env tanpa kunci) — AI-BRAIN akan memakai fallback heuristik dan itu
  harus dicatat jujur.

Migrasi database:

```bash
docker compose exec api alembic upgrade head || docker compose exec api python migrate.py
curl -s http://127.0.0.1:8000/api/health
```

`tools` di health bisa `partial` jika `nuclei` belum siap; cek log api.

## 2. Uji lab target

`lab` adalah server sengaja rentan (`scripts/local_lab_server.py`), hanya
bind ke jaringan privat compose dan publish ke `127.0.0.1:8888`.
Dari WSL/host: `http://127.0.0.1:8888`; dari container api: `http://lab:8888`.

Verifikasi cepat:

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8888/
curl -s "http://127.0.0.1:8888/search?q=hello"
```

Endpoint lab: `/`, `/search?q=`, `/redirect?url=`, `/item?id=`, `/admin`,
`/robots.txt` (sengaja rentan: missing headers, reflected XSS, open redirect,
SQLi, cookie tanpa flag, path terbuka, tanpa rate limit).

Uji manual apa yang seharusnya terdeteksi (sebelum lewat CORVUS):

```bash
# Reflected XSS: nilai q muncul mentah di HTML
curl -s "http://127.0.0.1:8888/search?q=%3Cscript%3Ealert(1)%3C/script%3E"

# Open redirect: 302 dengan Location sesuai input
curl -s -o /dev/null -D - "http://127.0.0.1:8888/redirect?url=http://example.test/" | grep -i '^location'

# SQLi error-based: id=1' memicu pesan SQL error (HTTP 500)
curl -s -i "http://127.0.0.1:8888/item?id=1%27" | head -20

# LFI: tidak ada endpoint LFI di lab ini (tidak boleh muncul temuan LFI)
curl -s -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8888/admin"
```

Uji adapter Loxs langsung (di host/WSL, butuh Python 3; tanpa dependensi
eksternal):

```bash
python3 scripts/loxs_cli.py -u http://127.0.0.1:8888 --timeout 30
# diharapkan: [VULN] XSS /search?q=..., [VULN] Open Redirect /redirect?url=...,
#             [VULN] SQL Injection /item?id=... dan summary findings=3
```

Batas adapter: hanya mengecek parameter yang ditemukan dari link/form halaman
base (satu level), memakai payload error-based/reflection, dan tidak
menggantikan scanner penuh. LFI tidak akan terdeteksi di lab karena lab tidak
punya endpoint LFI.

**SSRF guard:** `/api/scan` tetap memblokir localhost/private IP secara
default. Origin yang benar-benar sama dengan isi `CORVUS_ALLOWED_LAB_TARGETS`
(scheme+host+port) diizinkan; metadata/link-local (`169.254.169.254`) selalu
ditolak. Jangan isi env ini dengan target publik.

## 3. Buat akun, login, dan mulai scan

Rate limit API: 2 scan/menit, kuota harian per user, cooldown 60 detik.

```bash
BASE=http://127.0.0.1:8000/api
USER=labuser_$(date +%s)
curl -s -X POST "$BASE/auth/register" -H "Content-Type: application/json" \
  -d "{\"username\":\"$USER\",\"email\":\"$USER@example.test\",\"password\":\"TestPassw0rd!\"}"
TOKEN=$(curl -s -X POST "$BASE/auth/login" -H "Content-Type: application/json" \
  -d "{\"username\":\"$USER\",\"password\":\"TestPassw0rd!\"}" | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
SCAN_ID=$(curl -s -X POST "$BASE/scan" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"target":"http://lab:8888","mode":"core"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
echo "SCAN_ID=$SCAN_ID"
```

Polling sampai selesai (status `COMPLETED`/`FAILED`):

```bash
watch -n 2 "curl -s $BASE/scan/$SCAN_ID -H 'Authorization: Bearer $TOKEN' | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d[\"status\"],d[\"progress\"],d[\"current_step\"])'"
```

Gunakan `"mode":"quick"` untuk smoke test cepat (tanpa scanner eksternal),
`"core"`/`"deep"`/`"full"` untuk fase tool eksternal (jika binary tersedia di
image).

## 4. Kumpulkan bukti (read-only)

Di dalam container api (DB PostgreSQL sudah terkonfigurasi):

```bash
docker compose exec api python scripts/collect_scan_evidence.py --scan-id "$SCAN_ID" --out /app/evidence
docker compose cp api:/app/evidence ./evidence
```

Atau di host Windows dengan SQLite (contoh DB lama):

```powershell
python scripts/collect_scan_evidence.py --sqlite ..\CORVUSTEST\corvus_red.db --limit 1 --out evidence
```

Isi bundel: `scan.json`, `findings.json`, `logs.txt`, `tools_output/` (jika
ada), dan `manifest.json` berisi SHA-256 setiap file serta ringkasan scan
(status, target, mode, `duration_seconds`, jumlah temuan/log). Collector tidak
pernah menulis ke DB atau `tools_output`.

Simpan juga log container: `docker compose logs api > api_run.log`.

## 5. Hentikan stack

```bash
docker compose --profile lab down
# hapus volume DB hanya jika memang ingin reset total (berhati-hati):
# docker compose down -v
```

## 6. Batas kejujuran pelaporan

- Run lab ini adalah **local lab evidence**, bukan data lapangan dari situs
  publik.
- Satu/dua run tidak cukup menggantikan statistik durasi di TA/paper; angka
  lama tetap belum terverifikasi sampai ada log nyata yang setara.
- Fase `loxs` dijalankan oleh adapter non-interaktif (`scripts/loxs_cli.py`),
  bukan binary upstream `coffinxp/loxs`; tulis dengan eksplisit
  "Loxs-compatible adapter" di laporan dan jangan mengklaim temuan/versi Loxs
  upstream.
- Jangan pernah mengubah `docs/100_sampel_verifikasi_manual_bab4.csv` atau
  menganggap benchmark v2 sintetis sebagai data lapangan.
