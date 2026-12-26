#!/usr/bin/env bash
# ============================================================
# Corvus one-command setup & run script.
# Usage:  bash setup.sh
# Does everything: prepares .env (auto-generates secrets), builds,
# starts containers, waits for DB/API, runs migrations, seeds admin.
# Safe to re-run (idempotent).
# ============================================================
set -euo pipefail

cd "$(dirname "$0")"

log()  { printf '\n\033[1;31m[Corvus]\033[0m %s\n' "$*"; }
fail() { printf '\n\033[1;31m[ERROR]\033[0m %s\n' "$*" >&2; exit 1; }

# ------------------------------------------------------------
# 0. Pre-flight checks
# ------------------------------------------------------------
command -v docker >/dev/null 2>&1 || fail "Docker tidak ditemukan. Install Docker Desktop / docker.io terlebih dahulu."
docker info >/dev/null 2>&1 || fail "Docker daemon tidak berjalan. Nyalakan Docker terlebih dahulu."
if docker compose version >/dev/null 2>&1; then
    DC=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
    DC=(docker-compose)
else
    fail "Docker Compose tidak ditemukan (butuh 'docker compose' v2)."
fi

# ------------------------------------------------------------
# 1. Prepare .env (create if missing, generate strong secrets)
# ------------------------------------------------------------
if [ ! -f .env ]; then
    [ -f .env.example ] || fail ".env.example tidak ditemukan."
    cp .env.example .env
    log "Membuat .env baru dari .env.example..."

    python3 - <<'PY'
import pathlib, secrets

p = pathlib.Path(".env")
txt = p.read_text(encoding="utf-8")

def set_value(text, key, value):
    import re
    pattern = re.compile(rf"^{re.escape(key)}=.*$", re.M)
    if pattern.search(text):
        return pattern.sub(f"{key}={value}", text, count=1)
    return text.rstrip("\n") + f"\n{key}={value}\n"

# JWT secret
txt = set_value(txt, "JWT_SECRET", secrets.token_urlsafe(48))

# Encryption key (Fernet if cryptography is available, otherwise urlsafe token)
try:
    from cryptography.fernet import Fernet
    enc_key = Fernet.generate_key().decode()
except Exception:
    enc_key = secrets.token_urlsafe(32)
txt = set_value(txt, "ENCRYPTION_KEY", enc_key)

# Database password
txt = set_value(txt, "POSTGRES_PASSWORD", secrets.token_urlsafe(24))

p.write_text(txt, encoding="utf-8")
print("  - JWT_SECRET, ENCRYPTION_KEY, POSTGRES_PASSWORD digenerate otomatis.")
PY
else
    log ".env sudah ada — memeriksa secret..."
    # Fix weak/placeholder JWT secret or missing encryption key in-place.
    if grep -qE '^JWT_SECRET=(supersecret|change-me|$)' .env; then
        NEW_JWT="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
        sed -i.bak "s|^JWT_SECRET=.*|JWT_SECRET=${NEW_JWT}|" .env
        log "JWT_SECRET lemah/placeholder terdeteksi -> diganti dengan secret acak baru."
    fi
    if grep -qE '^ENCRYPTION_KEY=$' .env; then
        NEW_ENC="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
        sed -i.bak "s|^ENCRYPTION_KEY=.*|ENCRYPTION_KEY=${NEW_ENC}|" .env
        log "ENCRYPTION_KEY kosong -> digenerate otomatis."
    fi
fi

# Read DB user/name from .env (defaults must match docker-compose.yml)
env_get() {
    local key="$1" default="$2"
    local val
    val="$(grep -E "^${key}=" .env | tail -n1 | cut -d= -f2- || true)"
    printf '%s' "${val:-$default}"
}
PG_USER="$(env_get POSTGRES_USER corvususer)"
PG_DB="$(env_get POSTGRES_DB corvus)"

# ------------------------------------------------------------
# Burp Suite MCP auto-start helpers (hybrid: Burp on host + Corvus in Docker/WSL)
# ------------------------------------------------------------
BURP_MCP_PORT="$(env_get BURP_MCP_PORT 9876)"
BURP_MCP_AUTOSTART="$(env_get BURP_MCP_AUTOSTART true)"
BURP_MCP_NAME="$(env_get BURP_MCP_NAME 'Burp Suite MCP')"
BURP_WAIT_SECONDS="${BURP_WAIT_SECONDS:-60}"

IS_WSL=0
if grep -qiE 'microsoft|wsl' /proc/version 2>/dev/null || command -v cmd.exe >/dev/null 2>&1; then
    IS_WSL=1
fi

# IP host Windows dilihat dari WSL (default gateway)
WIN_HOST=""
if [ "$IS_WSL" -eq 1 ]; then
    WIN_HOST="$(ip route show default 2>/dev/null | awk '{print $3}' | head -n1 || true)"
fi
[ -z "$WIN_HOST" ] && WIN_HOST="127.0.0.1"

port_open() {
    local host="$1" port="$2"
    python3 - "$host" "$port" <<'PY' >/dev/null 2>&1
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(1.0)
try:
    s.connect((sys.argv[1], int(sys.argv[2])))
    sys.exit(0)
except Exception:
    sys.exit(1)
finally:
    s.close()
PY
}

start_burp_host() {
    [ "$BURP_MCP_AUTOSTART" = "true" ] || { log "BURP_MCP_AUTOSTART=false — skip auto-start Burp."; return 0; }

    log "Mengecek status Burp Suite MCP di ${WIN_HOST}:${BURP_MCP_PORT}..."
    if port_open "$WIN_HOST" "$BURP_MCP_PORT"; then
        log "Burp Suite MCP sudah aktif di ${WIN_HOST}:${BURP_MCP_PORT}."
        return 0
    fi

    # Optional explicit override: BURP_EXE=/path/to/BurpSuitePro (Linux) or Windows exe path in WSL
    local burp_exe="${BURP_EXE:-}"

    if [ "$IS_WSL" -eq 1 ]; then
        log "Burp belum berjalan. Mencari instalasi Burp Suite di host Windows..."
        local win_user
        win_user="$(cmd.exe /c "echo %USERNAME%" 2>/dev/null | tr -d '\r' || true)"
        if [ -z "$burp_exe" ]; then
            local candidates=(
                "/mnt/c/Users/${win_user}/AppData/Local/Programs/BurpSuiteCommunity/BurpSuiteCommunity.exe"
                "/mnt/c/Users/${win_user}/AppData/Local/Programs/BurpSuitePro/BurpSuitePro.exe"
                "/mnt/c/Program Files/BurpSuiteCommunity/BurpSuiteCommunity.exe"
                "/mnt/c/Program Files/BurpSuitePro/BurpSuitePro.exe"
                "/mnt/c/Program Files/BurpSuiteCommunity Edition/BurpSuiteCommunity.exe"
                "/mnt/c/Program Files/BurpSuitePro Edition/BurpSuitePro.exe"
            )
            for path in "${candidates[@]}"; do
                if [ -f "$path" ]; then
                    burp_exe="$path"
                    break
                fi
            done
        fi
        if [ -z "$burp_exe" ]; then
            # Last resort: shallow search in common Windows install roots
            burp_exe="$(find "/mnt/c/Users/${win_user}/AppData/Local/Programs" "/mnt/c/Program Files" "/mnt/c/Program Files (x86)" \
                -maxdepth 3 -iname 'BurpSuite*.exe' 2>/dev/null | head -n1 || true)"
        fi
        if [ -z "$burp_exe" ] || [ ! -f "$burp_exe" ]; then
            log "Executable Burp Suite tidak ditemukan di lokasi default."
            log "Buka Burp Suite manual, atau set BURP_EXE=/mnt/c/path/ke/BurpSuite.exe di .env / environment."
            return 1
        fi
        local win_burp_path
        win_burp_path="$(wslpath -w "$burp_exe")"
        log "Meluncurkan Burp Suite di host Windows: ${win_burp_path}"
        # Detached: does not block the WSL terminal
        cmd.exe /c start "" "$win_burp_path" >/dev/null 2>&1 || true
    elif [ "$(uname -s 2>/dev/null || echo unknown)" = "Darwin" ]; then
        log "Burp belum berjalan. Mencoba membuka Burp Suite di macOS..."
        open -a "Burp Suite Community Edition" >/dev/null 2>&1 || open -a "Burp Suite Professional" >/dev/null 2>&1 || true
    else
        log "Burp belum berjalan. Mencoba membuka Burp Suite di Linux desktop..."
        local found=""
        for bin in burpsuite BurpSuiteCommunity burp BurpSuitePro; do
            if command -v "$bin" >/dev/null 2>&1; then found="$bin"; break; fi
        done
        if [ -n "$burp_exe" ] && [ -f "$burp_exe" ]; then
            nohup "$burp_exe" >/dev/null 2>&1 &
        elif [ -n "$found" ]; then
            nohup "$found" >/dev/null 2>&1 &
        else
            log "Burp Suite tidak ditemukan di PATH. Jalankan manual atau set BURP_EXE."
            return 1
        fi
    fi

    printf '[Corvus] Menunggu Burp & MCP server siap di %s:%s (maks %ss)' "$WIN_HOST" "$BURP_MCP_PORT" "$BURP_WAIT_SECONDS"
    local i
    for i in $(seq 1 "$BURP_WAIT_SECONDS"); do
        if port_open "$WIN_HOST" "$BURP_MCP_PORT"; then
            printf '\n'
            log "Burp Suite MCP siap di ${WIN_HOST}:${BURP_MCP_PORT}."
            return 0
        fi
        printf '.'
        sleep 1
    done
    printf '\n'
    log "Timeout menunggu port ${BURP_MCP_PORT}."
    log "Pastikan: (1) ekstensi 'MCP Server' sudah ter-install & enabled di Burp,"
    log "(2) Server host/Bind address di tab MCP = 0.0.0.0 (bukan 127.0.0.1),"
    log "(3) Windows Firewall mengizinkan inbound TCP ${BURP_MCP_PORT}."
    return 1
}

register_burp_mcp() {
    # Probe candidate URLs from inside the api container (real MCP handshake + tools/list).
    local candidates=""
    local path
    for path in sse mcp ""; do
        local suffix=""
        [ -n "$path" ] && suffix="/${path}"
        candidates="${candidates}http://host.docker.internal:${BURP_MCP_PORT}${suffix},"
        if [ "$WIN_HOST" != "127.0.0.1" ] && [ "$WIN_HOST" != "host.docker.internal" ]; then
            candidates="${candidates}http://${WIN_HOST}:${BURP_MCP_PORT}${suffix},"
        fi
    done
    candidates="${candidates%,}"

    log "Mendaftarkan Burp MCP server ke Corvus (auto-detect URL dari container)..."
    if "${DC[@]}" exec -T \
        -e BURP_MCP_CANDIDATES="$candidates" \
        -e BURP_MCP_NAME="$BURP_MCP_NAME" \
        api python -m backend.scripts.register_mcp; then
        log "Burp MCP otomatis terdaftar dan aktif untuk user admin."
    else
        log "Auto-register MCP gagal. Bisa ditambahkan manual di menu API → Burp MCP."
        log "Pengingat: bind address MCP di Burp harus 0.0.0.0 dan firewall port ${BURP_MCP_PORT} terbuka."
    fi
}

# ------------------------------------------------------------
# 2. Build images
# ------------------------------------------------------------
log "Building Docker images (pertama kali bisa beberapa menit)..."
"${DC[@]}" build

# ------------------------------------------------------------
# 3. Start services
# ------------------------------------------------------------
log "Menyalakan semua service (api, db, redis, web)..."
"${DC[@]}" up -d

# ------------------------------------------------------------
# 4. Wait for PostgreSQL
# ------------------------------------------------------------
log "Menunggu PostgreSQL siap..."
DB_READY=0
for i in $(seq 1 60); do
    if "${DC[@]}" exec -T db pg_isready -U "$PG_USER" -d "$PG_DB" >/dev/null 2>&1; then
        DB_READY=1
        break
    fi
    sleep 2
done
[ "$DB_READY" -eq 1 ] || fail "PostgreSQL tidak siap dalam 120 detik. Cek: ${DC[*]} logs db"

# ------------------------------------------------------------
# 5. Run migrations
# ------------------------------------------------------------
log "Menjalankan migrasi database..."
if ! "${DC[@]}" exec -T api alembic upgrade head; then
    log "Alembic gagal, mencoba fallback migrate.py..."
    "${DC[@]}" exec -T api python migrate.py || fail "Migrasi database gagal."
fi

# ------------------------------------------------------------
# 6. Seed admin (prints one-time password if newly generated)
# ------------------------------------------------------------
log "Menyiapkan akun admin..."
"${DC[@]}" exec -T api python -m backend.seed_admin || log "Seed admin gagal (lanjut, bisa dijalankan manual nanti)."

# ------------------------------------------------------------
# 6b. Hybrid Burp Suite: auto-launch Burp on host + auto-register MCP
# ------------------------------------------------------------
if start_burp_host; then
    register_burp_mcp || true
fi

# ------------------------------------------------------------
# 7. Wait for API health
# ------------------------------------------------------------
log "Menunggu API siap..."
API_OK=0
for i in $(seq 1 45); do
    if "${DC[@]}" exec -T api python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" >/dev/null 2>&1; then
        API_OK=1
        break
    fi
    sleep 2
done
if [ "$API_OK" -ne 1 ]; then
    log "API belum merespons /api/health. Cek log dengan: ${DC[*]} logs -f api"
fi

# ------------------------------------------------------------
# 8. Summary
# ------------------------------------------------------------
echo
echo "============================================================"
echo "  Corvus siap digunakan!"
echo "============================================================"
echo "  Frontend     : http://localhost"
echo "  API Docs     : http://localhost:8000/api/docs (lokal)"
echo "  Health       : http://localhost:8000/api/health"
echo
echo "  Login admin  : username 'admin'"
echo "  Password     : lihat baris '[+] Admin user ...' di atas"
echo "                 (atau set ADMIN_PASSWORD di .env sebelum first run)"
echo
echo "  Menu baru    : tab 'API' di navbar -> Custom API & Burp MCP"
echo "  Burp MCP     : auto-launch + auto-register (bind 0.0.0.0, firewall port ${BURP_MCP_PORT})"
echo "                 dari container: http://host.docker.internal:${BURP_MCP_PORT}/sse"
echo "------------------------------------------------------------"
echo "  Logs         : ${DC[*]} logs -f"
echo "  Stop         : ${DC[*]} down"
echo "  Update/rerun : bash setup.sh"
echo "============================================================"
