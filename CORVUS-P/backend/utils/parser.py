import json
import logging
import re
from typing import List, Dict, Any

logger = logging.getLogger("corvus.parser")

class Parser:
    @staticmethod
    def parse_nuclei(output: str) -> List[Dict[str, Any]]:
        """Parses Nuclei JSON output lines."""
        results = []
        for line_idx, line in enumerate(output.strip().split('\n')):
            if not line: continue
            try:
                data = json.loads(line)
                # Ensure endpoint is extracted from matched-at or template-id
                endpoint = data.get("matched-at") or data.get("url", "/")
                results.append({
                    "type": data.get("template-id"),
                    "severity": data.get("info", {}).get("severity", "info").lower(),
                    "source": "nuclei",
                    "endpoint": endpoint,
                    "raw": data,
                    "confidence": 1.0,
                    "adapter_version": "nuclei-jsonl-adapter/1.0",
                    "parsing_status": "PARSED",
                    "raw_scanner_reference": {
                        "tool": "nuclei",
                        "line_index": line_idx,
                        "matched_at": endpoint,
                        "template_id": data.get("template-id"),
                    },
                })
            except json.JSONDecodeError:
                continue
        return results

    @staticmethod
    def parse_subfinder(output: str) -> List[str]:
        """Parses subfinder output (list of domains)."""
        return [line.strip() for line in output.strip().split('\n') if line.strip()]

    @staticmethod
    def parse_httpx(output: str) -> List[Dict[str, str]]:
        """Parses httpx JSON output."""
        results = []
        for line in output.strip().split('\n'):
            if not line: continue
            try:
                data = json.loads(line)
                results.append({
                    "url": data.get("url"),
                    "title": data.get("title"),
                    "status_code": data.get("status_code"),
                    "host": data.get("host")
                })
            except json.JSONDecodeError:
                continue
        return results
    
    @staticmethod
    def parse_dalfox(output: str) -> List[Dict[str, Any]]:
        """Parses Dalfox output (expecting JSON per line or simple text)."""
        results = []
        for line_idx, line in enumerate(output.strip().split('\n')):
            if not line: continue
            if '"type":"vulnerability"' in line: # Dalfox JSON format
                try:
                    data = json.loads(line)
                    endpoint = data.get("url")
                    results.append({
                        "type": "xss",
                        "name": "Cross-Site Scripting (XSS)",
                        "severity": "HIGH",
                        "source": "dalfox",
                        "endpoint": endpoint,
                        "location": endpoint,
                        "payload": data.get("payload") or data.get("poc") or "",
                        "raw": data,
                        "confidence": 1.0,
                        "adapter_version": "dalfox-json-text-adapter/1.0",
                        "parsing_status": "PARSED",
                        "raw_scanner_reference": {
                            "tool": "dalfox",
                            "line_index": line_idx,
                            "endpoint": endpoint,
                            "format": "json",
                        },
                    })
                except Exception: continue
            elif "[POC]" in line: # Dalfox text format
                # Example: [POC][G][V] http://target.com/page?q=...
                parts = line.split(" ")
                url = parts[-1] if parts else "unknown"
                results.append({
                    "type": "xss",
                    "name": "Cross-Site Scripting (XSS)",
                    "severity": "HIGH",
                    "source": "dalfox",
                    "endpoint": url,
                    "location": url,
                    "raw": line,
                    "confidence": 0.9,
                    "adapter_version": "dalfox-json-text-adapter/1.0",
                    "parsing_status": "PARSED",
                    "raw_scanner_reference": {
                        "tool": "dalfox",
                        "line_index": line_idx,
                        "endpoint": url,
                        "format": "text",
                    },
                })
        return results

    @staticmethod
    def parse_ffuf_json(output: str) -> List[Dict[str, Any]]:
        """Parses FFuf JSON output (either a JSON string or a path to the -o file)."""
        results = []
        data = None
        if output:
            try:
                data = json.loads(output)
            except (json.JSONDecodeError, TypeError):
                try:
                    if isinstance(output, str) and re.search(r'\.json$', output.strip(), re.IGNORECASE):
                        with open(output.strip(), 'r', encoding='utf-8') as fh:
                            data = json.load(fh)
                except Exception:
                    data = None
        if not isinstance(data, dict):
            return results
        for item_idx, item in enumerate(data.get('results') or []):
            endpoint = item.get('url') or item.get('input', {}).get('FUZZ')
            if not endpoint:
                continue
            status = item.get('status')
            # Status 401/403/301/302 alone is not proof of exposure; severity is
            # kept neutral and validation_status is assigned by the evidence engine.
            severity = 'MEDIUM' if status in (401, 403) else 'LOW'
            finding = {
                'type': 'directory_discovery',
                'name': 'Exposed Directory or File',
                'severity': severity,
                'source': 'ffuf',
                'endpoint': endpoint,
                'location': endpoint,
                'status_code': status,
                'http_status': status,
                'length': item.get('length'),
                'raw': item,
                'confidence': 0.8,
                'adapter_version': 'ffuf-json-adapter/1.1',
                'parsing_status': 'PARSED',
                'raw_scanner_reference': {
                    'tool': 'ffuf',
                    'result_index': item_idx,
                    'url': endpoint,
                    'status': status,
                    'length': item.get('length'),
                    'position': item.get('position'),
                },
            }
            redirect = item.get('redirectlocation') or item.get('redirect')
            if redirect:
                finding['redirect'] = redirect
            if item.get('content-type'):
                finding['content_type'] = item.get('content-type')
            results.append(finding)
        return results

    @staticmethod
    def parse_sqlmap(output: str, endpoint: str = '', payload: str = '') -> List[Dict[str, Any]]:
        """Parses SQLMap console output for confirmed injectable parameters."""
        results = []
        if not output:
            return results
        vulnerable = 'is vulnerable' in output.lower() or ('Parameter:' in output and 'Type:' in output)
        if not vulnerable:
            return results
        param_match = re.search(r'Parameter:\s*([^\s(]+)', output, re.IGNORECASE)
        type_match = re.search(r'Type:\s*([^\n]+)', output, re.IGNORECASE)
        param_name = param_match.group(1) if param_match else ''
        results.append({
            'type': 'sql_injection',
            'name': 'SQL Injection',
            'severity': 'HIGH',
            'source': 'sqlmap',
            'endpoint': endpoint,
            'location': endpoint,
            'parameter': param_name,
            'payload': payload,
            'description': f"SQLMap confirmed injection. Type: {type_match.group(1).strip() if type_match else 'unknown'}",
            'raw': output[-4000:],
            'confidence': 0.95,
            'adapter_version': 'sqlmap-text-adapter/1.0',
            'parsing_status': 'PARSED',
            'raw_scanner_reference': {
                'tool': 'sqlmap',
                'endpoint': endpoint,
                'parameter': param_name,
                'output_excerpt_chars': min(4000, len(output)),
            },
        })
        return results

    @staticmethod
    def parse_loxs(output: str, base_url: str = '') -> List[Dict[str, Any]]:
        """Best-effort parser for Loxs text output; ignores lines without a finding marker."""
        results = []
        if not output:
            return results
        for line_idx, raw_line in enumerate(output.splitlines()):
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()
            if not any(marker in low for marker in ('[vuln', 'vulnerable', '[+]', 'found')):
                continue
            url_match = re.search(r'https?://\S+', line)
            endpoint = url_match.group(0).rstrip('.,;') if url_match else base_url
            vuln_type = 'open_redirect' if 'redirect' in low else (
                'xss' if 'xss' in low else ('lfi' if 'lfi' in low else (
                    'sql_injection' if 'sql' in low else 'parameter_injection')))
            param_match = re.search(r'param(?:eter)?\s*[=:]\s*([^\s;,\)]+)', line, re.IGNORECASE)
            payload_match = re.search(r"payload\s*[=:]\s*['\"]?([^'\";\)]+)", line, re.IGNORECASE)
            finding = {
                'type': vuln_type,
                'name': vuln_type.replace('_', ' ').title(),
                'severity': 'HIGH' if vuln_type in ('xss', 'sql_injection', 'lfi') else 'MEDIUM',
                'source': 'loxs',
                'endpoint': endpoint,
                'location': endpoint,
                'description': line[:500],
                'raw': line,
                'confidence': 0.7,
                'adapter_version': 'loxs-text-adapter/1.1',
                'parsing_status': 'PARSED',
                'raw_scanner_reference': {
                    'tool': 'loxs',
                    'line_index': line_idx,
                    'line_excerpt': line[:200],
                },
            }
            if param_match:
                finding['parameter'] = param_match.group(1)
            if payload_match:
                finding['payload'] = payload_match.group(1)
            results.append(finding)
        return results
