import re
from urllib.parse import urljoin, urlparse

import requests

from backend.utils.security import is_blocked_ip, resolve_host_ips

MAX_REDIRECTS = 5
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def is_private_ip(ip_str: str) -> bool:
    """Backwards-compatible helper (now uses ipaddress for full coverage)."""
    return is_blocked_ip(ip_str)


def _validate_fetch_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http/https URLs are allowed")
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("Invalid URL")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    ips = resolve_host_ips(hostname, port)
    for ip_str in ips:
        if is_blocked_ip(ip_str):
            raise ValueError("Target resolves to a private/internal IP address.")
    return url


def fetch_endpoint_html(url: str) -> dict:
    """
    Fetches HTML + headers from a target URL with security guardrails.
    Redirects are followed manually and re-validated at every hop (anti-SSRF).
    """
    try:
        current_url = _validate_fetch_url(url)

        headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        session = requests.Session()
        response = None
        redirect_history = []
        for _ in range(MAX_REDIRECTS + 1):
            response = session.get(current_url, headers=headers, timeout=15, verify=False, allow_redirects=False)
            if response.status_code in (301, 302, 303, 307, 308) and response.headers.get("Location"):
                next_url = urljoin(current_url, response.headers["Location"])
                try:
                    current_url = _validate_fetch_url(next_url)
                except ValueError as exc:
                    return {"status": "rejected_private_ip", "error": f"Redirect blocked: {exc}"}
                redirect_history.append(current_url)
                continue
            break
        else:
            return {"status": "error", "error": "Too many redirects"}

        resp_headers = dict(response.headers)
        security_headers = {}
        important_headers = [
            'x-frame-options', 'content-security-policy', 'strict-transport-security',
            'x-content-type-options', 'x-xss-protection', 'access-control-allow-origin',
            'access-control-allow-credentials', 'set-cookie', 'server',
            'x-powered-by', 'content-type', 'location', 'www-authenticate',
            'cache-control', 'pragma', 'referrer-policy', 'permissions-policy',
            'cross-origin-opener-policy', 'cross-origin-resource-policy'
        ]
        for key, value in resp_headers.items():
            if key.lower() in important_headers:
                security_headers[key] = value

        html_content = response.text
        if len(html_content) > 200_000:
            html_content = html_content[:200_000]

        head_match = re.search(r'<head[^>]*>(.*?)</head>', html_content, re.IGNORECASE | re.DOTALL)
        head_meta = ""
        if head_match:
            meta_tags = re.findall(r'<meta[^>]+>', head_match.group(1), re.IGNORECASE)
            head_meta = "\n".join(meta_tags[:10])

        body_match = re.search(r'<body[^>]*>(.*?)</body>', html_content, re.IGNORECASE | re.DOTALL)
        body_content = body_match.group(1) if body_match else html_content

        # Remove active content, keep structure
        body_content = re.sub(r'<(script|style|link)[^>]*>.*?</\1>', '', body_content, flags=re.IGNORECASE | re.DOTALL)
        body_content = re.sub(r'<(script|style|link|img)[^>]*?/?>', '', body_content, flags=re.IGNORECASE)
        body_content = re.sub(r'\s+on[a-z]+="[^"]*"', '', body_content, flags=re.IGNORECASE)
        body_content = re.sub(r"\s+on[a-z]+='[^']*'", '', body_content, flags=re.IGNORECASE)
        body_content = re.sub(r'\s+', ' ', body_content).strip()

        if len(body_content) > 5000:
            body_content = body_content[:5000] + "\n...[TRUNCATED]"

        return {
            "status": "success",
            "status_code": response.status_code,
            "headers": security_headers,
            "meta_tags": head_meta,
            "html": body_content,
            "redirect_history": redirect_history,
            "final_url": str(response.url),
        }

    except ValueError as exc:
        msg = str(exc)
        status = "rejected_private_ip" if "private/internal" in msg else "error"
        return {"status": status, "error": msg}
    except requests.exceptions.Timeout:
        return {"status": "timeout", "error": "Request timed out after 15 seconds."}
    except requests.exceptions.ConnectionError as e:
        return {"status": "connection_error", "error": f"Connection failed: {str(e)[:200]}"}
    except requests.exceptions.RequestException as e:
        return {"status": "error", "error": f"HTTP Request failed: {str(e)[:200]}"}
    except Exception as e:
        return {"status": "error", "error": f"Unexpected error: {str(e)[:200]}"}
