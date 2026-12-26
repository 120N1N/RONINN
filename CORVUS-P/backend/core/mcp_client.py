"""
Minimal Model Context Protocol (MCP) client for Corvus.

Supports both transports used by MCP servers (including the Burp Suite
"MCP Server" extension):
  1. Streamable HTTP (POST JSON-RPC, JSON or SSE response, Mcp-Session-Id)
  2. Legacy HTTP+SSE (GET event stream -> `endpoint` event -> POST messages)

No third-party MCP SDK is required (only httpx).
"""
import json
import logging
import queue
import threading
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx

from backend.config import settings

logger = logging.getLogger("corvus.mcp")

PROTOCOL_VERSION = "2025-03-26"


class MCPError(Exception):
    pass


class _TransportError(Exception):
    pass


def parse_sse_events(lines) -> List[Dict[str, str]]:
    """Parse SSE lines into a list of {'event': ..., 'data': ...} events."""
    events: List[Dict[str, str]] = []
    event_name = "message"
    data_lines: List[str] = []
    for raw in lines:
        line = raw.rstrip("\r\n") if isinstance(raw, str) else raw.decode("utf-8", "replace").rstrip("\r\n")
        if line == "":
            if data_lines:
                events.append({"event": event_name, "data": "\n".join(data_lines)})
            event_name = "message"
            data_lines = []
            continue
        if line.startswith(":"):
            continue
        if line.startswith("event:"):
            event_name = line[len("event:"):].strip() or "message"
        elif line.startswith("data:"):
            data_lines.append(line[len("data:"):].lstrip())
    if data_lines:
        events.append({"event": event_name, "data": "\n".join(data_lines)})
    return events


def _is_jsonrpc_response(msg: Any) -> bool:
    return isinstance(msg, dict) and msg.get("jsonrpc") == "2.0" and ("result" in msg or "error" in msg)


class MCPClient:
    def __init__(self, url: str, headers: Optional[Dict[str, str]] = None, timeout: Optional[int] = None):
        self.url = (url or "").strip()
        self.extra_headers = {str(k): str(v) for k, v in (headers or {}).items() if str(k).strip()}
        self.timeout = timeout or settings.MCP_TIMEOUT
        self._next_id = 1
        self._session_id: Optional[str] = None
        self._protocol_version: Optional[str] = None
        self.transport: Optional[str] = None
        self.server_info: Dict[str, Any] = {}
        # Legacy SSE state
        self._sse_endpoint: Optional[str] = None
        self._sse_endpoint_ready = threading.Event()
        self._sse_stop = threading.Event()
        self._sse_thread: Optional[threading.Thread] = None
        self._sse_messages: "queue.Queue[dict]" = queue.Queue()
        self._sse_error: Optional[str] = None
        self._stream_client: Optional[httpx.Client] = None

    # ---------- helpers ----------
    def _base_headers(self, accept: str = "application/json, text/event-stream") -> Dict[str, str]:
        h = {"Content-Type": "application/json", "Accept": accept}
        h.update(self.extra_headers)
        if self._session_id:
            h["Mcp-Session-Id"] = self._session_id
        if self._protocol_version:
            h["MCP-Protocol-Version"] = self._protocol_version
        return h

    def _new_id(self) -> int:
        val = self._next_id
        self._next_id += 1
        return val

    def _validate_url(self) -> str:
        if not self.url:
            raise MCPError("URL MCP server wajib diisi.")
        parsed = urlparse(self.url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise MCPError("URL MCP server harus http:// atau https:// yang valid.")
        return self.url

    # ---------- Streamable HTTP ----------
    def _streamable_request(self, payload: dict, expect_response: bool = True) -> Optional[dict]:
        client = httpx.Client(timeout=self.timeout, follow_redirects=False, verify=True)
        try:
            res = client.post(self._validate_url(), headers=self._base_headers(), json=payload)
        except httpx.TimeoutException:
            raise _TransportError(f"Timeout saat menghubungi MCP server ({self.timeout}s).")
        except httpx.RequestError as exc:
            raise _TransportError(f"Gagal terhubung ke MCP server: {str(exc)[:200]}")
        finally:
            client.close()

        if res.status_code in (404, 405, 406, 415, 400) and not res.text.strip().startswith("{"):
            raise _TransportError(f"Streamable HTTP tidak didukung (HTTP {res.status_code}).")
        sid = res.headers.get("mcp-session-id")
        if sid:
            self._session_id = sid
        if res.status_code >= 400:
            raise _TransportError(f"MCP server merespons HTTP {res.status_code}: {res.text[:200]}")
        if not expect_response or res.status_code == 202 or not res.text.strip():
            return None

        ctype = (res.headers.get("content-type") or "").lower()
        req_id = payload.get("id")
        if "text/event-stream" in ctype:
            for ev in parse_sse_events(res.text.splitlines()):
                try:
                    msg = json.loads(ev["data"])
                except Exception:
                    continue
                if _is_jsonrpc_response(msg) and msg.get("id") == req_id:
                    return msg
            raise _TransportError("SSE response tidak berisi JSON-RPC result.")
        try:
            msg = res.json()
        except ValueError:
            raise _TransportError(f"Respons MCP bukan JSON: {res.text[:120]}")
        if isinstance(msg, list):
            for item in msg:
                if _is_jsonrpc_response(item) and item.get("id") == req_id:
                    return item
            raise _TransportError("Respons JSON-RPC batch tidak berisi result.")
        if not _is_jsonrpc_response(msg):
            raise _TransportError("Respons bukan JSON-RPC 2.0 yang valid.")
        return msg

    # ---------- Legacy HTTP+SSE ----------
    def _start_legacy_sse(self):
        self._sse_endpoint_ready.clear()
        self._sse_stop.clear()
        self._sse_error = None
        while not self._sse_messages.empty():
            try:
                self._sse_messages.get_nowait()
            except queue.Empty:
                break

        def reader():
            headers = {"Accept": "text/event-stream"}
            headers.update(self.extra_headers)
            try:
                self._stream_client = httpx.Client(timeout=httpx.Timeout(self.timeout, read=None), verify=True)
                with self._stream_client.stream("GET", self._validate_url(), headers=headers) as res:
                    if res.status_code != 200:
                        self._sse_error = f"GET SSE HTTP {res.status_code}"
                        self._sse_endpoint_ready.set()
                        return
                    event_name = "message"
                    data_lines: List[str] = []
                    for line in res.iter_lines():
                        if self._sse_stop.is_set():
                            break
                        line = line.rstrip("\r\n") if isinstance(line, str) else line.decode("utf-8", "replace").rstrip("\r\n")
                        if line == "":
                            if data_lines:
                                data = "\n".join(data_lines)
                                if event_name == "endpoint":
                                    self._sse_endpoint = urljoin(self.url, data.strip())
                                    self._sse_endpoint_ready.set()
                                else:
                                    try:
                                        msg = json.loads(data)
                                        if isinstance(msg, dict):
                                            self._sse_messages.put(msg)
                                    except Exception:
                                        pass
                            event_name = "message"
                            data_lines = []
                            continue
                        if line.startswith(":"):
                            continue
                        if line.startswith("event:"):
                            event_name = line[len("event:"):].strip() or "message"
                        elif line.startswith("data:"):
                            data_lines.append(line[len("data:"):].lstrip())
            except Exception as exc:
                self._sse_error = str(exc)[:200]
                self._sse_endpoint_ready.set()
            finally:
                if self._stream_client is not None:
                    try:
                        self._stream_client.close()
                    except Exception:
                        pass

        self._sse_thread = threading.Thread(target=reader, daemon=True)
        self._sse_thread.start()
        if not self._sse_endpoint_ready.wait(timeout=min(self.timeout, 10)):
            raise _TransportError("Timeout menunggu endpoint SSE dari MCP server.")
        if self._sse_error or not self._sse_endpoint:
            raise _TransportError(f"Legacy SSE gagal: {self._sse_error or 'endpoint event tidak ditemukan'}")

    def _legacy_post(self, payload: dict):
        headers = {"Content-Type": "application/json"}
        headers.update(self.extra_headers)
        try:
            res = httpx.post(self._sse_endpoint, headers=headers, json=payload, timeout=self.timeout, follow_redirects=False)
        except httpx.RequestError as exc:
            raise _TransportError(f"Gagal POST ke endpoint MCP: {str(exc)[:200]}")
        if res.status_code >= 400:
            raise _TransportError(f"Endpoint MCP merespons HTTP {res.status_code}: {res.text[:200]}")

    def _legacy_request(self, payload: dict, expect_response: bool = True) -> Optional[dict]:
        self._legacy_post(payload)
        if not expect_response:
            return None
        req_id = payload.get("id")
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            remaining = max(0.05, deadline - time.time())
            try:
                msg = self._sse_messages.get(timeout=min(remaining, 0.5))
            except queue.Empty:
                continue
            if _is_jsonrpc_response(msg) and msg.get("id") == req_id:
                return msg
        raise _TransportError(f"Timeout menunggu respons MCP untuk request id={req_id}.")

    # ---------- Protocol ----------
    def _check_result(self, msg: Optional[dict]) -> dict:
        if msg is None:
            raise MCPError("MCP server tidak mengembalikan respons.")
        if "error" in msg and msg["error"]:
            err = msg["error"]
            raise MCPError(f"MCP error {err.get('code', '')}: {err.get('message', err)}")
        return msg.get("result") or {}

    def _initialize(self, transport: str):
        payload = {
            "jsonrpc": "2.0",
            "id": self._new_id(),
            "method": "initialize",
            "params": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "corvus", "version": "1.0.0"},
            },
        }
        if transport == "streamable":
            msg = self._streamable_request(payload)
        else:
            self._start_legacy_sse()
            msg = self._legacy_request(payload)
        result = self._check_result(msg)
        self.server_info = {
            "protocolVersion": result.get("protocolVersion"),
            "serverInfo": result.get("serverInfo"),
            "capabilities": result.get("capabilities"),
        }
        if result.get("protocolVersion"):
            self._protocol_version = result["protocolVersion"]
        init_notif = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
        if transport == "streamable":
            self._streamable_request(init_notif, expect_response=False)
        else:
            self._legacy_request(init_notif, expect_response=False)

    def connect(self):
        errors = []
        for transport in ("streamable", "legacy"):
            self._session_id = None
            self._protocol_version = None
            self.transport = transport
            try:
                self._initialize(transport)
                return self
            except (_TransportError, MCPError) as exc:
                errors.append(f"{transport}: {exc}")
                if transport == "legacy":
                    self._stop_legacy()
        raise MCPError("Gagal terhubung ke MCP server. " + " | ".join(errors))

    def _request(self, payload: dict, expect_response: bool = True) -> Optional[dict]:
        if self.transport == "legacy":
            return self._legacy_request(payload, expect_response=expect_response)
        return self._streamable_request(payload, expect_response=expect_response)

    def list_tools(self) -> List[dict]:
        tools: List[dict] = []
        cursor = None
        for _ in range(20):  # pagination guard
            params = {"cursor": cursor} if cursor else {}
            msg = self._request({"jsonrpc": "2.0", "id": self._new_id(), "method": "tools/list", "params": params})
            result = self._check_result(msg)
            tools.extend(result.get("tools") or [])
            cursor = result.get("nextCursor")
            if not cursor:
                break
        return tools

    def call_tool(self, name: str, arguments: Optional[dict] = None) -> dict:
        msg = self._request({
            "jsonrpc": "2.0",
            "id": self._new_id(),
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        })
        return self._check_result(msg)

    def _stop_legacy(self):
        self._sse_stop.set()
        if self._stream_client is not None:
            try:
                self._stream_client.close()
            except Exception:
                pass

    def close(self):
        self._stop_legacy()


def format_tool_result(result: dict) -> str:
    """Convert MCP tools/call result content into plain text."""
    if not isinstance(result, dict):
        return str(result)
    parts: List[str] = []
    for item in result.get("content") or []:
        if isinstance(item, dict):
            if item.get("type") == "text" and item.get("text") is not None:
                parts.append(str(item["text"]))
            elif item.get("type") == "resource" and isinstance(item.get("resource"), dict):
                res = item["resource"]
                parts.append(str(res.get("text") or res.get("uri") or ""))
            else:
                parts.append(json.dumps(item, ensure_ascii=False))
        else:
            parts.append(str(item))
    if not parts and result.get("structuredContent") is not None:
        parts.append(json.dumps(result["structuredContent"], ensure_ascii=False, indent=2))
    return "\n".join(p for p in parts if p)
