# -*- coding: utf-8 -*-
"""Unit tests for scan probe helpers (tanpa jaringan / tanpa browser)."""
from backend.core.scan_probes import (
    DALFOX_PAYLOADS,
    dalfox_payload_text,
    query_param_names,
    same_origin,
    same_origin_targets,
    select_dom_probe_targets,
    summarize_dom_probes,
)


def test_same_origin_accepts_target_and_rejects_external():
    assert same_origin("https://suarapipa.com/index.php?fuseaction=tri", "https://suarapipa.com")
    assert not same_origin("https://fonts.googleapis.com/css?family=A", "https://suarapipa.com")
    assert not same_origin("/index.php", "https://suarapipa.com")


def test_same_origin_targets_deduplicates_and_limits():
    urls = [
        "https://suarapipa.com/index.php?fuseaction=tri",
        "https://suarapipa.com/index.php?fuseaction=tri",
        "https://suarapipa.com/index.php?fuseaction=csr",
        "https://suarapipa.com/index.php?fuseaction=galeri",
        "https://fonts.googleapis.com/css?family=A",
    ]
    picked = same_origin_targets("https://suarapipa.com", urls, limit=2)
    assert len(picked) == 2
    assert picked[0].endswith("fuseaction=tri")
    assert picked[1].endswith("fuseaction=csr")


def test_query_param_names_unique():
    names = query_param_names("https://suarapipa.com/index.php?a=1&b=2&a=3", limit=3)
    assert names == ["a", "b"]


def test_dalfox_payload_text_contains_both_payloads():
    text = dalfox_payload_text()
    assert len(DALFOX_PAYLOADS) == 2
    for payload in DALFOX_PAYLOADS:
        assert payload in text


def test_select_dom_probe_targets_prefers_param_endpoints():
    targets = select_dom_probe_targets(
        "https://suarapipa.com",
        ["https://suarapipa.com/index.php?fuseaction=tri", "https://fonts.googleapis.com/css?family=A"],
        limit=1,
    )
    assert targets == ["https://suarapipa.com/index.php?fuseaction=tri"]


def test_select_dom_probe_targets_falls_back_to_base_url():
    assert select_dom_probe_targets("https://suarapipa.com", [], limit=2) == ["https://suarapipa.com"]


def test_summarize_dom_probes_reports_executed_count():
    summary = summarize_dom_probes([
        {"state": "unescaped", "browser_version": "159.0", "error": None},
        {"state": "none", "browser_version": "159.0", "error": None},
        {"state": "none", "browser_version": None, "error": "launch failed"},
    ])
    assert summary["status"] == "Sukses (Playwright Chromium)"
    assert summary["executed_count"] == 2
    assert summary["probe_count"] == 3
    assert summary["states"]["unescaped"] == 1
    assert summary["browser_version"] == "159.0"
