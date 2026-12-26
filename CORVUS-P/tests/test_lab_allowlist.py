"""Tests for the explicit, operator-configured local lab target allowlist."""
import os

import pytest

from backend.utils import security
from backend.utils.security import ALLOWED_LAB_TARGETS_ENV, SecurityValidator


def test_default_still_blocks_loopback_and_private(monkeypatch):
    monkeypatch.delenv(ALLOWED_LAB_TARGETS_ENV, raising=False)
    with pytest.raises(ValueError, match="SSRF Blocked"):
        SecurityValidator.validate_target("http://127.0.0.1:8888")
    with pytest.raises(ValueError, match="SSRF Blocked"):
        SecurityValidator.validate_target("http://10.0.0.5/")


def test_allowlist_permits_only_exact_origin(monkeypatch):
    monkeypatch.setenv(ALLOWED_LAB_TARGETS_ENV, "http://127.0.0.1:8888,http://lab:8888")
    assert SecurityValidator.validate_target("http://127.0.0.1:8888/search?q=x") == "http://127.0.0.1:8888/search?q=x"
    with pytest.raises(ValueError, match="SSRF Blocked"):
        SecurityValidator.validate_target("http://127.0.0.1:9999/")
    with pytest.raises(ValueError, match="SSRF Blocked"):
        SecurityValidator.validate_target("http://127.0.0.1/")
    with pytest.raises(ValueError, match="SSRF Blocked"):
        SecurityValidator.validate_target("http://10.0.0.5/")


def test_metadata_ip_is_always_blocked_even_in_allowlist(monkeypatch):
    monkeypatch.setenv(ALLOWED_LAB_TARGETS_ENV, "http://169.254.169.254")
    with pytest.raises(ValueError, match="link-local|metadata"):
        SecurityValidator.validate_target("http://169.254.169.254/latest/meta-data/")


def test_admin_flag_still_allows_private_but_not_link_local(monkeypatch):
    monkeypatch.delenv(ALLOWED_LAB_TARGETS_ENV, raising=False)
    assert SecurityValidator.validate_target("http://127.0.0.1:8888", is_admin=True) == "http://127.0.0.1:8888"
    with pytest.raises(ValueError, match="link-local|metadata"):
        SecurityValidator.validate_target("http://169.254.169.254/", is_admin=True)
