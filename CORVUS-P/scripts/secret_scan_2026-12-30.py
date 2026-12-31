# -*- coding: utf-8 -*-
"""Pemindai rahasia/credential untuk repositori CORVUS (30 Des 2026).

Tujuan: memastikan tidak ada credential nyata yang ikut ke paket submisi.
- File `.env` nyata TIDAK pernah dibaca/dicetak.
- Nilai yang cocok tidak dicetak utuh (hanya label pola + lokasi); hit perlu
  direview manual untuk membedakan fixture sintetis dari kebocoran nyata.
"""
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO = r"D:\folsrc\RONINN\CORVUS-P"
OUT_LOG = r"D:\jurnal\conference\output\work_files\_secret_scan_2026-12-30.log"

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", ".venv", "venv",
             "datasets", "models", "uploads", "wordlists", "logs", "tools_output"}
TEXT_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".md", ".txt", ".yml", ".yaml",
            ".ini", ".cfg", ".toml", ".sh", ".ps1", ".csv", ".html", ".css", ".sql", ".example"}
ALLOW_ENV = {".env.example"}
MAX_BYTES = 2_000_000

PATTERNS = [
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("sk_key_like", re.compile(r"\bsk-[A-Za-z0-9]{20,}")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    ("jwt_like", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}")),
    ("bearer_like", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._\-]{12,}")),
    ("assigned_secret_like", re.compile(r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*[\"'][^\"']{12,}[\"']")),
]


def is_text(path):
    try:
        with open(path, "rb") as fh:
            head = fh.read(4096)
    except OSError:
        return False
    if b"\x00" in head:
        return False
    return True


def main():
    scanned = 0
    skipped_env = 0
    hits = []
    for dp, dn, fn in os.walk(REPO):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            p = os.path.join(dp, f)
            low = f.lower()
            base = os.path.basename(p)
            if base == ".env" or (base.startswith(".env.") and base not in ALLOW_ENV):
                skipped_env += 1
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext not in TEXT_EXT and not f.startswith("Dockerfile"):
                continue
            try:
                if os.path.getsize(p) > MAX_BYTES or not is_text(p):
                    continue
            except OSError:
                continue
            try:
                with open(p, "r", encoding="utf-8", errors="ignore") as fh:
                    lines = fh.read().splitlines()
            except OSError:
                continue
            scanned += 1
            for ln, line in enumerate(lines, 1):
                for name, rx in PATTERNS:
                    if rx.search(line):
                        # Jangan cetak nilai yang cocok; hanya label + lokasi.
                        hits.append((os.path.relpath(p, REPO), ln, name))

    lines_out = []
    lines_out.append("SECRET SCAN CORVUS - 2026-12-30")
    lines_out.append("Root: %s" % REPO)
    lines_out.append("File teks dipindai: %d" % scanned)
    lines_out.append("File .env/env-like dikecualikan (tidak dibaca): %d" % skipped_env)
    lines_out.append("Total hit pola: %d" % len(hits))
    lines_out.append("")
    for rel, ln, name in hits:
        lines_out.append("HIT  %-34s  %s:%d" % (name, rel, ln))
    lines_out.append("")
    lines_out.append("CATATAN: nilai yang cocok tidak dicetak. Setiap hit wajib direview manual;")
    lines_out.append("fixture sintetis di tests/ bukan kebocoran, tetapi tetap dilaporkan.")
    text = "\n".join(lines_out)
    os.makedirs(os.path.dirname(OUT_LOG), exist_ok=True)
    with open(OUT_LOG, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
