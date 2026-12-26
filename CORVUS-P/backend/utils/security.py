import ipaddress
import os
import socket
from urllib.parse import urlparse

ALLOWED_LAB_TARGETS_ENV = "CORVUS_ALLOWED_LAB_TARGETS"


def _origin_of(parsed) -> str:
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    port = parsed.port or (443 if scheme == "https" else 80)
    return f"{scheme}://{host}:{port}"


def _explicit_lab_origins():
    """Operator-configured origins allowed to resolve to loopback/private IPs.

    Empty by default, so the standard SSRF guard stays fully enforced. Only
    exact scheme/host/port origins listed in CORVUS_ALLOWED_LAB_TARGETS pass,
    and link-local metadata/link-local addresses remain blocked.
    """
    raw = os.environ.get(ALLOWED_LAB_TARGETS_ENV, "")
    origins = set()
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if "://" not in item:
            item = f"http://{item}"
        try:
            origins.add(_origin_of(urlparse(item)))
        except ValueError:
            continue
    return origins


def is_blocked_ip(ip_str: str) -> bool:
    """True if IP is private/loopback/link-local/reserved/multicast/unspecified/metadata."""
    try:
        ip = ipaddress.ip_address(ip_str.split("%")[0])
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or str(ip) == "169.254.169.254"
    )


def resolve_host_ips(hostname: str, port: int = 80):
    """Resolve ALL addresses for a hostname (raises ValueError if it cannot be resolved)."""
    # Literal IP (including loopback/link-local) tidak memerlukan DNS.
    try:
        literal = ipaddress.ip_address(hostname.split("%")[0])
        return [str(literal)]
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise ValueError(f"Could not resolve hostname: {hostname}")
    ips = []
    for info in infos:
        addr = info[4][0]
        if addr not in ips:
            ips.append(addr)
    if not ips:
        raise ValueError(f"Could not resolve hostname: {hostname}")
    return ips


class SecurityValidator:
    @staticmethod
    def validate_target(url: str, is_admin: bool = False) -> str:
        """
        Validates a URL to prevent Server-Side Request Forgery (SSRF) and Command Injection.
        Blocks requests to private, loopback, link-local, and multicast IPs, UNLESS the user is an admin.
        """
        if not url or not isinstance(url, str):
            raise ValueError("Target URL is required.")

        url = url.strip()
        if "://" not in url:
            url = f"http://{url}"

        try:
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https"):
                raise ValueError("Only http:// and https:// targets are allowed.")
            hostname = parsed.hostname
            if not hostname:
                raise ValueError("Invalid URL format.")

            # Basic Command Injection prevention on the URL level
            dangerous_chars = [';', '|', '$', '>', '<', '`', '\\', '\n', '\r', ' ']
            if any(char in url for char in dangerous_chars):
                raise ValueError("Dangerous characters detected in URL.")

            ips = resolve_host_ips(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))

            # Block internal network pivoting (SSRF) for everyone; check every resolved address.
            # Admin bypass and the explicit operator allowlist (local lab testing only) are
            # the only exceptions; link-local/metadata addresses are always rejected.
            origin = _origin_of(parsed)
            allow_private = bool(is_admin) or origin in _explicit_lab_origins()
            for ip_str in ips:
                try:
                    ip_obj = ipaddress.ip_address(ip_str.split("%")[0])
                    is_metadata = str(ip_obj) == "169.254.169.254" or ip_obj.is_link_local
                except ValueError:
                    is_metadata = True
                if is_metadata:
                    raise ValueError(
                        f"SSRF Blocked: Target '{hostname}' resolves to a link-local/metadata IP ({ip_str})."
                    )
                if not allow_private and is_blocked_ip(ip_str):
                    raise ValueError(
                        f"SSRF Blocked: Target '{hostname}' resolves to a private or reserved IP address ({ip_str}). "
                        "Scanning internal networks is strictly prohibited."
                    )
            return url

        except ValueError as ve:
            raise ve
        except Exception as e:
            raise ValueError(f"Failed to validate target security: {str(e)}")
