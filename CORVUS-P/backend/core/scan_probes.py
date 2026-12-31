# -*- coding: utf-8 -*-
"""Helper deterministik untuk probe pipeline scan (Dalfox terbatas + DOM Playwright).

Modul ini sengaja kecil dan tanpa efek samping jaringan supaya bisa diuji
tanpa menjalankan scanner. Semua target tetap dibatasi ke origin target utama
agar pemindaian tidak menyentuh domain pihak ketiga yang ditemukan recon.
"""
from urllib.parse import parse_qsl, urlsplit

DALFOX_PAYLOADS = (
    '"><script>alert(1)</script>',
    "'><svg/onload=alert(1)>",
)


def _netloc(url):
    try:
        return urlsplit(str(url)).netloc.lower()
    except Exception:
        return ""


def same_origin(url, base_url):
    """True bila url absolut http(s) dan netloc-nya sama dengan base_url."""
    try:
        parts = urlsplit(str(url))
    except Exception:
        return False
    if parts.scheme not in ("http", "https"):
        return False
    return bool(parts.netloc) and parts.netloc.lower() == _netloc(base_url)


def same_origin_targets(base_url, urls, limit=2):
    """Ambil URL unik yang masih satu origin dengan target, maksimal limit."""
    picked = []
    seen = set()
    for url in urls or []:
        url = str(url or "").strip()
        if not url or not same_origin(url, base_url):
            continue
        if url in seen:
            continue
        seen.add(url)
        picked.append(url)
        if len(picked) >= max(0, int(limit)):
            break
    return picked


def query_param_names(url, limit=3):
    """Nama parameter query unik (untuk -p Dalfox / probe DOM)."""
    names = []
    try:
        pairs = parse_qsl(urlsplit(str(url)).query, keep_blank_values=True)
    except Exception:
        return names
    for name, _value in pairs:
        if name and name not in names:
            names.append(name)
            if len(names) >= max(0, int(limit)):
                break
    return names


def select_dom_probe_targets(base_url, candidates, limit=2):
    """Target probe DOM: endpoint berparameter satu origin; fallback base_url."""
    parameterized = [u for u in (candidates or []) if "?" in str(u)]
    targets = same_origin_targets(base_url, parameterized, limit=limit)
    if not targets:
        targets = [base_url]
    return targets


def dalfox_payload_text():
    return "\n".join(DALFOX_PAYLOADS) + "\n"


def summarize_dom_probes(probes):
    """Ringkasan hasil probe DOM untuk tool_outputs (tanpa klaim kerentanan)."""
    probes = list(probes or [])
    executed = [p for p in probes if p.get("browser_version") and not p.get("error")]
    states = {"unescaped": 0, "escaped": 0, "executed": 0, "none": 0}
    for p in probes:
        state = str(p.get("state") or "none")
        states[state] = states.get(state, 0) + 1
    version = next((p.get("browser_version") for p in executed if p.get("browser_version")), None)
    status = "Sukses (Playwright Chromium)" if executed else "Gagal (Playwright)"
    summary = (
        "%d/%d probe DOM dieksekusi dengan Chromium %s; refleksi mentah=%d, "
        "ter-escape=%d, eksekusi dialog=%d, tanpa refleksi=%d"
        % (
            len(executed), len(probes), version or "tidak diketahui",
            states.get("unescaped", 0), states.get("escaped", 0),
            states.get("executed", 0), states.get("none", 0),
        )
    )
    return {
        "status": status,
        "summary": summary,
        "executed_count": len(executed),
        "probe_count": len(probes),
        "states": states,
        "browser_version": version,
    }
