import hashlib
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from backend.db import models

class Normalizer:
    @staticmethod
    def normalize_severity(severity: str) -> str:
        from backend.core.owasp import OWASP_SEVERITY_MAP
        s = severity.lower().strip()
        return OWASP_SEVERITY_MAP.get(s, "Informational")

    @staticmethod
    def generate_finding_hash(finding: Dict[str, Any]) -> str:
        """Generates a hash to identify duplicate findings."""
        # Significant fields: endpoint, type, source/parameter
        raw_endpoint = finding.get("endpoint") or finding.get("location", "")
        endpoint = raw_endpoint.rstrip("/").lower()
        vuln_type = str(finding.get("type") or finding.get("name", "")).lower().replace(" ", "_")
        
        # Kanonikalisasi tipe temuan yang ekuivalen untuk mencegah duplikasi lintas modul
        if "security_header" in vuln_type or "missing_header" in vuln_type:
            vuln_type = "missing_security_headers"
        elif "clickjacking" in vuln_type:
            vuln_type = "clickjacking"
        elif "cors" in vuln_type:
            vuln_type = "cors_misconfiguration"
        elif "rate_limit" in vuln_type:
            vuln_type = "rate_limiting"
        elif vuln_type in ("exposed_directory_or_file", "directory_discovery", "directory_listing"):
            vuln_type = "directory_discovery"
        elif vuln_type in ("insecure_cookie_attributes", "cookie_security"):
            vuln_type = "cookie_security"

        param = str(finding.get("parameter") or "").strip().lower()
        data = f"{endpoint}|{vuln_type}|{param}"
        return hashlib.sha256(data.encode()).hexdigest()

    @staticmethod
    def deduplicate(findings: List[Dict[str, Any]], db: Session = None, scan_id: str = None) -> List[Dict[str, Any]]:
        import os
        import json
        
        caido_profile = {}
        if scan_id:
            profile_path = os.path.join("tools_output", str(scan_id), "caido_profile.json")
            if os.path.exists(profile_path):
                try:
                    with open(profile_path, "r") as pf:
                        caido_profile = json.load(pf)
                except Exception as e:
                    print(f"[-] Normalizer: Error loading caido profile: {str(e)}")

        unique_findings = {}
        for f in findings:
            f_hash = Normalizer.generate_finding_hash(f)
            if f_hash not in unique_findings:
                f["severity"] = Normalizer.normalize_severity(f.get("severity", "INFO"))
                f["name"] = f.get("name") or f.get("type", "Identified Vulnerability")
                f["type"] = f.get("type") or f.get("name", "vulnerability")
                f["location"] = f.get("location") or f.get("endpoint", "/")
                f["endpoint"] = f.get("endpoint") or f.get("location", "/")
                if not f.get("id"):
                    import uuid
                    f["id"] = f"COR-{uuid.uuid4().hex[:6].upper()}"
                if not f.get("tools_detected"):
                    f["tools_detected"] = Normalizer._source_tokens(f)
                if "consensus_count" not in f:
                    f["consensus_count"] = len(f.get("tools_detected") or [])
                if not f.get("owasp_code") or not f.get("category"):
                    from backend.core.owasp import map_to_owasp
                    owasp_data = map_to_owasp(f["type"])
                    f["owasp_code"] = f.get("owasp_code") or owasp_data.get("code", "A00:2021")
                    f["category"] = f.get("category") or owasp_data.get("name", "General Vulnerability")
                
                # Enrich with Caido profile features
                endpoint = f.get("endpoint") or f.get("location", "")
                profile = caido_profile.get(endpoint)
                if not profile and endpoint:
                    clean_endpoint = endpoint.split("?")[0].rstrip("/")
                    for k, v in caido_profile.items():
                        if k.split("?")[0].rstrip("/") == clean_endpoint:
                            profile = v
                            break
                            
                provenance = "UNKNOWN"
                evidence_source = "unknown"
                profile_source = "missing"
                if profile:
                    profile_source = str(profile.get("source") or "unknown").strip().lower()
                    if profile_source in ("caido", "caido_cli", "caido-cli", "http_telemetry", "actual"):
                        provenance = "ACTUAL_TELEMETRY"
                        evidence_source = f"caido_profile:{profile_source}"
                    elif profile_source == "heuristic":
                        provenance = "HEURISTIC_PROFILE"
                        evidence_source = "caido_profile:heuristic"
                    else:
                        provenance = "UNKNOWN"
                        evidence_source = f"caido_profile:{profile_source}"
                else:
                    # Backward-compatible placeholders. These values are NOT evidence
                    # and are explicitly marked as placeholder provenance.
                    profile = {
                        "request_verb": "GET",
                        "param_count": 0,
                        "auth_headers_present": 0,
                        "content_type": "other",
                        "response_size_mean": 1000.0,
                        "response_size_std": 100.0,
                        "status_codes_seen": [200],
                        "endpoint_depth": max(1, len([p for p in endpoint.split("/") if p]) - 2 if "://" in endpoint else len([p for p in endpoint.split("/") if p]))
                    }
                    profile_source = "placeholder_default"
                    provenance = "PLACEHOLDER_DEFAULT"
                    evidence_source = "placeholder_default"

                f["caido_request_verb"] = profile.get("request_verb", "GET")
                f["caido_param_count"] = profile.get("param_count", 0)
                f["caido_auth_headers_present"] = profile.get("auth_headers_present", 0)
                f["caido_content_type"] = profile.get("content_type", "other")
                f["caido_response_size_mean"] = profile.get("response_size_mean", 1000.0)
                f["caido_response_size_std"] = profile.get("response_size_std", 100.0)
                f["caido_status_codes_seen"] = profile.get("status_codes_seen", [200])
                f["caido_endpoint_depth"] = profile.get("endpoint_depth", 1)
                f["caido_profile_source"] = profile_source
                f["caido_evidence_is_placeholder"] = provenance == "PLACEHOLDER_DEFAULT"
                f["evidence_source"] = evidence_source
                f["evidence_provenance"] = provenance

                # Deduplication semantics are separated explicitly:
                # - is_duplicate: this canonical output record absorbed at least
                #   one duplicate within the same scan.
                # - duplicate_candidate: matches a previous scan fingerprint, but
                #   is NOT yet proven to be the same finding/evidence.
                # - duplicate_group_id / canonical_finding_id: within-scan group.
                # - deduplication_status: UNIQUE / CROSS_SCAN_CANDIDATE /
                #   CANONICAL_WITH_DUPLICATES.
                f["is_duplicate"] = False
                f["duplicate_candidate"] = False
                f["duplicate_group_id"] = None
                f["canonical_finding_id"] = f.get("id")
                f["deduplication_status"] = "UNIQUE"
                f["duplicate_group_size"] = 1
                f["duplicate_source_ids"] = []

                if db and scan_id:
                    fingerprint = db.query(models.VulnerabilityFingerprint).filter(
                        models.VulnerabilityFingerprint.fingerprint == f_hash
                    ).first()

                    if fingerprint:
                        if fingerprint.last_seen_scan_id != scan_id:
                            # Same fingerprint as a previous scan: candidate only,
                            # not a confirmed duplicate (evidence not compared).
                            f["duplicate_candidate"] = True
                            f["original_scan_id"] = fingerprint.first_seen_scan_id
                            f["canonical_scan_id"] = fingerprint.first_seen_scan_id
                            f["canonical_finding_id"] = None
                            f["deduplication_status"] = "CROSS_SCAN_CANDIDATE"
                            fingerprint.last_seen_scan_id = scan_id
                    else:
                        new_fp = models.VulnerabilityFingerprint(
                            fingerprint=f_hash,
                            first_seen_scan_id=scan_id,
                            last_seen_scan_id=scan_id
                        )
                        db.add(new_fp)

                unique_findings[f_hash] = f
            else:
                # Gabungkan metadata konsensus lintas scanner tanpa mengubah
                # source utama yang ditampilkan pada tabel temuan.
                existing = unique_findings[f_hash]
                combined = existing.get("tools_detected") or []
                if not isinstance(combined, list):
                    combined = [str(combined)]
                for token in Normalizer._source_tokens(f):
                    if token not in combined:
                        combined.append(token)
                existing["tools_detected"] = combined
                existing["consensus_count"] = len(combined)
                # Within-scan duplicate: record group and canonical identity.
                existing["duplicate_group_id"] = f"DUP-{f_hash[:12].upper()}"
                existing["duplicate_group_size"] = int(existing.get("duplicate_group_size") or 1) + 1
                existing["is_duplicate"] = True
                source_ids = existing.setdefault("duplicate_source_ids", [])
                if f.get("id") and f.get("id") != existing.get("id") and f.get("id") not in source_ids:
                    source_ids.append(f.get("id"))
                if existing.get("deduplication_status") in ("UNIQUE", None):
                    existing["deduplication_status"] = "CANONICAL_WITH_DUPLICATES"
                # Pertahankan bukti mentah yang tersedia dari scanner mana pun tanpa
                # mengarang data. Hanya field yang benar-benar ada yang diisi.
                for fill_key in (
                    "payload", "evidence", "raw", "caido_response_size_mean",
                    "raw_request", "raw_response", "response_headers",
                    "raw_response_headers", "set_cookie", "baseline",
                    "soft_404_baseline", "dom_validation", "http_status",
                    "status_code", "redirect", "length", "reflection_context",
                    "access_control_test", "xxe_proof", "rate_limit_test",
                ):
                    if f.get(fill_key) not in (None, "", {}, []) and existing.get(fill_key) in (None, "", {}, []):
                        existing[fill_key] = f[fill_key]

        if db:
            db.commit()

        return list(unique_findings.values())

    @staticmethod
    def _source_tokens(finding: Dict[str, Any]) -> List[str]:
        import re as _re
        raw_parts = []
        for key in ("tools_detected", "tools", "source"):
            val = finding.get(key)
            if isinstance(val, (list, tuple, set)):
                raw_parts.extend(str(x) for x in val)
            elif val:
                raw_parts.extend(_re.split(r"[,;/|+]", str(val)))
        tokens = []
        for part in raw_parts:
            token = part.strip().lower()
            if token and token not in ("unknown", "none", "n/a", "null") and token not in tokens:
                tokens.append(token)
        return tokens
