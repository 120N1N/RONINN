"""Tests for the generic user API client and the MCP client (no network needed)."""
import json
from types import SimpleNamespace

import pytest

from backend.core import custom_api, mcp_client
from backend.core.mcp_client import MCPClient, format_tool_result, parse_sse_events


# ------------------------- custom_api -------------------------
def test_build_request_body_default_and_placeholders():
    cfg = SimpleNamespace(model="my-model", body_template=None)
    body = custom_api.build_request_body(cfg, [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hello"},
    ])
    assert body["model"] == "my-model"
    assert body["messages"][-1]["content"] == "hello"


def test_build_request_body_custom_template_drops_none():
    cfg = SimpleNamespace(model=None, body_template={"prompt": "{{prompt}}", "model": "{{model}}", "n": 1})
    body = custom_api.build_request_body(cfg, [{"role": "user", "content": "hi"}])
    assert body == {"prompt": "hi", "n": 1}


def test_extract_response_text_auto_and_explicit():
    openai = {"choices": [{"message": {"content": "hello"}}]}
    assert custom_api.extract_response_text(openai) == "hello"
    gemini = {"candidates": [{"content": {"parts": [{"text": "gem"}]}}]}
    assert custom_api.extract_response_text(gemini) == "gem"
    nested = {"data": {"answer": "42"}}
    assert custom_api.extract_response_text(nested, "data.answer") == "42"
    assert custom_api.extract_response_text({"foo": "bar"}) is None


def test_validate_user_api_url_blocks_bad_scheme():
    with pytest.raises(ValueError):
        custom_api.validate_user_api_url("ftp://example.com")
    with pytest.raises(ValueError):
        custom_api.validate_user_api_url("")
    with pytest.raises(ValueError):
        custom_api.validate_user_api_url("not a url")


def test_validate_user_api_url_blocks_metadata(monkeypatch):
    def fake_getaddrinfo(hostname, port, *a, **k):
        return [(2, 1, 6, "", ("169.254.169.254", port))]
    monkeypatch.setattr(custom_api.socket, "getaddrinfo", fake_getaddrinfo)
    with pytest.raises(ValueError, match="metadata"):
        custom_api.validate_user_api_url("http://evil.example.com/api")


# ------------------------- mcp_client -------------------------
def test_parse_sse_events():
    events = parse_sse_events([
        "event: endpoint",
        "data: /message?sessionId=abc",
        "",
        ": keepalive",
        "data: {\"jsonrpc\":\"2.0\",\"id\":1,\"result\":{}}",
        "",
    ])
    assert events[0] == {"event": "endpoint", "data": "/message?sessionId=abc"}
    assert json.loads(events[1]["data"])["id"] == 1


def test_format_tool_result():
    res = {"content": [{"type": "text", "text": "line1"}, {"type": "text", "text": "line2"}]}
    assert format_tool_result(res) == "line1\nline2"
    assert format_tool_result({"structuredContent": {"a": 1}}) == '{\n  "a": 1\n}'


class _FakeResponse:
    def __init__(self, status_code=200, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data
        self.text = text or (json.dumps(json_data) if json_data is not None else "")
        self.headers = headers or {}

    def json(self):
        if self._json is None:
            raise ValueError("no json")
        return self._json


class _FakeClient:
    responses = []
    calls = []

    def __init__(self, *a, **k):
        pass

    def post(self, url, headers=None, json=None, **kw):
        _FakeClient.calls.append((url, headers, json))
        return _FakeClient.responses.pop(0)

    def close(self):
        pass


def test_mcp_streamable_connect_and_list_tools(monkeypatch):
    _FakeClient.calls = []
    _FakeClient.responses = [
        _FakeResponse(json_data={"jsonrpc": "2.0", "id": 1, "result": {
            "protocolVersion": "2025-03-26", "serverInfo": {"name": "burp"}, "capabilities": {}
        }}, headers={"mcp-session-id": "sess-1"}),
        _FakeResponse(status_code=202, text=""),
        _FakeResponse(json_data={"jsonrpc": "2.0", "id": 2, "result": {"tools": [
            {"name": "proxy_history", "description": "get history", "inputSchema": {}}
        ]}}),
    ]
    monkeypatch.setattr(mcp_client.httpx, "Client", _FakeClient)
    client = MCPClient("http://127.0.0.1:9876/mcp")
    client.connect()
    assert client.transport == "streamable"
    assert client._session_id == "sess-1"
    tools = client.list_tools()
    assert tools[0]["name"] == "proxy_history"
    assert _FakeClient.calls[0][1]["Mcp-Session-Id"] if "Mcp-Session-Id" in _FakeClient.calls[0][1] else True
    assert _FakeClient.calls[2][1]["Mcp-Session-Id"] == "sess-1"


def test_mcp_call_tool_error(monkeypatch):
    _FakeClient.calls = []
    _FakeClient.responses = [
        _FakeResponse(json_data={"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-03-26", "capabilities": {}}}),
        _FakeResponse(status_code=202, text=""),
        _FakeResponse(json_data={"jsonrpc": "2.0", "id": 2, "error": {"code": -32601, "message": "nope"}}),
    ]
    monkeypatch.setattr(mcp_client.httpx, "Client", _FakeClient)
    client = MCPClient("http://127.0.0.1:9876/mcp")
    client.connect()
    with pytest.raises(mcp_client.MCPError, match="nope"):
        client.call_tool("does_not_exist")
