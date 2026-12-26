# Code Review Corvus-P (Audit Menyeluruh)

Tanggal: 2026-12-20
Cakupan: seluruh `D:\folsrc\RONINN\CORVUS-P` (backend FastAPI, frontend React, Docker/nginx, migrations, tests, CI, docs).

## Ringkasan Eksekutif

Arsitektur dan fiturnya sudah ambisius (orchestrator multi-tool, AI-BRAIN, RF classifier, realtime WS, Docker),
tetapi ada **beberapa blocker serius**: aplikasi tidak bisa start dengan `.env` yang ada, migrasi Alembic kosong,
kredensial asli bocor di `.env`, fitur per-user API key masih mock, dan ada data "palsu" (random) yang
mengalir ke classifier dan metrik evaluasi. Skor kesiapan produksi: **belum siap** (perlu perbaikan P0 dulu).

---

## P0 - Blocker (harus diperbaiki sebelum jalan/dinilai)

### 1. Backend gagal start dengan `.env` yang ada
- `backend/config.py:70-71` menolak `JWT_SECRET` yang mengandung `supersecret`.
- `.env` berisi `JWT_SECRET=supersecretkeychangeinproduction123` -> `ValueError` saat import.
- Bukti: `python -c "from backend.config import settings"` -> `ValueError: FATAL ERROR: JWT_SECRET MUST be set ...`.
- Revisi: generate secret baru (`python -c "import secrets; print(secrets.token_urlsafe(48))"`), jangan pakai kata `supersecret`.

### 2. Rahasia asli tersimpan di `.env` (dan `.env` ada di folder proyek)
- `.env` berisi `ENCRYPTION_KEY`, `CLOUDFLARE_TUNNEL_TOKEN`, `QWEN_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`.
- `.gitignore` sudah mengabaikan `.env`, tetapi folder ini bukan repo git sehingga tidak ada jaminan histori bersih;
  jika file pernah di-commit/zip/dibagikan, semua key harus dianggap bocor.
- Revisi: **rotate semua key & token**, buat `.env.example` (tanpa nilai), tambahkan secret scanning (gitleaks) di CI.

### 3. `.env.example` tidak ada, padahal `setup.sh` menyalinnya
- `setup.sh:9-12`: `cp .env.example .env` -> gagal karena file tidak ada.
- README juga menyuruh `bash setup.sh` dan `docker-compose exec api alembic upgrade head`.
- Revisi: buat `.env.example` lengkap; perbaiki `setup.sh` agar fallback jika `.env` belum ada.

### 4. Migrasi Alembic kosong / rusak
- `backend/migrations/versions/b0fd2c803c7a_...py`: `upgrade()` dan `downgrade()` hanya `pass`.
- Migrasi pertama (`01d20baa4095`) hanya membuat `llm_api_keys`, `preprocessed_datasets`, `trained_models`;
  **tidak membuat** `users`, `scans`, `vulnerability_fingerprints`, `deep_validate_logs`, dan tidak punya kolom `model`
  di `llm_api_keys` (padahal `backend/db/models.py:54` punya `model`).
- `backend/app.py:19-20`: `create_all` di-skip saat `APP_ENV=production` -> DB produksi kosong -> error "relation does not exist".
- Revisi: buat baseline migration lengkap (autogenerate dari models), satu head, uji `alembic upgrade head` di DB kosong.

### 5. Fitur "Per-User API Keys" masih mock
- `backend/api/llm.py:119-130`: `/llm/keys` dan `/llm/status` mengembalikan list statis (mock), tidak membaca tabel `llm_api_keys`.
- `backend/core/llm_providers.py` selalu memakai API key global dari env, bukan key milik user.
- README mengklaim "Per-User API Key management" -> tidak sesuai implementasi.
- Revisi: implementasikan CRUD `LLMApiKey` (enkripsi sudah ada di `backend/utils/encryption.py`), pilih key user saat `call_llm`,
  atau turunkan klaim di README.

### 6. Data "palsu" (random) mengalir ke classifier & metrik
- `backend/utils/caido_profiler.py:69-146` (`HeuristicProfiler`) mengarang fitur traffic dengan `random.randint`
  (response size, param count, status code). Ini dipakai saat `caido-cli` tidak ada.
- `backend/utils/caido-cli.exe` (211 MB, Windows) **dikecualikan** oleh `.dockerignore` (`*.exe`), sehingga di Docker
  profiler selalu fallback ke data random -> fitur RF tidak mencerminkan traffic nyata.
- `backend/core/evaluation.py:7-49`: `measure_scan_overhead` dan `compare_false_positive_rates` mengembalikan
  angka hardcoded/random (FPR 45% -> 18% -> 5%). Jangan dipakai sebagai klaim hasil penelitian.
- `backend/core/mutator.py:93-100`: skor evaluasi rule baru = `random.uniform(0.5, 4.5)`.
- Revisi: ganti fallback menjadi pengukuran HTTP nyata atau tandai `source="heuristic"` dan jangan dipakai untuk klaim
  metrik; hapus/perbaiki `evaluation.py` & `mutator.py` agar memakai hasil benchmark nyata.

---

## P1 - Keamanan & Stabilitas Penting

### 7. SSRF validation bisa dilewati / inkonsisten
- `backend/api/llm.py:413-420`: cek IP manual hanya `10.`, `192.168.`, `127.`, `169.254.` (tidak blokir `172.16-31.`, `::1`, `0.0.0.0`, DNS rebinding);
  `except Exception: pass` lalu cek `isinstance` tetap jalan, tapi `socket.gethostbyname` gagal -> dilewati.
- `backend/utils/html_fetcher.py:53`: `allow_redirects=True` + `verify=False`, redirect ke IP internal tidak dicek ulang;
  `is_private_ip` hanya cek `fe8` (bukan `fe80`/`fc00` lengkap).
- Revisi: pakai satu validator terpusat (`SecurityValidator`), resolve semua hasil DNS (`getaddrinfo`), cek IP di setiap
  redirect (`allow_redirects=False` + loop manual), aktifkan TLS verification.

### 8. Rate limit & aturan config tidak dipakai
- `backend/config.py`: `RATE_LIMIT_PER_USER_DAY`, `COOLDOWN_BETWEEN_SCANS_SEC`, `TERMS_OF_USE_ENFORCED`,
  `QUEUE_LIMIT`, `SCAN_TIMEOUT`, `MAX_URL`, `MAX_DEPTH`, `EXCLUDE_PATHS` tidak pernah direferensikan di kode.
- `/api/scan` (`routes.py:189-197`) hanya `@limiter.limit("2/minute")`; tidak ada cek kuota harian/cooldown/queue.
- Revisi: enforce di endpoint scan (hitung scan user hari ini, cek scan aktif, cooldown), atau hapus setting mati.

### 9. Scan berjalan di BackgroundTasks API, bukan Celery
- `backend/api/routes.py:196`: `background_tasks.add_task(orchestrator.run_scan, ...)`.
- Celery worker + `run_orchestrator_task` (`backend/queue/tasks.py`) ada tapi tidak dipakai di routes;
  `services/scan_service.py` (cache, validasi target, enqueue) juga tidak dipakai.
- Dampak: scan panjang membebani proses API, hilang saat restart, tidak ada batas konkurensi nyata.
- Revisi: route memanggil `scan_service` (validasi target, cache, enqueue Celery) atau thread pool dengan semaphore
  `MAX_CONCURRENT_SCAN`; simpan status gagal jika worker mati.

### 10. Redis lazy client tidak pernah gagal saat dibuat
- `routes.py:42-45`, `auth.py:30-33`, `llm.py:17-20`: `redis.Redis.from_url(...)` tidak melakukan koneksi, jadi `try/except`
  tidak berguna. Jika Redis mati: `auth.get_current_user` -> `redis_client.get()` melempar `ConnectionError` -> semua
  request terautentikasi 500; `logout` juga 500.
- Revisi: bungkus setiap pemanggilan Redis dengan try/except (fail-open untuk blacklist/cache), atau ping saat startup
  dan set `redis_client=None` bila gagal.

### 11. Otorisasi WebSocket lemah
- `backend/api/websocket.py:90-97`: `/ws/progress/{scan_id}` tanpa autentikasi.
- `websocket.py:99-135`: `/ws/scans/{scan_id}/log` hanya cek JWT valid, **tidak cek kepemilikan scan** -> user login mana pun
  bisa membaca log scan user lain jika tahu `scan_id`.
- Broadcast log terduplikasi: `broadcast_scan_log_sync` mengirim via loop lokal **dan** publish Redis yang dibaca task
  yang sama -> baris log bisa muncul dobel.
- Revisi: validasi JWT di WS progress, cek `scan.user_id == user`, pilih satu jalur broadcast (Redis saja atau lokal saja).

### 12. Auth & akun
- `routes.py:18-34`: registrasi tidak cek email duplikat -> `IntegrityError` 500; validasi email hanya `str`.
- `routes.py:133-154`: update profil bisa ganti password **tanpa password lama** dan tanpa cek minimal 8 karakter
  (berbeda dengan register); juga tidak ada rate limit.
- `routes.py:51-55`: rate limit login percaya penuh header `X-Forwarded-For` dari client; port API 8000 diekspos langsung
  di `docker-compose.yml`, jadi penyerang bisa spoof header untuk bypass lockout.
- Token disimpan di `localStorage` (`LoginPage.jsx:27`, dll) padahal backend sudah set cookie HttpOnly -> dua mekanisme,
  dan localStorage rentan XSS. Pilih salah satu (cookie HttpOnly + CSRF token, atau Bearer murni).
- Revisi: cek email unik + tangani IntegrityError, wajibkan password lama + validasi panjang, ambil IP dari `request.client.host`
  (atau hanya percaya proxy tepercaya), jangan publish port api/db/redis ke host publik.

### 13. Upload & file
- `routes.py:156-186`: upload avatar hanya cek ekstensi, tanpa batas ukuran/MIME sniffing.
- `routes.py:182`: `settings.API_BASE_URL.rstrip('/api')` salah secara semantik (rstrip menghapus set karakter `/api`,
  akan merusak hostname yang berakhiran a/p/i, mis. `https://panama.com` -> `https://panam`). Pakai `removesuffix('/api')`
  atau `urljoin`.
- `nginx/corvus.conf:4`: `client_max_body_size 5000M` terlalu besar; tidak ada security header (CSP, X-Frame-Options, HSTS).
- Revisi: batasi ukuran upload (mis. 2 MB) + cek magic bytes, perbaiki URL, set body size wajar & header keamanan.

### 14. `Executor.run` tidak menegakkan timeout jika `scan_id=None`
- `backend/utils/executor.py:78-106`: polling timeout & cancel hanya di dalam `if scan_id:`. Tanpa `scan_id`, proses bisa
  menggantung selamanya; `preexec_fn=os.setsid` tidak kompatibel dengan thread (dipanggil dari BackgroundTasks).
- Revisi: selalu jalankan loop polling (timeout wajib), gunakan `start_new_session=True` di POSIX.

---

## P2 - Kualitas, Testing, CI, Docs, Frontend

### 15. Testing & CI
- Hanya 6 test (`tests/test_auth.py`, `tests/test_security.py`), tidak ada test API/orchestrator/DB.
- `.github/workflows/ci.yml`: tidak menyetel `JWT_SECRET`, sedangkan `.env` tidak ada di CI -> `backend.config` raise
  `ValueError` -> pytest gagal di CI. Juga `docker-compose build` tanpa `.env` (env_file wajib) akan gagal; gunakan `docker compose` (v2).
- `test_security.py` bergantung DNS internet (flaky di runner).
- Revisi: set env di CI (`JWT_SECRET`, `DATABASE_URL=sqlite:///:memory:`), mock DNS, tambah `pytest.ini`, test endpoint
  auth/scan/ownership WS, build frontend di CI.

### 16. Frontend
- `frontend/package.json`: script `lint` ada tetapi `eslint` tidak ada di devDependencies dan tidak ada config eslint ->
  `npm run lint` gagal (`'eslint' is not recognized`). Build produksi sukses (vite build OK).
- File raksasa: `ReportsPage.jsx` (1037 baris), `Models.jsx` (1130), `Dashboard.jsx` (715) -> pecah jadi komponen/hook.
- `fetch` + token diulang di setiap file -> buat API client terpusat (axios instance + interceptor 401).
- Tidak ada route guard; halaman bisa dibuka tanpa login lalu request gagal.
- Revisi: tambah eslint + config, ekstrak `src/lib/api.js`, pecah komponen, tambah ProtectedRoute.

### 17. Docs tidak sinkron
- `mkdocs.yml` nav mereferensikan file yang tidak ada: `docs/user-guide/scan.md`, `docs/user-guide/reports.md`,
  `docs/developer-guide/api-integration.md`, `docs/reference/vulnerabilities.md`, `docs/reference/tools.md` -> `mkdocs build` gagal.
- README: `setup.sh` menyebut frontend `http://localhost:5173` padahal Docker publish port 80; perintah `docker-compose`
  vs `docker compose` campur; klaim "Per-User API Keys" belum benar.
- Revisi: buat file docs yang hilang atau hapus dari nav, samakan instruksi port/perintah.

### 18. Kebersihan repo & dependensi
- `backend/utils/caido-cli.exe` 211 MB ada di folder proyek (di-ignore git & docker, tapi membengkak); `backend/corvus_v3.db`,
  `__pycache__`, `.pytest_cache` ikut tersimpan; `datasets/` 6.6 GB, `AI-BRAIN/` termasuk `__MACOSX`.
- `requirements.txt` banyak versi tidak dipin (pandas, numpy, scikit-learn, bcrypt, passlib, reportlab, playwright, dll) ->
  build tidak reproducible; `passlib[bcrypt]` + `bcrypt` terpisah tidak dipakai konsisten (auth.py pakai bcrypt langsung).
- `seed_admin.py:26` selalu set password admin ke `admin123` setiap dijalankan; `check_db.py` hardcode `admin123`.
- Revisi: pin versi (`pip freeze` / pip-tools), hapus file besar dari repo (pakai rilis terpisah/unduh saat build),
  jadikan password admin dari env dan wajib ganti saat pertama login.

### 19. Hal kecil lain
- `backend/app.py`: memakai `@app.on_event("startup")` (deprecated) dua kali; migrasi manual `ALTER TABLE` di import time;
  hardcode link `http://localhost:3000/` di halaman 404.
- `routes.py:124`: `delete_cookie` tanpa path (default path dari set_cookie juga tidak diset eksplisit) -> set `path="/"` di kedua tempat.
- `websocket.py:100`: token di query string (bisa tercatat di log proxy); lebih baik kirim lewat subprotocol/header.
- `llm_providers.py:133`: API key Gemini di query string URL (`?key=`) -> bisa muncul di log; kirim lewat header `x-goog-api-key`.
- `orchestrator.py` banyak `verify=False`, `time.sleep`, `except Exception` luas; pertimbangkan logging terstruktur.

---

## Status Revisi (2026-12-20)

Sudah dikerjakan di kode:
- P0 #1/#3: `.env` JWT_SECRET di-generate ulang, `.env.example` dibuat, `setup.sh` auto-generate secret & port frontend benar.
- P0 #2: `.gitignore` sudah abaikan `.env`; **rotasi key/token asli tetap harus dilakukan manual oleh pemilik akun** (ENCRYPTION_KEY, CLOUDFLARE_TUNNEL_TOKEN, QWEN/GEMINI/OPENROUTER key). CI ditambah gitleaks.
- P0 #4: migrasi Alembic baseline dilengkapi (`users`, `scans`, `vulnerability_fingerprints`, `llm_api_keys.model`, `deep_validate_logs`) + migrasi baru `user_api_configs` & `mcp_server_configs`.
- P0 #5: fitur baru generic per-user API (URL/header/API key/model/response path/body template) + Burp Suite MCP server client & UI; `/llm/keys` & `/llm/status` tidak lagi mock.
- P0 #6: `caido_profiler` tidak lagi mengarang data random (`source="heuristic"`), `evaluation.py` & `mutator.py` hanya memakai pengukuran/benchmark nyata.
- P1 #7-#14: SSRF terpusat + redirect divalidasi ulang + TLS verify; kuota harian/cooldown/queue; scan via bounded thread pool/queue; Redis fail-open; WS auth + ownership check; validasi register/profil/upload (magic bytes, 2 MB); `removesuffix('/api')`; timeout executor selalu aktif; port compose di-bind ke `127.0.0.1`; nginx security header + `client_max_body_size 10M`.
- P2 #15-#19: `pytest.ini`, test integrasi baru (mock DNS, custom_api, mcp_client), CI frontend build + gitleaks + env, eslint config + devDeps, docs yang hilang dibuat, mkdocs nav disinkronkan, requirements dipin, `seed_admin` tidak reset password ke `admin123`, Gemini API key lewat header, link 404 diperbaiki.

Catatan verifikasi: `npm run build` sukses; semua file Python yang diubah lolos `py_compile`. Test pytest belum bisa dijalankan di mesin lokal karena dependency (`cryptography`, dll) belum terpasang.

## Prioritas Revisi (urutan kerja)

1. Rotasi semua secret, perbaiki `.env` & buat `.env.example` (P0 #1, #2, #3).
2. Perbaiki Alembic baseline + uji `alembic upgrade head` di DB kosong (P0 #4).
3. Implementasi atau koreksi klaim per-user API key (P0 #5).
4. Hapus data random dari pipeline classifier/evaluasi; perbaiki fallback profiler (P0 #6).
5. Perbaiki SSRF terpusat, rate limit/kuota, pindahkan scan ke Celery/queue, hardening Redis & WS (P1 #7-#11).
6. Rapikan auth, upload, nginx, executor (P1 #12-#14).
7. CI + test + eslint + pecah frontend + docs + pin dependencies (P2 #15-#19).
