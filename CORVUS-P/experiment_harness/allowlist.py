"""Strict local-lab allowlist for the automated ground-truth experiment.

Only loopback targets (and the explicitly named local compose services) are
accepted.  Public IP addresses, metadata addresses, private non-lab IPs, and
external domain names are rejected even if an environment variable lists them.
"""
from __future__ import annotations

import ipaddress
import os
import socket
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set
from urllib.parse import urlparse


class TargetRejected(ValueError):
    """Raised when a target is outside the local authorized lab scope."""


# Hostnames that may legitimately exist inside the isolated compose network.
LAB_SERVICE_HOSTNAMES = {
    "juice-shop",
    "dvwa",
    "dvwa-db",
    "redis",
    "corvus-api",
    "corvus-scanner-adapter",
    "experiment-orchestrator",
    "evidence-capture",
    "localhost",
}

DEFAULT_ALLOWED_ORIGINS = (
    "http://127.0.0.1:3000",  # OWASP Juice Shop (host loopback publish)
    "http://127.0.0.1:8081",  # DVWA (host loopback publish)
)


def _origin(scheme: str, hostname: str, port: int) -> str:
    host = f"[{hostname}]" if ":" in hostname else hostname
    return f"{scheme}://{host}:{port}"


def _parse_origin(origin: str) -> tuple[str, str, int]:
    raw = str(origin or "").strip()
    if not raw or "://" not in raw:
        raise TargetRejected(f"invalid lab origin: {raw!r}")
    parsed = urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https"):
        raise TargetRejected("only http/https lab origins are allowed")
    if parsed.username or parsed.password:
        raise TargetRejected("embedded credentials in target URLs are not allowed")
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise TargetRejected("lab allowlist entries must be exact origins without path/query")
    host = (parsed.hostname or "").lower()
    if not host:
        raise TargetRejected("target host is required")
    try:
        port = parsed.port
    except ValueError:
        raise TargetRejected("invalid target port")
    if port is None:
        port = 443 if parsed.scheme.lower() == "https" else 80
    return parsed.scheme.lower(), host, int(port)


def _host_kind(host: str) -> str:
    """Return 'loopback', 'lab-service', 'public-ip', 'private-ip', or 'domain'."""
    try:
        ip = ipaddress.ip_address(host.split("%")[0])
    except ValueError:
        if host in LAB_SERVICE_HOSTNAMES:
            return "lab-service"
        return "domain"
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if str(ip) == "169.254.169.254" or ip.is_link_local:
        return "metadata"
    if ip.is_loopback:
        return "loopback"
    if ip.is_public:
        return "public-ip"
    return "private-ip"


@dataclass(frozen=True)
class AllowedOrigin:
    scheme: str
    host: str
    port: int

    @property
    def origin(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"{self.scheme}://{host}:{self.port}"


class LabAllowlist:
    """Strict target allowlist used by oracle, baseline, and CORVUS adapter."""

    def __init__(self, origins: Iterable[str]):
        self._allowed: Set[AllowedOrigin] = set()
        for origin in origins:
            self.add(origin)

    @classmethod
    def from_env(cls, extra_origins: Optional[Iterable[str]] = None) -> "LabAllowlist":
        raw = os.getenv("CORVUS_LAB_ALLOWED_ORIGINS", "")
        origins: List[str] = []
        if raw.strip():
            origins.extend(part.strip() for part in raw.split(",") if part.strip())
        else:
            origins.extend(DEFAULT_ALLOWED_ORIGINS)
        for origin in (extra_origins or []):
            origins.append(str(origin))
        return cls(origins)

    def add(self, origin: str) -> None:
        scheme, host, port = _parse_origin(origin)
        kind = _host_kind(host)
        if kind in ("public-ip", "private-ip", "metadata", "domain"):
            raise TargetRejected(
                f"target host {host!r} is not a loopback or lab-service host; refusing {origin!r}"
            )
        self._allowed.add(AllowedOrigin(scheme=scheme, host=host, port=port))

    def origins(self) -> List[str]:
        return sorted(item.origin for item in self._allowed)

    def check_url(self, url: str, *, error_cls: type[Exception] = TargetRejected) -> str:
        raw = str(url or "").strip()
        if not raw:
            raise error_cls("target URL is required")
        parsed = urlparse(raw)
        if parsed.scheme.lower() not in ("http", "https"):
            raise error_cls("only http/https targets are allowed")
        if parsed.username or parsed.password:
            raise error_cls("embedded credentials in target URLs are not allowed")
        host = (parsed.hostname or "").lower()
        if not host:
            raise error_cls("target host is required")
        try:
            port = parsed.port
        except ValueError:
            raise error_cls("invalid target port")
        if port is None:
            port = 443 if parsed.scheme.lower() == "https" else 80
        origin = AllowedOrigin(parsed.scheme.lower(), host, int(port))
        if origin not in self._allowed:
            raise error_cls(
                f"target origin {origin.origin} is outside the CORVUS local-lab allowlist"
            )
        return raw

    def check_request_target(self, url: str) -> str:
        """Check allowlist and, for DNS names, ensure they never resolve publicly."""
        self.check_url(url)
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        kind = _host_kind(host)
        if kind in ("loopback", "lab-service"):
            if host == "localhost":
                self._assert_resolved_not_public(host, parsed.port or 80)
            elif kind == "lab-service":
                # Inside the isolated compose network the service name resolves to
                # a private container address.  Outside compose it may not resolve;
                # that is a health/preflight error, not permission to go public.
                self._assert_resolved_not_public(host, parsed.port or 80)
        return url

    @staticmethod
    def _assert_resolved_not_public(host: str, port: int) -> None:
        try:
            infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        except socket.gaierror:
            # Resolution failures surface later as connection errors.  Never fall
            # back to an unvalidated external address.
            return
        for info in infos:
            addr = str(info[4][0]).split("%")[0]
            try:
                ip = ipaddress.ip_address(addr)
            except ValueError:
                raise TargetRejected(f"target {host!r} resolved to an invalid address")
            if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
                ip = ip.ipv4_mapped
            kind = _host_kind(str(ip))
            if kind in ("public-ip", "metadata"):
                raise TargetRejected(
                    f"target {host!r} resolves to a disallowed public/metadata address"
                )

    def check_redirect(self, from_url: str, to_url: str) -> str:
        self.check_url(to_url)
        from_o = urlparse(self.check_url(from_url))
        to_o = urlparse(self.check_url(to_url))
        from_origin = AllowedOrigin(from_o.scheme.lower(), (from_o.hostname or "").lower(), from_o.port or 80)
        to_origin = AllowedOrigin(to_o.scheme.lower(), (to_o.hostname or "").lower(), to_o.port or 80)
        if from_origin != to_origin:
            raise TargetRejected("cross-origin redirects are not followed by the harness")
        return to_url


def validate_app_base_url(app: str, url: str) -> str:
    """Validate an application base URL against the environment allowlist."""
    allowlist = LabAllowlist.from_env()
    return allowlist.check_url(url)
