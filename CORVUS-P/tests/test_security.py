import pytest

from backend.utils import security
from backend.utils.security import SecurityValidator


@pytest.fixture
def fake_dns(monkeypatch):
    def _set(mapping):
        def fake_getaddrinfo(hostname, port, *args, **kwargs):
            if hostname not in mapping:
                raise security.socket.gaierror("not found")
            return [(security.socket.AF_INET, security.socket.SOCK_STREAM, 6, "", (ip, port)) for ip in mapping[hostname]]
        monkeypatch.setattr(security.socket, "getaddrinfo", fake_getaddrinfo)
    return _set


def test_validate_target_valid_domain(fake_dns):
    fake_dns({"google.com": ["142.250.72.14"], "example.com": ["93.184.216.34"]})
    assert SecurityValidator.validate_target("google.com") == "http://google.com"
    assert SecurityValidator.validate_target("https://example.com") == "https://example.com"


def test_validate_target_invalid_ssrf(fake_dns):
    fake_dns({"localhost": ["127.0.0.1"], "internal": ["10.0.0.5"], "meta": ["169.254.169.254"], "v6": ["::1"]})
    for target in ("127.0.0.1", "localhost", "internal", "meta", "v6"):
        with pytest.raises(ValueError, match="SSRF Blocked"):
            SecurityValidator.validate_target(target)


def test_validate_target_admin_bypass(fake_dns):
    fake_dns({"localhost": ["127.0.0.1"]})
    assert SecurityValidator.validate_target("localhost", is_admin=True) == "http://localhost"


def test_validate_target_rejects_bad_scheme(fake_dns):
    fake_dns({})
    with pytest.raises(ValueError):
        SecurityValidator.validate_target("ftp://example.com")
    with pytest.raises(ValueError):
        SecurityValidator.validate_target("http://example.com;rm -rf /")
