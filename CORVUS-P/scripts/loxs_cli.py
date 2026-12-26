#!/usr/bin/env python3
"""Non-interactive Loxs-compatible CLI adapter for CORVUS.

Why this exists
---------------
Upstream ``coffinxp/loxs`` v2.1.0 is an interactive menu (prompt_toolkit /
input()) with no ``-u`` flag, while ``backend/core/orchestrator.py`` runs
``loxs -u <base_url>`` and parses stdout with ``Parser.parse_loxs``.
This adapter provides that non-interactive interface using only the Python
standard library. It is NOT the upstream Loxs binary and must never be
described as such in reports: findings are produced by this adapter's own
payload checks (SQL injection error signatures, reflected XSS, open redirect,
LFI file signatures).

Output format (one finding per line, parsed by Parser.parse_loxs):
    [VULN] <Type> <endpoint_url> (param=<p>; payload=<repr>)

Usage:
    loxs_cli.py -u http://127.0.0.1:8888 [--timeout 45] [--max-requests 180]
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

BLOCKED_HOSTS = {"169.254.169.254", "metadata.google.internal", "metadata"}
BLOCKED_PREFIXES = ("169.254.", "fe80:", "fd00:ec2::")

SQL_ERROR_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"sql error",
        r"sqlite3?\.\w*error",
        r"operationalerror",
        r"unrecognized token",
        r"sql syntax",
        r"mysql_fetch",
        r"you have an error in your sql",
        r"quoted string not properly terminated",
        r"unclosed quotation mark",
        r"syntax error at or near",
        r"psycopg2",
        r"ora-\d{5}",
        r"pg::syntaxerror",
    )
]
XSS_PAYLOADS = ["<script>alert(1)</script>", '"><svg/onload=alert(1)>']
SQLI_PAYLOADS = ["'", '"', "' OR '1'='1"]
REDIRECT_PAYLOADS = ["http://loxs-canary.invalid/redirect-probe"]
LFI_PAYLOADS = ["../../../../etc/passwd", "....//....//....//etc/passwd"]
LFI_SIGNATURE = "root:x:0:0:"
MAX_BODY_BYTES = 512 * 1024


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.forms: list[dict] = []
        self._form: dict | None = None

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "a" and attr.get("href"):
            self.links.append(attr["href"])
        elif tag == "form":
            self._form = {
                "action": attr.get("action") or "",
                "method": (attr.get("method") or "get").lower(),
                "inputs": [],
            }
        elif tag in ("input", "textarea", "select") and self._form is not None:
            name = attr.get("name")
            if name:
                self._form["inputs"].append((name, attr.get("value") or ""))

    def handle_endtag(self, tag):
        if tag == "form" and self._form is not None:
            self.forms.append(self._form)
            self._form = None


def _host_blocked(host: str) -> bool:
    host = (host or "").strip("[]").lower()
    if not host or host in BLOCKED_HOSTS:
        return True
    return any(host.startswith(p) for p in BLOCKED_PREFIXES)


def _origin(url: str) -> tuple[str, str]:
    p = urllib.parse.urlsplit(url)
    return (p.scheme.lower(), p.netloc.lower())


def _request(url: str, method: str = "GET", data: dict | None = None, timeout: float = 6.0):
    """Return (status, headers, body_text). Never follows redirects."""
    encoded = urllib.parse.urlencode(data, doseq=True).encode("utf-8") if data is not None else None
    target = url
    if method == "GET" and data is not None:
        p = urllib.parse.urlsplit(url)
        target = urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, encoded.decode("utf-8"), ""))
    req = urllib.request.Request(
        target,
        data=encoded if method == "POST" else None,
        method=method,
        headers={"User-Agent": "corvus-loxs-adapter/1.0"},
    )
    try:
        resp = _OPENER.open(req, timeout=timeout)
        body = resp.read(MAX_BODY_BYTES).decode("utf-8", errors="replace")
        return resp.status, dict(resp.headers.items()), body
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read(MAX_BODY_BYTES).decode("utf-8", errors="replace")
        except Exception:
            pass
        return exc.code, dict(exc.headers.items()) if exc.headers else {}, body
    except Exception as exc:  # network error / timeout
        return 0, {}, f"__REQUEST_ERROR__ {exc}"


def _discover(base_url: str) -> list[dict]:
    """Discover parameterized endpoints (links + forms) from the base page."""
    endpoints: dict[tuple, dict] = {}

    def add(url: str, method: str, params: dict, names: list[str]):
        key = (method, url.split("?")[0], tuple(sorted(names)))
        if key not in endpoints:
            endpoints[key] = {"url": url, "method": method, "params": params, "names": names}

    base_clean = base_url.split("#")[0]
    base_origin = _origin(base_clean)

    status, _headers, body = _request(base_clean)
    parser = _LinkParser()
    try:
        parser.feed(body)
    except Exception:
        pass

    # Parameterized links on the base page.
    for href in parser.links:
        full = urllib.parse.urljoin(base_clean, href).split("#")[0]
        if _origin(full) != base_origin:
            continue
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(full).query, keep_blank_values=True)
        if query:
            params = {k: v[0] for k, v in query.items()}
            add(full, "GET", params, list(params))

    # Forms on the base page.
    for form in parser.forms:
        action = urllib.parse.urljoin(base_clean, form["action"] or base_clean).split("#")[0]
        if _origin(action) != base_origin:
            continue
        params = {}
        for name, value in form["inputs"]:
            params.setdefault(name, value)
        if not params:
            continue
        add(action, "POST" if form["method"] == "post" else "GET", params, list(params))

    # Base URL itself, if parameterized.
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(base_clean).query, keep_blank_values=True)
    if query:
        params = {k: v[0] for k, v in query.items()}
        add(base_clean, "GET", params, list(params))

    return list(endpoints.values())


def scan(base_url: str, timeout: float = 45.0, request_timeout: float = 6.0, max_requests: int = 180) -> list[dict]:
    """Run payload checks against discovered parameterized endpoints."""
    base_url = base_url.strip()
    parts = urllib.parse.urlsplit(base_url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        print(f"[loxs-adapter] refusing non-http(s) target: {base_url!r}")
        return []
    if _host_blocked(parts.hostname or ""):
        print(f"[loxs-adapter] refusing link-local/metadata host: {parts.hostname}")
        return []

    base_clean = base_url.split("#")[0]
    deadline = time.monotonic() + max(timeout, 1.0)
    requests_made = 0
    findings: list[dict] = []
    seen: set[tuple] = set()

    def budget_left() -> bool:
        return requests_made < max_requests and time.monotonic() < deadline

    endpoints = _discover(base_clean)
    if not endpoints:
        print("[loxs-adapter] no parameterized endpoints discovered; nothing to test")
        return []

    for ep in endpoints:
        if not budget_left():
            break
        method, url, names = ep["method"], ep["url"], ep["names"]
        for name in names:
            if not budget_left():
                break
            params = dict(ep["params"])
            # Baseline.
            requests_made += 1
            base_status, _bh, base_body = _request(url, method, params, request_timeout)
            if base_status == 0:
                continue

            def probe(payload: str, pname: str = name, pparams: dict | None = None):
                nonlocal requests_made
                if not budget_left():
                    return None
                requests_made += 1
                data = dict(pparams if pparams is not None else params)
                data[pname] = payload
                return _request(url, method, data, request_timeout)

            def record(kind: str, label: str, payload: str):
                key = (kind, url, name)
                if key in seen:
                    return
                seen.add(key)
                clean_url = url
                line = f"[VULN] {label} {clean_url} (param={name}; payload={payload!r})"
                print(line, flush=True)
                findings.append({"type": kind, "url": clean_url, "param": name, "payload": payload, "line": line})

            # SQL injection (error-based signature not present in baseline).
            for payload in SQLI_PAYLOADS:
                res = probe(payload)
                if not res:
                    continue
                status, _headers, body = res
                if status == 0:
                    continue
                if any(rx.search(body) for rx in SQL_ERROR_PATTERNS) and not any(rx.search(base_body) for rx in SQL_ERROR_PATTERNS):
                    record("sql_injection", "SQL Injection", payload)
                    break

            # Reflected XSS (verbatim unescaped reflection).
            for payload in XSS_PAYLOADS:
                res = probe(payload)
                if not res:
                    continue
                status, headers, body = res
                ctype = ""
                for k, v in headers.items():
                    if k.lower() == "content-type":
                        ctype = v.lower()
                        break
                if status == 200 and "html" in ctype and payload in body and payload not in base_body:
                    record("xss", "XSS", payload)
                    break

            # Open redirect (Location header points at canary host).
            res = probe(REDIRECT_PAYLOADS[0])
            if res:
                status, headers, _body = res
                location = ""
                for k, v in headers.items():
                    if k.lower() == "location":
                        location = v
                        break
                if 300 <= status < 400 and "loxs-canary.invalid" in location:
                    record("open_redirect", "Open Redirect", REDIRECT_PAYLOADS[0])

            # Local file inclusion (passwd signature).
            for payload in LFI_PAYLOADS:
                res = probe(payload)
                if not res:
                    continue
                status, _headers, body = res
                if status and LFI_SIGNATURE in body and LFI_SIGNATURE not in base_body:
                    record("lfi", "LFI", payload)
                    break

    print(
        f"[loxs-adapter] checks completed: endpoints={len(endpoints)} requests={requests_made} "
        f"findings={len(findings)} (adapter checks, not upstream coffinxp/loxs binary)"
    )
    return findings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Non-interactive Loxs-compatible CLI adapter for CORVUS")
    parser.add_argument("-u", "--url", required=True, help="target base URL (must be authorized)")
    parser.add_argument("--timeout", type=float, default=45.0, help="overall time budget in seconds")
    parser.add_argument("--request-timeout", type=float, default=6.0)
    parser.add_argument("--max-requests", type=int, default=180)
    args = parser.parse_args(argv)
    try:
        scan(args.url, timeout=args.timeout, request_timeout=args.request_timeout, max_requests=args.max_requests)
    except KeyboardInterrupt:
        print("[loxs-adapter] interrupted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
