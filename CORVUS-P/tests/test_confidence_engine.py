import json
import os
import tempfile

from backend.core.ml import MLEngine
from backend.core.confidence import (
    HEURISTIC_FEATURES,
    extract_finding_features,
    extract_tool_tokens,
    calculate_tool_consensus,
    _stable_hash_bucket,
)
from backend.utils.normalizer import Normalizer
from backend.utils.parser import Parser


def test_confidence_score_formula_and_dom_states():
    assert MLEngine.calculate_confidence_score(1.0, 1.0, 1.0) == 1.0
    assert MLEngine.calculate_confidence_score(0.8, 0.2, 0.5) == 0.56
    assert MLEngine.calculate_confidence_score(0.8, 0.2, 0.0) == 0.46
    # nilai di luar rentang dibatasi
    assert MLEngine.calculate_confidence_score(2.0, -1.0, 3.0) == 0.7


def test_tool_consensus_uses_five_tool_normalization():
    assert extract_tool_tokens({"source": "Nuclei / dalfox, SQLMap"}) == ["dalfox", "nuclei", "sqlmap"]
    assert calculate_tool_consensus({"source": "Nuclei"}) == 0.2
    assert calculate_tool_consensus({"source": "Nuclei, Dalfox"}) == 0.4
    assert calculate_tool_consensus({"tools_detected": ["nuclei", "dalfox", "ffuf", "loxs", "sqlmap"]}) == 1.0
    assert calculate_tool_consensus({"source": "a,b,c,d,e,f,g"}) == 1.0
    assert calculate_tool_consensus({}) == 0.0


def test_heuristic_feature_extraction_and_stable_hash():
    finding = {
        "source": "Nuclei, Dalfox",
        "severity": "HIGH",
        "payload": "<script>alert(1)</script>",
        "evidence": "response contains <script>alert(1)</script>",
        "description": "SQL syntax error detected",
        "caido_response_size_mean": 2000,
        "caido_baseline_size_mean": 1000,
        "caido_status_codes_seen": [500],
        "dom_reflection_flag": 1,
    }
    row = extract_finding_features(finding, HEURISTIC_FEATURES)
    assert set(row.keys()) == set(HEURISTIC_FEATURES)
    assert row["length_ratio"] == 2.0
    assert row["status_code_shift"] == 1.0
    assert row["dom_reflection_flag"] == 1.0
    assert row["multi_tool_consensus"] == 2.0
    assert row["pattern_regex_severity"] >= 2.0
    assert _stable_hash_bucket("Nuclei") == _stable_hash_bucket("nuclei")
    assert _stable_hash_bucket("Nuclei") != _stable_hash_bucket("Dalfox")


def test_normalizer_merges_consensus_metadata():
    findings = [
        {"type": "xss", "source": "Nuclei", "endpoint": "http://example.test/q", "payload": "x", "severity": "HIGH"},
        {"type": "xss", "source": "Dalfox", "endpoint": "http://example.test/q", "payload": "x", "severity": "HIGH"},
    ]
    deduped = Normalizer.deduplicate(findings)
    assert len(deduped) == 1
    assert sorted(deduped[0]["tools_detected"]) == ["dalfox", "nuclei"]
    assert deduped[0]["consensus_count"] == 2
    assert calculate_tool_consensus(deduped[0]) == 0.4


def test_parsers_for_ffuf_sqlmap_loxs():
    ffuf_payload = {"results": [{"url": "http://example.test/admin", "status": 401, "length": 10}]}
    parsed_ffuf = Parser.parse_ffuf_json(json.dumps(ffuf_payload))
    assert parsed_ffuf and parsed_ffuf[0]["source"] == "ffuf"
    assert parsed_ffuf[0]["severity"] == "MEDIUM"

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "ffuf.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(ffuf_payload, fh)
        assert Parser.parse_ffuf_json(path)[0]["endpoint"] == "http://example.test/admin"

    sqlmap_out = "Parameter: id (GET)\n    Type: error-based\n[CRITICAL] parameter 'id' is vulnerable"
    parsed_sql = Parser.parse_sqlmap(sqlmap_out, endpoint="http://example.test/?id=1", payload="1'")
    assert parsed_sql and parsed_sql[0]["type"] == "sql_injection"
    assert parsed_sql[0]["parameter"] == "id"
    assert Parser.parse_sqlmap("all tested parameters do not appear to be injectable") == []

    loxs_out = "[+] Open Redirect found at http://example.test/redirect?next=//evil.test"
    parsed_loxs = Parser.parse_loxs(loxs_out, base_url="http://example.test")
    assert parsed_loxs and parsed_loxs[0]["type"] == "open_redirect"

    ffuf_fallback = Parser.parse_ffuf_json(
        json.dumps({"results": [{"url": "http://example.test/.env", "status": 200}]}))
    assert ffuf_fallback[0]["endpoint"] == "http://example.test/.env"


def _mock_page(monkeypatch, html, dialog=False):
    import backend.core.dom_validator as dv

    captured = {}

    class _Page:
        def set_default_timeout(self, *_a, **_k):
            pass

        def on(self, event, cb):
            captured["dialog_cb"] = cb if event == "dialog" else captured.get("dialog_cb")

        def goto(self, url, **_k):
            captured["url"] = url

        def wait_for_load_state(self, *_a, **_k):
            pass

        def content(self):
            return html

    class _Ctx:
        def new_page(self):
            return _Page()

    class _Browser:
        def new_context(self, **_k):
            return _Ctx()

        def close(self):
            pass

    class _P:
        class chromium:
            @staticmethod
            def launch(**_k):
                return _Browser()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def _factory():
        return _P()

    monkeypatch.setattr(dv, "sync_playwright", _factory)
    return captured


def test_dom_validator_three_states_and_url_encoding(monkeypatch):
    import backend.core.dom_validator as dv

    payload = "<script>alert(1)</script>"
    captured = _mock_page(monkeypatch, "<html>nothing</html>")
    assert dv.DOMValidator.validate_xss("http://example.test/?q=1", payload) == 0.0
    assert "corvus_test=%3Cscript%3E" in captured["url"]

    _mock_page(monkeypatch, f"<html>{payload}</html>")
    assert dv.DOMValidator.validate_xss("http://example.test/", payload) == 1.0

    _mock_page(monkeypatch, "<html>&lt;script&gt;alert(1)&lt;/script&gt;</html>")
    assert dv.DOMValidator.validate_xss("http://example.test/", payload) == 0.5

    assert dv.DOMValidator.validate_xss("", payload) == 0.0
