import time
import random
import uuid
import json
import os
try:
    import numpy as np
except ImportError:
    np = None
from datetime import datetime
from sqlalchemy.orm import Session
from backend.db.database import SessionLocal
from backend.db import models
from backend.utils.normalizer import Normalizer
from backend.core import vuln_custom, jssecret
from backend.config import settings
from backend.core.owasp import map_to_owasp
from backend.utils.executor import Executor
from backend.core.VulnCore import VulnManager
from backend.core.llm_providers import call_llm, is_llm_refusal
from backend.core.custom_api import call_llm_for_user
from backend.core.memory import MemoryController
from backend.utils.parser import Parser
from backend.core.ai_brain_advisor import AIBrainAdvisor
from backend.core.ai_brain import AIBrainValidator
from backend.core.ai_verdict import (
    classify_llm_verdict,
    count_validation_states,
    count_verdicts,
)
import json

class Orchestrator:
    def __init__(self):
        # Basis data simulasi diperluas (Revision 4)
        self.owasp_db = {
            "broken_access_control": [
                "/api/v1/user/settings",
                "/admin/dashboard",
                "/reports/private/101",
                "/?file=../../etc/passwd"
            ],
            "injection": [
                "/login (SQLi)",
                "/search?q=<script>alert(1)</script>",
                "/api/v1/order?id=1' OR '1'='1",
                "/auth/reset-password"
            ],
            "cryptographic_failures": [
                "/config/secrets.json",
                "/api/v1/debug/token",
                "/.env",
                "/backup/db.sql"
            ],
            "security_misconfiguration": [
                "/server-status",
                "/phpinfo.php",
                "/.git/HEAD",
                "/wp-config.php.bak"
            ],
            "ssrf": [
                "/api/proxy?url=http://169.254.169.254/latest/meta-data/",
                "/webhook?target=http://localhost:8080",
                "/image?src=http://internal.service.local"
            ]
        }

    def run_scan(self, scan_id: str, target: str, mode: str):
        db = SessionLocal()
        scan = None
        scan_started = time.perf_counter()
        try:
            scan = db.query(models.Scan).filter(models.Scan.id == scan_id).first()
            if not scan: return

            scan.status = "RUNNING"
            scan.current_step = "INITIALIZING CORE ENGINE"
            scan.progress = 5
            scan.tool_outputs = {}
            if not scan.logs:
                scan.logs = []
            db.commit()

            def emit_log(msg: str):
                ts = datetime.utcnow().strftime("%H:%M:%S")
                line = f"[{ts}] {msg}"
                print(line)
                try:
                    if scan:
                        curr = list(scan.logs or [])
                        curr.append(line)
                        if len(curr) > 600:
                            curr = curr[-600:]
                        scan.logs = curr
                        db.commit()
                except Exception:
                    pass
                try:
                    from backend.api.websocket import broadcast_scan_log_sync
                    broadcast_scan_log_sync(scan_id, line)
                except Exception:
                    pass

            def sync_findings(raw_list):
                try:
                    if scan and raw_list:
                        deduped = Normalizer.deduplicate(list(raw_list), db=db, scan_id=scan_id)
                        scan.findings = deduped
                        db.commit()
                except Exception as sync_e:
                    print(f"[-] Intermediate sync error: {sync_e}")

            emit_log(f"=== CORVUS SCAN ENGINE STARTED ===")
            emit_log(f"[*] Target: {target} | Mode: {mode.upper()} | ID: {scan_id[:8]}")

            # Phase 0: SECURITY VALIDATION (Anti-SSRF & Anti-Command Injection)
            try:
                from backend.utils.security import SecurityValidator
                target = SecurityValidator.validate_target(target)
                emit_log(f"[✓] Phase 0: Target security & Anti-SSRF validation passed ({target})")
            except ValueError as security_err:
                scan.status = "FAILED"
                scan.current_step = f"ABORTED: {str(security_err)}"
                scan.findings = []
                db.commit()
                emit_log(f"[!] SCAN ABORTED: {str(security_err)}")
                return

            time.sleep(0.5)

            # --- AI-BRAIN PRE-SCAN ADVISOR ---
            emit_log("[*] Phase 0.5: AI-BRAIN PRE-SCAN ADVISOR")
            advisor_recommendations = {}
            if mode in ["deep", "full"]:
                try:
                    adv_prompt = AIBrainAdvisor.build_advisor_prompt(target, mode)
                    messages = [{"role": "system", "content": adv_prompt}, {"role": "user", "content": f"Rekomendasikan tools untuk {target}"}]
                    adv_resp = call_llm_for_user(db, scan.user_id, messages)
                    
                    if "result" in adv_resp:
                        content_str = adv_resp["result"]
                        if "```json" in content_str:
                            json_str = content_str.split("```json")[1].split("```")[0].strip()
                            advisor_recommendations = json.loads(json_str)
                        elif "{" in content_str:
                            json_str = content_str[content_str.find("{"):content_str.rfind("}")+1]
                            advisor_recommendations = json.loads(json_str)
                    
                    emit_log(f"    [AI-Brain] Recommended tools: {advisor_recommendations.get('recommended_tools', [])}")
                    emit_log(f"    [AI-Brain] Reasoning: {advisor_recommendations.get('reasoning', '')[:100]}...")
                except Exception as adv_err:
                    emit_log(f"    [AI-Brain] [!] Error during advisor phase: {adv_err}")
            else:
                emit_log(f"    [AI-Brain] Mode '{mode}' does not require pre-scan advisor. Continuing...")

            # Phase 1: RECONNAISSANCE
            if mode == "quick":
                emit_log("[*] Phase 1: Reconnaissance skipped (Quick mode)")
                scan.current_step = "RECONNAISSANCE: SKIPPED (QUICK)"
                scan.progress = 20
                db.commit()
            else:
                emit_log(f"[*] Phase 1: RECONNAISSANCE & ASSET DISCOVERY on {target}")
                scan.current_step = "RECONNAISSANCE: DNS & WHOIS LOOKUP"
                scan.progress = 10
                db.commit()
                
                try:
                    from backend.core.recon import run_recon
                    emit_log(f"    [recon] Running full reconnaissance on {target}...")
                    recon_data = run_recon(target)
                    scan.recon = recon_data
                    
                    # Log summary
                    ip_addr = recon_data.get("tested_address", "—")
                    open_ports = len(recon_data.get("ports", {}).get("list", []))
                    whois_reg = recon_data.get("whois", {}).get("registrar", "—")
                    ping_loss = recon_data.get("ping", {}).get("loss", "—")
                    
                    emit_log(f"    [recon] DNS Resolved: {ip_addr}")
                    emit_log(f"    [recon] WHOIS Registrar: {whois_reg}")
                    emit_log(f"    [recon] Ping Loss: {ping_loss}")
                    emit_log(f"    [recon] Open Ports: {open_ports}")
                    
                    scan.current_step = "RECONNAISSANCE: COMPLETE"
                    scan.progress = 20
                    db.commit()
                except Exception as recon_err:
                    emit_log(f"    [recon] [!] Recon error: {recon_err}")
                    scan.recon = {"error": str(recon_err)}
                    scan.current_step = "RECONNAISSANCE: PARTIAL (ERROR)"
                    scan.progress = 20
                    db.commit()

            
            # Phase 2: DISCOVERY (GO KATANA DENGAN PYTHON NATIVE FALLBACK)
            base_url = target if target.startswith("http") else f"http://{target}"
            emit_log(f"[*] Phase 2: DISCOVERY & ROUTE ENUMERATION on {base_url}")
            scan.current_step = "DISCOVERY: URL & ENDPOINT ENUMERATION"
            scan.progress = 40
            db.commit()
            time.sleep(0.5)
            
            import shutil
            discovered = [base_url]
            katana_installed = bool(shutil.which("katana"))
            
            if katana_installed:
                try:
                    katana_depth = "1" if mode == "quick" else ("3" if mode in ["deep", "full"] else "2")
                    katana_crawl_dur = "25s" if mode == "quick" else ("90s" if mode in ["deep", "full"] else "45s")
                    katana_cmd = [
                        "katana", "-u", base_url, "-silent",
                        "-depth", katana_depth,
                        "-crawl-duration", katana_crawl_dur,
                        "-timeout", "5",
                        "-field-scope", "fqdn",
                        "-concurrency", "10",
                        "-rate-limit", "40"
                    ]
                    emit_log(f"    [discovery:Katana] Running Katana (depth {katana_depth}, max {katana_crawl_dur}) on {base_url}...")
                    katana_timeout_secs = 35 if mode == "quick" else (100 if mode in ["deep", "full"] else 55)
                    katana_out = Executor.run(katana_cmd, timeout=katana_timeout_secs, scan_id=scan_id, tool_name="katana")
                    if katana_out:
                        for line in katana_out.strip().split('\n'):
                            line_str = line.strip()
                            if line_str and line_str.startswith("http") and line_str not in discovered:
                                discovered.append(line_str)
                    emit_log(f"    [discovery:Katana] Discovered {len(discovered)} endpoints/routes.")
                    scan.tool_outputs["Asset & Route Discovery"] = {
                        "status": "Sukses (Go Katana)",
                        "summary": f"{len(discovered)} Endpoint Ditemukan via Katana",
                        "log_path": f"/api/scans/{scan_id}/tools/katana/log"
                    }
                except Exception as e:
                    emit_log(f"    [!] Katana discovery notice: {e}. Falling back to native crawler.")

            # Fallback jika Katana tidak terpasang ATAU Katana tidak berhasil menemukan rute (hanya root)
            if len(discovered) <= 1:
                emit_log(f"    [discovery:Crawler] Running Native Python Web Crawler for {base_url}...")
                try:
                    import re
                    import requests
                    from urllib.parse import urljoin, urlparse
                    
                    target_host = urlparse(base_url).netloc
                    # Probing direct endpoint standar dan direktori umum
                    common_paths = [
                        "/robots.txt", "/sitemap.xml", "/login", "/admin", "/administrator",
                        "/api", "/api/v1", "/api/v2", "/swagger", "/docs", "/config.json"
                    ]
                    for path in common_paths:
                        discovered.append(urljoin(base_url, path))
                    
                    resp = requests.get(base_url, timeout=6, verify=False, allow_redirects=True)
                    if resp.status_code == 200:
                        hrefs = re.findall(r'(?:href|src|action)=["\']([^"\']+)["\']', resp.text, re.IGNORECASE)
                        max_links = 15 if mode == "quick" else (60 if mode in ["deep", "full"] else 30)
                        for h in hrefs:
                            if h.startswith(('#', 'javascript:', 'mailto:')): continue
                            full_url = urljoin(base_url, h)
                            if urlparse(full_url).netloc == target_host and full_url not in discovered:
                                discovered.append(full_url)
                                if len(discovered) >= max_links:
                                    break
                    emit_log(f"    [discovery:Crawler] Discovered {len(discovered)} endpoints via native crawler.")
                    scan.tool_outputs["Asset & Route Discovery"] = {
                        "status": "Sukses (Python Crawler)",
                        "summary": f"{len(discovered)} Endpoint Ditemukan via Native Crawler",
                        "log_path": None
                    }
                except Exception as py_crawl_err:
                    emit_log(f"    [!] Python crawler error: {py_crawl_err}")
                    scan.tool_outputs["Asset & Route Discovery"] = {
                        "status": "Parsial",
                        "summary": f"{len(discovered)} Endpoint Dasar",
                        "log_path": None
                    }
                        
            # Klasifikasi Rute: Pisahkan endpoint aplikasi dinamis dengan static assets (JS, CSS, images, dll)
            from backend.utils.asset_helper import classify_discovered_urls, is_static_asset
            dynamic_endpoints, discovered_js_assets, other_static_assets = classify_discovered_urls(discovered)
            emit_log(f"    [discovery:AssetClassification] Discovered: {len(dynamic_endpoints)} app/API routes, {len(discovered_js_assets)} JavaScript assets, {len(other_static_assets)} static files.")

            # Execute Caido passive profile / heuristic metadata approximation
            emit_log(f"    [caido] Generating passive traffic profiles for {len(discovered)} endpoints...")
            from backend.utils.caido_profiler import get_profiler
            profiler = get_profiler()
            profiler.run_passive_profile(scan_id, target, discovered)
            emit_log(f"    [caido] Passive profile generated.")

            raw_findings = []
            base_url = target if target.startswith("http") else f"http://{target}"

            # Phase 3: EXTERNAL SECURITY TOOLS (GO ENGINE)
            if mode == "quick":
                emit_log("[*] Phase 3: External tools scan skipped (Quick mode)")
                scan.current_step = "VULN SCANNING: SKIPPED (QUICK)"
                scan.progress = 60
                db.commit()
            else:
                emit_log("[*] Phase 3: EXTERNAL SECURITY TOOLS SCANNING (Nuclei / Dalfox / Loxs / FFuf / SQLMap)")
                from backend.utils.asset_helper import is_static_asset
                missing_tools = []
                for t in ["nuclei", "dalfox", "loxs", "ffuf", "sqlmap"]:
                    if not shutil.which(t):
                        missing_tools.append(t)

                scan.current_step = "VULNERABILITY SCANNING: MULTI-TOOL (NUCLEI, DALFOX, LOXS, FFUF, SQLMAP)"
                scan.progress = 60
                db.commit()

                try:
                    # --- Nuclei: template & CVE matching ---
                    if "nuclei" not in missing_tools:
                        import glob as _glob
                        template_dirs = [
                            os.path.join(os.path.expanduser("~"), "nuclei-templates"),
                            "/root/nuclei-templates",
                            "/usr/local/share/nuclei-templates",
                        ]

                        def _find_nuclei_template():
                            for d in template_dirs:
                                for path in _glob.glob(os.path.join(d, "**", "*.yaml"), recursive=True):
                                    return path
                            return None

                        if not _find_nuclei_template():
                            emit_log("    [nuclei] No template directory found; trying a one-time bounded template update (60s).")
                            try:
                                Executor.run(["nuclei", "-update-templates"], timeout=60, scan_id=scan_id, tool_name="nuclei_update")
                            except Exception as nuc_upd_err:
                                emit_log(f"    [nuclei] Template update unavailable: {nuc_upd_err}")

                        if _find_nuclei_template():
                            emit_log(f"    [nuclei] Running Nuclei security templates on {base_url}...")
                            try:
                                nuclei_out = Executor.run(["nuclei", "-u", base_url, "-j", "-disable-update-check", "-severity", "critical,high,medium", "-exclude-tags", "headless", "-timeout", "5", "-retries", "0", "-rate-limit", "150"], timeout=300, scan_id=scan_id, tool_name="nuclei")
                                nuclei_findings = Parser.parse_nuclei(nuclei_out) if nuclei_out else []
                                nuclei_scan_completed = True
                            except Exception as nuc_err:
                                nuclei_scan_completed = False
                                emit_log(f"    [nuclei] Failed or timed out: {nuc_err}. Continuing with remaining tools. No result is claimed for this phase.")
                                nuclei_findings = []
                                scan.tool_outputs["Automated Vulnerability Scan"] = {
                                    "status": "Gagal (timeout/error)",
                                    "summary": str(nuc_err)[:200],
                                    "log_path": None
                                }
                            if nuclei_findings:
                                raw_findings.extend(nuclei_findings)
                                sync_findings(raw_findings)
                                emit_log(f"    [nuclei] [!] Found {len(nuclei_findings)} potential vulnerabilities!")
                            elif nuclei_scan_completed:
                                emit_log("    [nuclei] Scan completed; no template matches found.")
                            scan.tool_outputs.setdefault("Automated Vulnerability Scan", {
                                "status": "Sukses (Go Nuclei)",
                                "summary": f"{len(nuclei_findings)} Kerentanan Terdeteksi",
                                "log_path": f"/api/scans/{scan_id}/tools/nuclei/log"
                            })
                        else:
                            emit_log("    [nuclei] Templates unavailable; Nuclei phase skipped gracefully (no template means no result is claimed).")
                            scan.tool_outputs["Automated Vulnerability Scan"] = {
                                "status": "Dilewati (template tidak tersedia)",
                                "summary": "Nuclei terpasang tanpa direktori template; fase dilewati tanpa mengklaim hasil",
                                "log_path": None
                            }
                    else:
                        emit_log("    [nuclei] Go Nuclei binary not present in OS. Delegating to VulnCore.")
                        scan.tool_outputs["Automated Vulnerability Scan"] = {
                            "status": "Dialihkan (Python Native)",
                            "summary": "Biner Go Nuclei tidak ada; dialihkan ke VulnCore",
                            "log_path": None
                        }

                    # --- Dalfox: contextual XSS testing on parameterized endpoints ---
                    # Payload dibatasi (2 payload kustom) dan headless Dalfox dimatikan;
                    # verifikasi DOM dilakukan eksplisit oleh Playwright (Phase 5.9).
                    from backend.core.scan_probes import (
                        same_origin_targets,
                        query_param_names,
                        dalfox_payload_text,
                    )
                    param_candidates = [ep for ep in discovered if "?" in ep and not is_static_asset(ep)]
                    if "dalfox" not in missing_tools:
                        dalfox_targets = same_origin_targets(base_url, param_candidates, limit=2)
                        if dalfox_targets:
                            dalfox_payload_path = os.path.join("tools_output", str(scan_id), "dalfox_payloads.txt")
                            os.makedirs(os.path.dirname(dalfox_payload_path), exist_ok=True)
                            with open(dalfox_payload_path, "w", encoding="utf-8") as fh:
                                fh.write(dalfox_payload_text())
                            dalfox_findings = []
                            dalfox_tested = []
                            dalfox_error = None
                            for dalfox_target in dalfox_targets:
                                dalfox_params = query_param_names(dalfox_target, limit=3)
                                if not dalfox_params:
                                    emit_log(f"    [dalfox] Tidak ada parameter query pada {dalfox_target}; dilewati.")
                                    continue
                                emit_log(f"    [dalfox] Running Dalfox XSS scanner on parameterized endpoint: {dalfox_target} "
                                         f"(payload terbatas, {len(dalfox_params)} parameter)...")
                                dalfox_cmd = [
                                    "dalfox", "url", dalfox_target,
                                    "--silence",
                                    "--timeout", "5",
                                    "--delay", "0",
                                    "--skip-bav",
                                    "--skip-grepping",
                                    "--no-spinner",
                                    "--worker", "1",
                                    "--skip-headless",
                                    "--skip-mining-all",
                                    "--skip-discovery",
                                ]
                                for dalfox_param in dalfox_params:
                                    dalfox_cmd.extend(["-p", dalfox_param])
                                dalfox_cmd.extend([
                                    "--custom-payload", dalfox_payload_path,
                                    "--only-custom-payload",
                                ])
                                try:
                                    dalfox_out = Executor.run(dalfox_cmd, timeout=90, scan_id=scan_id, tool_name="dalfox")
                                    dalfox_tested.append(dalfox_target)
                                    found = Parser.parse_dalfox(dalfox_out) if dalfox_out else []
                                    if found:
                                        dalfox_findings.extend(found)
                                        raw_findings.extend(found)
                                        sync_findings(raw_findings)
                                        emit_log(f"    [dalfox] [!] Found {len(found)} potential XSS vector(s) on {dalfox_target}.")
                                    else:
                                        emit_log(f"    [dalfox] No XSS vulnerabilities found on {dalfox_target}.")
                                except Exception as dalfox_err:
                                    # A single scanner failure/timeout must not abort the remaining external tools (FFuf/SQLMap/Loxs).
                                    dalfox_error = dalfox_err
                                    emit_log(f"    [!] Dalfox failed or timed out on {dalfox_target}: {dalfox_err}. Continuing with remaining tools.")
                            if dalfox_tested:
                                scan.tool_outputs["Client-Side Fuzzing Engine"] = {
                                    "status": "Sukses (Go Dalfox)",
                                    "summary": f"{len(dalfox_findings)} Potensi XSS Ditemukan dari {len(dalfox_tested)} endpoint berparameter "
                                               f"(payload terbatas 2; verifikasi DOM oleh Playwright)",
                                    "log_path": f"/api/scans/{scan_id}/tools/dalfox/log"
                                }
                            else:
                                scan.tool_outputs["Client-Side Fuzzing Engine"] = {
                                    "status": "Gagal (timeout/error)",
                                    "summary": str(dalfox_error)[:200] if dalfox_error else "Tidak ada endpoint yang selesai diuji",
                                    "log_path": None
                                }
                        else:
                            emit_log("    [dalfox] No parameterized query endpoints found on target origin. Skipping blind XSS fuzzing.")
                            scan.tool_outputs["Client-Side Fuzzing Engine"] = {
                                "status": "Dilewati",
                                "summary": "Tidak ada endpoint berparameter satu origin; dialihkan ke VulnCore A03",
                                "log_path": None
                            }
                    else:
                        emit_log("    [dalfox] Go Dalfox binary not present. Delegating to VulnCore A03.")
                        scan.tool_outputs["Client-Side Fuzzing Engine"] = {
                            "status": "Dialihkan (Python Native)",
                            "summary": "Biner Go Dalfox tidak ada; dialihkan ke VulnCore A03",
                            "log_path": None
                        }

                    # --- FFuf: directory and sensitive-file fuzzing ---
                    if "ffuf" not in missing_tools:
                        ffuf_wordlists = [
                            os.path.join("wordlists", "common.txt"),
                            "/usr/share/wordlists/dirb/common.txt",
                            "/usr/share/seclists/Discovery/Web-Content/common.txt",
                        ]
                        ffuf_wordlist = next((p for p in ffuf_wordlists if os.path.exists(p)), None)
                        if not ffuf_wordlist:
                            emit_log("    [ffuf] Wordlist not found. Skipping FFuf phase.")
                            scan.tool_outputs["Directory Fuzzing"] = {
                                "status": "Dilewati",
                                "summary": "Wordlist tidak ditemukan",
                                "log_path": None
                            }
                        else:
                            emit_log(f"    [ffuf] Running FFuf directory discovery on {base_url}...")
                            ffuf_dir = os.path.join("tools_output", str(scan_id))
                            os.makedirs(ffuf_dir, exist_ok=True)
                            ffuf_json_path = os.path.join(ffuf_dir, "ffuf.json")
                            ffuf_cmd = [
                                "ffuf", "-u", f"{base_url.rstrip('/')}/FUZZ",
                                "-w", ffuf_wordlist,
                                "-mc", "200,204,301,302,307,401,403",
                                "-s", "-of", "json", "-o", ffuf_json_path,
                                "-timeout", "5"
                            ]
                            ffuf_out = Executor.run(ffuf_cmd, timeout=90, scan_id=scan_id, tool_name="ffuf")
                            ffuf_findings = Parser.parse_ffuf_json(ffuf_json_path)
                            if not ffuf_findings and ffuf_out:
                                ffuf_findings = Parser.parse_ffuf_json(ffuf_out)
                            if ffuf_findings:
                                raw_findings.extend(ffuf_findings)
                                sync_findings(raw_findings)
                                emit_log(f"    [ffuf] [!] Found {len(ffuf_findings)} exposed paths!")
                            else:
                                emit_log("    [ffuf] No exposed paths found.")
                            scan.tool_outputs["Directory Fuzzing"] = {
                                "status": "Sukses (Go FFuf)",
                                "summary": f"{len(ffuf_findings)} Jalur/Direktori Terungkap",
                                "log_path": f"/api/scans/{scan_id}/tools/ffuf/log"
                            }
                    else:
                        emit_log("    [ffuf] Go FFuf binary not present. Skipping directory fuzzing.")
                        scan.tool_outputs["Directory Fuzzing"] = {
                            "status": "Dilewati (Biner Tidak Ada)",
                            "summary": "Biner FFuf tidak tersedia pada lingkungan ini",
                            "log_path": None
                        }

                    # --- SQLMap: SQL injection verification ---
                    sqlmap_targets = same_origin_targets(base_url, param_candidates, limit=3)
                    if "sqlmap" not in missing_tools and sqlmap_targets:
                        sqlmap_findings = []
                        sqlmap_tested = []
                        sqlmap_errors = []
                        for idx_sql, sqlmap_target in enumerate(sqlmap_targets, start=1):
                            emit_log(f"    [sqlmap] Verifying SQL injection on {sqlmap_target} (level 1, risk 1)...")
                            sqlmap_dir = os.path.join("tools_output", str(scan_id), "sqlmap", f"target{idx_sql}")
                            sqlmap_cmd = [
                                "sqlmap", "-u", sqlmap_target,
                                "--batch", "--smart", "--level=1", "--risk=1",
                                "--timeout=10", "--retries=0", "--flush-session",
                                f"--output-dir={sqlmap_dir}"
                            ]
                            try:
                                sqlmap_out = Executor.run(sqlmap_cmd, timeout=90, scan_id=scan_id, tool_name="sqlmap")
                            except Exception as sqlmap_err:
                                sqlmap_errors.append(str(sqlmap_err))
                                emit_log(f"    [sqlmap] {sqlmap_target}: failed or timed out ({sqlmap_err}); continuing with next endpoint.")
                                continue
                            sqlmap_tested.append(sqlmap_target)
                            found = Parser.parse_sqlmap(sqlmap_out or "", endpoint=sqlmap_target)
                            if found:
                                sqlmap_findings.extend(found)
                                raw_findings.extend(found)
                                sync_findings(raw_findings)
                                emit_log(f"    [sqlmap] [!] Confirmed {len(found)} SQL injection finding(s) on {sqlmap_target}.")
                            else:
                                emit_log(f"    [sqlmap] No confirmed SQL injection parameter on {sqlmap_target}.")
                        if sqlmap_tested:
                            scan.tool_outputs["SQL Injection Verification"] = {
                                "status": "Sukses (SQLMap)",
                                "summary": f"{len(sqlmap_findings)} SQL Injection Terkonfirmasi dari {len(sqlmap_tested)} endpoint berparameter",
                                "log_path": f"/api/scans/{scan_id}/tools/sqlmap/log"
                            }
                        else:
                            scan.tool_outputs["SQL Injection Verification"] = {
                                "status": "Gagal (timeout/error)",
                                "summary": (sqlmap_errors[0][:200] if sqlmap_errors else "Tidak ada endpoint yang selesai diuji"),
                                "log_path": None
                            }
                    elif "sqlmap" not in missing_tools:
                        emit_log("    [sqlmap] No parameterized endpoint found. Skipping SQLMap phase.")
                        scan.tool_outputs["SQL Injection Verification"] = {
                            "status": "Dilewati",
                            "summary": "Tidak ada endpoint berparameter untuk diuji",
                            "log_path": None
                        }
                    else:
                        emit_log("    [sqlmap] SQLMap binary not present. Skipping SQL injection verification.")
                        scan.tool_outputs["SQL Injection Verification"] = {
                            "status": "Dilewati (Biner Tidak Ada)",
                            "summary": "Biner SQLMap tidak tersedia pada lingkungan ini",
                            "log_path": None
                        }

                    # --- Loxs: parameter injection / open redirect / LFI ---
                    if "loxs" not in missing_tools:
                        emit_log(f"    [loxs] Running Loxs parameter checks on {base_url}...")
                        loxs_out = Executor.run(["loxs", "-u", base_url], timeout=60, scan_id=scan_id, tool_name="loxs")
                        loxs_findings = Parser.parse_loxs(loxs_out or "", base_url=base_url)
                        if loxs_findings:
                            raw_findings.extend(loxs_findings)
                            sync_findings(raw_findings)
                            emit_log(f"    [loxs] [!] Found {len(loxs_findings)} potential parameter findings!")
                        else:
                            emit_log("    [loxs] No parameter findings.")
                        scan.tool_outputs["Parameter Injection Scanner"] = {
                            "status": "Sukses (Loxs)",
                            "summary": f"{len(loxs_findings)} Temuan Parameter Terdeteksi",
                            "log_path": f"/api/scans/{scan_id}/tools/loxs/log"
                        }
                    else:
                        emit_log("    [loxs] Loxs binary not present. Parameter checks delegated to VulnCore.")
                        scan.tool_outputs["Parameter Injection Scanner"] = {
                            "status": "Dialihkan (Python Native)",
                            "summary": "Biner Loxs tidak ada; dialihkan ke VulnCore",
                            "log_path": None
                        }
                except Exception as tool_err:
                    emit_log(f"    [!] Error running external tools: {tool_err}")

            # Phase 4: ASSET ANALYST - STATIC JAVASCRIPT SECRET & ENDPOINT EXTRACTION
            emit_log("[*] Phase 4: ASSET ANALYST - STATIC JAVASCRIPT SECRET & SENSITIVE ROUTE EXTRACTION")
            scan.current_step = "ASSET ANALYST: JAVASCRIPT RECON & SECRET DISCOVERY"
            scan.progress = 70
            db.commit()
            
            # Gabungkan fallback umum dengan semua file JS yang terdeteksi dari crawler / directory bruteforce
            fallback_js_paths = ["/assets/app.js", "/js/app.js", "/static/js/main.js", "/app.js"]
            all_js_urls = [f"{base_url}{p}" for p in fallback_js_paths]
            all_js_urls.extend(discovered_js_assets)
            
            unique_js_urls = []
            seen_js = set()
            for u in all_js_urls:
                if u not in seen_js:
                    seen_js.add(u)
                    unique_js_urls.append(u)

            found_js_secrets = 0
            new_api_routes_found = 0
            
            import requests
            for test_url in unique_js_urls[:15]:
                emit_log(f"    [AssetAnalyst] Inspecting JS asset: {test_url}...")
                try:
                    resp = requests.get(test_url, timeout=5, verify=False)
                    if resp.status_code == 200 and resp.text:
                        # 1. Ekstraksi kredensial, token, dan rahasia
                        js_findings = jssecret.extract_secrets(resp.text, test_url)
                        if js_findings:
                            raw_findings.extend(js_findings)
                            sync_findings(raw_findings)
                            found_js_secrets += len(js_findings)

                        # 2. Ekstraksi rute API tersembunyi di dalam bundle JS
                        import re
                        from urllib.parse import urljoin
                        extracted_routes = re.findall(r'["\'](/(?:api|v[0-9]|admin|auth|user|order|checkout|profile|dashboard)[a-zA-Z0-9_\-/]*)["\']', resp.text)
                        for r in extracted_routes:
                            full_route = urljoin(base_url, r)
                            if full_route not in dynamic_endpoints and not is_static_asset(full_route):
                                dynamic_endpoints.append(full_route)
                                new_api_routes_found += 1

                        # 3. Cek Source Map (.map) yang terekspos
                        try:
                            map_url = f"{test_url}.map"
                            m_resp = requests.head(map_url, timeout=3, verify=False)
                            if m_resp.status_code == 200:
                                raw_findings.append({
                                    "id": f"COR-{uuid.uuid4().hex[:6].upper()}",
                                    "name": "Exposed JavaScript Source Map",
                                    "type": "exposed_source_map",
                                    "severity": "LOW",
                                    "endpoint": map_url,
                                    "location": map_url,
                                    "cvss": 3.7,
                                    "description": f"File source map '{map_url}' dapat diakses secara publik. Ini memungkinkan penyerang merekonstruksi source code aplikasi asli (unminified).",
                                    "remediation": "Hapus file source map (.map) dari server produksi atau batasi akses hanya untuk tim internal.",
                                    "points": ["Source map file (.map) exposed on production server"]
                                })
                                sync_findings(raw_findings)
                        except Exception:
                            pass
                except Exception:
                    pass
                    
            emit_log(f"    [AssetAnalyst] Finished. Extracted {found_js_secrets} secrets and discovered {new_api_routes_found} hidden API routes from JS assets.")
            scan.tool_outputs["Static JavaScript Analysis"] = {
                "status": "Sukses",
                "summary": f"{found_js_secrets} Kredensial, {new_api_routes_found} Rute API Terungkap",
                "log_path": None
            }

            # Phase 5: CUSTOM SAFE VULN CHECKS
            if settings.ENABLE_CUSTOM_VULNS:
                emit_log("[*] Phase 5: CUSTOM SAFE HEURISTIC AUDIT MODULES")
                scan.current_step = "RUNNING CUSTOM SAFE AUDIT CHECKS"
                scan.progress = 80
                db.commit()
                
                custom_checks = [
                    vuln_custom.check_security_headers,
                    vuln_custom.check_clickjacking,
                    vuln_custom.check_cors_misconfig,
                    vuln_custom.check_rate_limiting,
                    vuln_custom.check_information_disclosure,
                    vuln_custom.check_exposed_admin_panels,
                    vuln_custom.check_http_methods,
                    vuln_custom.check_cookie_security,
                    vuln_custom.detect_xxe_potential,
                    vuln_custom.check_dos_potential
                ]
                
                from backend.utils.existence_checker import ExistenceChecker
                ExistenceChecker.setup_base(base_url)

                for check_func in custom_checks:
                    func_name = check_func.__name__.replace("check_", "").replace("detect_", "").replace("_", " ").upper()
                    emit_log(f"    [custom-check] Running: {func_name} on {base_url}...")
                    try:
                        results = check_func(base_url)
                        if results:
                            # ExistenceChecker is an advisory signal only. Findings are
                            # never silently deleted here; the evidence-based validation
                            # engine assigns CONFIRMED/LIKELY/INCONCLUSIVE/REJECTED later.
                            valid_results = []
                            for res in results:
                                passed = False
                                try:
                                    passed = bool(ExistenceChecker.is_really_vulnerable(res))
                                except Exception as exist_err:
                                    res["existence_check_error"] = str(exist_err)
                                res["existence_check_passed"] = passed
                                if not passed:
                                    res["existence_check_note"] = (
                                        "ExistenceChecker tidak mengonfirmasi temuan; temuan tetap disimpan "
                                        "dan status validasi ditentukan engine berbasis bukti."
                                    )
                                    emit_log(f"                   [EVIDENCE] ExistenceChecker inconclusive: {res.get('location') or res.get('endpoint')}")
                                valid_results.append(res)
                            
                            if valid_results:
                                emit_log(f"                   [!] DETECTED: {len(valid_results)} issues in {func_name}")
                            
                            for res in valid_results:
                                owasp_data = map_to_owasp(res["type"])
                                res["id"] = f"COR-{uuid.uuid4().hex[:6].upper()}"
                                res["category"] = owasp_data["name"]
                                res["owasp_code"] = owasp_data["code"]
                                res["cvss"] = res.get("cvss", 1.0)
                                raw_findings.append(res)
                            
                            sync_findings(raw_findings)
                    except Exception as check_err:
                        emit_log(f"                   [ERROR] in module {func_name}: {str(check_err)}")
                        
                scan.tool_outputs["Heuristic Security Audit"] = {
                    "status": "Sukses",
                    "summary": f"Selesai menjalankan 10 custom audit modules",
                    "log_path": None
                }

            # Phase 5.5: VULNCORE (PYTHON OWASP ENGINE)
            # Dijalankan untuk semua mode (quick, normal, deep) dengan intensitas yang disesuaikan
            emit_log(f"[*] Phase 5.5: EXECUTING VULNCORE OWASP ENGINE (MODE: {mode.upper()})")
            scan.current_step = f"VULNCORE OWASP ENGINE: {mode.upper()}"
            db.commit()
            
            scan_context = {
                "mode": mode,
                "user_key": None
            }
            # Kirimkan HANYA dynamic_endpoints (BUKAN file statis .js, .css, dll)
            # Ini memastikan file JS tidak akan diuji IDOR/BOLA/Admin interface
            vulncore_endpoints = [ep for ep in dynamic_endpoints if not is_static_asset(ep)]
            if not vulncore_endpoints:
                vulncore_endpoints = [base_url]

            logic_findings = VulnManager.run_all_modules(base_url, vulncore_endpoints, scan_context)
            
            if logic_findings:
                emit_log(f"    [VulnCore] [!] Discovered {len(logic_findings)} potential OWASP vulnerabilities!")
                raw_findings.extend(logic_findings)
                sync_findings(raw_findings)
            else:
                emit_log("    [VulnCore] No vulnerabilities found from VulnCore modules.")
                
            scan.tool_outputs["VulnCore Modular Check"] = {
                "status": "Sukses (Python Engine)",
                "summary": f"{len(logic_findings)} Modul OWASP Terdeteksi",
                "log_path": None
            }

            # Phase 5.9: DOM VALIDATION (PLAYWRIGHT) - bukti integrasi end-to-end.
            # Probe memakai canary <b> yang tidak mengeksekusi skrip; hasilnya
            # dicatat sebagai bukti Playwright berjalan, bukan klaim kerentanan.
            if mode != "quick":
                try:
                    from backend.core.dom_validator import DOMValidator
                    from backend.core.scan_probes import select_dom_probe_targets, summarize_dom_probes

                    emit_log("[*] Phase 5.9: DOM VALIDATION (PLAYWRIGHT CHROMIUM)")
                    scan.current_step = "DOM VALIDATION: PLAYWRIGHT CHROMIUM"
                    db.commit()

                    probe_candidates = list(dynamic_endpoints or [])
                    probe_candidates.append(base_url)
                    probe_targets = select_dom_probe_targets(base_url, probe_candidates, limit=2)
                    canary = f"<b>crvdom-{str(scan_id)[:8]}</b>"
                    dom_probes = []
                    for probe_url in probe_targets:
                        emit_log(f"    [dom] Playwright probe on {probe_url}...")
                        detail = DOMValidator.validate_xss_detail(probe_url, canary, timeout_ms=8000)
                        detail["endpoint"] = probe_url
                        detail["payload"] = canary
                        dom_probes.append(detail)
                        error_text = f" error={detail.get('error')}" if detail.get("error") else ""
                        emit_log(
                            f"    [dom] state={detail.get('state')} score={detail.get('score')} "
                            f"browser={detail.get('browser_version')} duration_ms={detail.get('duration_ms')}{error_text}"
                        )

                    dom_summary = summarize_dom_probes(dom_probes)
                    scan.tool_outputs["DOM Validation (Playwright)"] = {
                        "status": dom_summary["status"],
                        "summary": dom_summary["summary"],
                        "log_path": None,
                        "executed_count": dom_summary["executed_count"],
                        "probe_count": dom_summary["probe_count"],
                        "browser_version": dom_summary["browser_version"],
                        "probes": dom_probes,
                    }
                    db.commit()
                except Exception as dom_err:
                    emit_log(f"    [dom] [!] Playwright probe gagal: {dom_err}")
                    scan.tool_outputs["DOM Validation (Playwright)"] = {
                        "status": "Gagal (Playwright)",
                        "summary": str(dom_err)[:200],
                        "log_path": None,
                    }
                    db.commit()

            # Phase 6: AI VALIDATION & FALSE POSITIVE FILTERING (Confidence Score Engine)
            # Implementasi sesuai desain: CS = (0.50 * P_RF) + (0.30 * S_tool) + (0.20 * S_DOM)
            emit_log("[*] Phase 6: AI-BRAIN CONFIDENCE SCORE ENGINE & FALSE POSITIVE FILTERING")
            scan.current_step = "AI VALIDATION: CONFIDENCE SCORE CALCULATION"
            db.commit()

            print("[*] Phase 5.5: RANDOM FOREST CONFIDENCE SCORE ENGINE EVALUATION")
            from backend.core.confidence import (
                get_active_rf_model,
                extract_finding_features,
                extract_tool_tokens,
                calculate_tool_consensus,
                HEURISTIC_FEATURES,
                build_rf_advisory,
                RF_ADVISORY_STATUS,
            )
            from backend.core.ml import MLEngine
            from backend.core.dom_validator import DOMValidator
            import pandas as pd

            # Ambang operasional yang dipakai pada evaluasi (τ = 0.70).
            OPERATIONAL_THRESHOLD = 0.70

            rf_model, rf_model_meta = get_active_rf_model(db)
            if rf_model and raw_findings:
                model_name = rf_model_meta.get("name") if rf_model_meta else "Random Forest"
                emit_log(f"    [cs-engine] Random Forest Model active: {model_name}. Calculating Confidence Scores...")
                try:
                    feature_names = list(getattr(rf_model, 'feature_names_in_', []))
                    if not feature_names:
                        feature_names = list(HEURISTIC_FEATURES)

                    # Peta konsensus lintas scanner: hash temuan -> himpunan sumber unik.
                    consensus_map = {}
                    for f in raw_findings:
                        f_hash = Normalizer.generate_finding_hash(f)
                        bucket = consensus_map.setdefault(f_hash, set())
                        bucket.update(extract_tool_tokens(f))
                    for f in raw_findings:
                        f_hash = Normalizer.generate_finding_hash(f)
                        tokens = consensus_map.get(f_hash) or set(extract_tool_tokens(f))
                        if not tokens:
                            tokens = set(extract_tool_tokens(f))
                        f["tools_detected"] = sorted(tokens)
                        f["consensus_count"] = len(tokens)

                    rows = [extract_finding_features(f, feature_names) for f in raw_findings]
                    features_df = pd.DataFrame(rows, columns=feature_names)

                    # 1. P_RF (Probabilitas Random Forest, kelas 1 pada domain kode sumber)
                    probas = rf_model.predict_proba(features_df)
                    proba_class_1 = probas[:, 1] if probas.shape[1] > 1 else probas[:, 0]
                    raw_preds = rf_model.predict(features_df)

                    # 2. S_tool, S_DOM, & Composite diagnostic (bukan status validasi)
                    for i, finding in enumerate(raw_findings):
                        p_rf = float(proba_class_1[i])

                        # S_tool = jumlah perkakas unik yang melaporkan temuan / 5
                        s_tool = calculate_tool_consensus(finding)

                        # S_DOM: 1.0 unescaped/executable, 0.5 escaped/aman,
                        # 0.0 tidak ada refleksi; 0.5 netral untuk sisi server.
                        vuln_text = (str(finding.get("type", "")) + " " + str(finding.get("name", ""))).lower()
                        is_client_xss = ("xss" in vuln_text or "cross-site scripting" in vuln_text
                                         or "reflected" in vuln_text)
                        v_dom = 0.5
                        if is_client_xss:
                            ep = finding.get("endpoint") or finding.get("location", "")
                            pay = finding.get("payload") or finding.get("evidence", "")
                            if ep and pay and ("http://" in str(ep) or "https://" in str(ep)):
                                try:
                                    v_dom = float(DOMValidator.validate_xss(str(ep), str(pay)))
                                except Exception:
                                    v_dom = 0.0
                            else:
                                v_dom = 0.0

                        # Composite diagnostic: CS = (0.50 * P_RF) + (0.30 * S_tool) + (0.20 * S_DOM).
                        # ADVISORY_ONLY: never used to accept/reject an HTTP finding.
                        cs = MLEngine.calculate_confidence_score(p_rf, s_tool, v_dom)
                        raw_pred = raw_preds[i] if i < len(raw_preds) else None
                        advisory = build_rf_advisory(
                            p_rf=p_rf,
                            s_tool=s_tool,
                            v_dom=v_dom,
                            composite_score=cs,
                            raw_model_prediction=raw_pred,
                            model_name=model_name,
                            tools_detected=finding.get("tools_detected") or [],
                            threshold=OPERATIONAL_THRESHOLD,
                        )

                        # Legacy numeric fields kept for backward-compatible display;
                        # they are advisory diagnostics only (see RF_ADVISORY_STATUS).
                        finding["confidence_score"] = advisory["confidence_pct"]
                        finding["p_rf"] = advisory["p_rf_pct"]
                        finding["confidence_level"] = advisory["confidence_level"]
                        advisory["evidence_validation_status"] = "PENDING_ENGINE_VALIDATION"
                        finding["rf_validation"] = advisory
                        if is_client_xss:
                            finding["dom_validation"] = {
                                "score": round(float(v_dom), 2),
                                "state": "unescaped" if v_dom >= 1.0 else ("escaped" if v_dom >= 0.5 else "none"),
                            }
                    emit_log(
                        f"    [cs-engine] Random Forest advisory ({RF_ADVISORY_STATUS}) evaluated "
                        f"{len(raw_findings)} findings (not used for validation)."
                    )
                except Exception as ai_err:
                    emit_log(f"    [cs-engine] [!] Warning during RF evaluation: {str(ai_err)}")
            else:
                emit_log("    [cs-engine] No active Random Forest model found on system.")

            # DEDUPLICATION & NORMALIZATION
            print(f"[*] Phase 6: NORMALIZING, MAPPING & DEDUPLICATING REPORT DATA")
            scan.current_step = "FINALIZING RISK ANALYSIS & OWASP MAPPING"
            scan.progress = 90
            db.commit()
            
            # Map all raw findings to include OWASP Code & Name (Revision 3)
            for f in raw_findings:
                # Map source/url to endpoint/location if missing
                if "endpoint" not in f and "source" in f: f["endpoint"] = f["source"]
                if "location" not in f and "endpoint" in f: f["location"] = f["endpoint"]
                
                # Pertahankan endpoint dan location asli yang diuji tanpa fabrikasi rute palsu
                if not f.get("location"):
                    f["location"] = base_url
                f["endpoint"] = f.get("location", f.get("endpoint", base_url))

                # Ensure name exists
                if "name" not in f:
                    f["name"] = f.get("subtype", f.get("type", "Security Finding")).replace("_", " ").title()

                if "owasp_code" not in f:
                    owasp_data = map_to_owasp(f.get("type", f.get("category", "unknown")))
                    f["owasp_code"] = owasp_data["code"]
                    f["category"] = owasp_data["name"]

                # Ensure CVSS exists (especially for static JS/API key exposures)
                if "cvss" not in f or not f["cvss"] or f["cvss"] == 0.0:
                    # Calculate default CVSS based on severity
                    sev = f.get("severity", "LOW").upper()
                    cvss_map = {"CRITICAL": 9.5, "HIGH": 7.5, "MEDIUM": 5.5, "LOW": 3.0, "INFO": 1.0}
                    f["cvss"] = cvss_map.get(sev, 3.0)

                # Ensure remediation/mitigation exists
                if "remediation" not in f or not f["remediation"]:
                    subtype = str(f.get("subtype", "")).lower()
                    if "api_key" in subtype or "api" in subtype:
                        f["remediation"] = "Segera cabut (revoke) API Key yang bocor, perbarui kredensial, dan gunakan environment variable aman di sisi backend. Jangan pernah mempublikasikan API Key rahasia di client-side JS."
                    elif "internal_url" in subtype:
                        f["remediation"] = "Batasi akses ke URL internal dengan autentikasi kuat, gunakan gateway proxy, dan hindari mengekspos rute jaringan internal di client-side JS."
                    else:
                        f["remediation"] = "Tinjau konfigurasi server/framework Anda untuk menonaktifkan fitur/kemampuan yang tidak diperlukan, serta pasang patch keamanan terbaru."

                # Ensure points list exists to prevent UI crash
                if "points" not in f or not isinstance(f["points"], list):
                    if "match" in f:
                        f["points"] = [f"Ditemukan kecocokan data sensitif: {f['match']}", "Memerlukan pembersihan segera pada source code."]
                    elif "description" in f:
                        f["points"] = [f.get("description"), "Validasi konfigurasi server/framework Anda."]
                    else:
                        f["points"] = ["Pemeriksaan otomatis mendeteksi konfigurasi berisiko.", "Tinjau ulang sesuai rekomendasi pengobatan."]

            # --- AI-BRAIN POST-SCAN VALIDATOR ---
            if raw_findings:
                emit_log("[*] Phase 6.5: AI-BRAIN HUNTERFLOWX SECURITY ANALYST VALIDATION")
                scan.current_step = "AI-BRAIN: DEEP VALIDATION"
                db.commit()
                
                # Severity threshold and limit based on scan mode
                if mode == "quick":
                    allowed_severities = ["CRITICAL", "HIGH"]
                    max_validations = 2
                elif mode in ["standard", "normal"]:
                    allowed_severities = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL", "INFO"]
                    max_validations = 8
                else: # mode == "deep" atau "full"
                    allowed_severities = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL", "INFO"]
                    max_validations = 25
                
                validations_done = 0
                for f in raw_findings:
                    if validations_done >= max_validations:
                        break
                    sev = f.get("severity", "").upper()
                    # Skip findings that don't match criteria
                    if sev not in allowed_severities:
                        continue 
                        
                    f_name = f.get("name") or f.get("type", "Finding")
                    f_loc = f.get("location") or f.get("endpoint", "")

                    # Safety check: Jika lokasi adalah file statis (misal .js) dan temuan mengklaim IDOR/BOLA/Admin panel, lewati
                    if is_static_asset(f_loc) and any(k in str(f_name).lower() or k in str(f.get("type", "")).lower() or k in str(f.get("description", "")).lower() for k in ["idor", "bola", "admin"]):
                        continue

                    emit_log(f"    [AI-Analyst] Validating: {f_name} at {f_loc}...")
                    try:
                        # Only actual captured telemetry may be presented to the
                        # LLM as Caido traffic evidence. Heuristic profiles and
                        # placeholder defaults are NOT evidence.
                        real_caido_profile = None
                        if f.get("evidence_provenance") == "ACTUAL_TELEMETRY":
                            real_caido_profile = {
                                "request_verb": f.get("caido_request_verb", "GET"),
                                "param_count": f.get("caido_param_count", 0),
                                "auth_headers_present": f.get("caido_auth_headers_present", 0) > 0,
                                "content_type": f.get("caido_content_type", "unknown"),
                                "response_size_mean": f.get("caido_response_size_mean"),
                                "response_size_std": f.get("caido_response_size_std"),
                                "status_codes_seen": f.get("caido_status_codes_seen", []),
                                "endpoint_depth": f.get("caido_endpoint_depth"),
                                "evidence_provenance": "ACTUAL_TELEMETRY",
                                "evidence_source": f.get("evidence_source", "caido_profile"),
                            }
                        
                        val_prompt = AIBrainValidator.build_validation_prompt(f, caido_profile=real_caido_profile)
                        messages = [{"role": "system", "content": val_prompt}, {"role": "user", "content": "Validasi temuan di atas sesuai SOP HunterFlowX. Berikan HANYA JSON valid sesuai skema."}]
                        def _call_llm_validation(msgs):
                            return call_llm_for_user(db, scan.user_id, msgs, target_ai="auto")

                        def _on_validation_retry(next_attempt, err_type, err_codes):
                            codes = ", ".join((err_codes or [err_type])[:4])
                            emit_log(
                                f"    [AI-Analyst] Structured output rejected for {f_name} "
                                f"({err_type}: {codes}); retrying once with schema reminder."
                            )

                        # Structured output + schema validation with one bounded
                        # corrective retry on malformed/invalid JSON.
                        MAX_VALIDATION_ATTEMPTS = 2
                        val_result = AIBrainValidator.request_validation(
                            _call_llm_validation,
                            messages,
                            max_attempts=MAX_VALIDATION_ATTEMPTS,
                            on_retry=_on_validation_retry,
                        )
                        val_status = val_result.get("status")
                        attempts = int(val_result.get("attempts") or 1)

                        if val_status == "ok":
                            val_json = val_result["validation"]
                            f["ai_brain_validation"] = val_json
                            # RF output is advisory only (trained on DiverseVul source
                            # code, not HTTP ground truth). It must not promote a finding
                            # to True Positive or inflate LLM confidence.
                            is_tp = val_json.get("is_valid") is True
                            f["ai_brain_valid"] = is_tp
                            f["ai_brain_confidence"] = float(val_json.get("confidence_score", 0.0) or 0.0)
                            # Severity is a separate dimension: keep the finding's severity
                            # and store the LLM suggestion separately.
                            if "adjusted_severity" in val_json:
                                f["ai_suggested_severity"] = str(val_json["adjusted_severity"]).upper()
                            f["ai_brain_reasoning"] = val_json.get("reasoning", "")
                            verdict_label, manual_review = classify_llm_verdict(
                                val_json, is_tp=is_tp, threshold=OPERATIONAL_THRESHOLD
                            )
                            f["ai_brain_verdict"] = verdict_label
                            f["ai_brain_manual_review"] = manual_review
                            f["ai_brain_status"] = "Validated"
                            f["ai_brain_validation_error"] = False
                            f["ai_brain_error_type"] = None
                            f["ai_brain_attempts"] = attempts
                            f["ai_brain_schema_version"] = 1

                            conf_text = f"{int(f['ai_brain_confidence'] * 100)}%"
                            emit_log(f"    [AI-Analyst] [?] Verdict: {verdict_label} (Confidence: {conf_text}, attempts={attempts})")
                        elif val_status == "refusal":
                            if attempts > 1:
                                emit_log(f"    [AI-Analyst] [!] Safety Refusal on retry for {f_name}. Marking for manual review.")
                            else:
                                emit_log(f"    [AI-Analyst] [!] Safety Refusal for {f_name}. Marking for manual review.")
                            f["ai_brain_status"] = "Refusal Detected"
                            # A refusal is not evidence. Never promote it to True Positive.
                            f["ai_brain_valid"] = None
                            f["ai_brain_confidence"] = 0.0
                            f["ai_brain_verdict"] = "Manual Review"
                            f["ai_brain_manual_review"] = True
                            f["ai_brain_validation_error"] = False
                            f["ai_brain_error_type"] = None
                            f["ai_brain_attempts"] = attempts
                            if attempts > 1:
                                f["ai_brain_reasoning"] = (
                                    "LLM menolak menganalisis temuan ini pada percobaan ulang. "
                                    "Tidak ada bukti tambahan yang dihasilkan; memerlukan verifikasi manusia."
                                )
                            else:
                                f["ai_brain_reasoning"] = (
                                    "LLM menolak menganalisis temuan ini. Tidak ada bukti tambahan yang dihasilkan; "
                                    "status validasi mengikuti engine berbasis bukti dan memerlukan verifikasi manusia."
                                )
                            MemoryController.record_refusal_event(f.get("type", "unknown"))
                        elif val_status == "unavailable":
                            f["ai_brain_valid"] = None
                            f["ai_brain_validation_error"] = True
                            f["ai_brain_error_type"] = "llm_unavailable"
                            f["ai_brain_attempts"] = attempts
                            if attempts > 1:
                                emit_log(f"    [AI-Analyst] LLM unavailable on retry for {f_name}; no validation decision recorded.")
                                f["ai_brain_status"] = "Validation error: llm_unavailable"
                            else:
                                emit_log(f"    [AI-Analyst] LLM unavailable for {f_name}; no validation decision recorded.")
                                f["ai_brain_status"] = "LLM unavailable, fallback to heuristic rule."
                        else:
                            # Parse/schema failure is an explicit validation_error,
                            # never a fabricated True Positive / False Positive verdict.
                            error_type = val_result.get("error_type") or "invalid_json"
                            error_codes = list(val_result.get("errors") or [])
                            emit_log(
                                f"    [AI-Analyst] [!] Validation error for {f_name}: {error_type} "
                                f"({', '.join(error_codes[:4]) if error_codes else 'no schema detail'})"
                            )
                            f["ai_brain_status"] = f"Validation error: {error_type}"
                            f["ai_brain_valid"] = None
                            f["ai_brain_validation_error"] = True
                            f["ai_brain_error_type"] = error_type
                            f["ai_brain_validation_errors"] = error_codes[:5]
                            f["ai_brain_attempts"] = attempts
                        validations_done += 1
                    except Exception as val_err:
                        # A failed validation attempt is a validation_error, not a
                        # heuristic validation result and not a Manual Review.
                        safe_err = AIBrainValidator.safe_error_summary(val_err)
                        emit_log(f"    [AI-Analyst] [!] Validation error for {f_name}: {type(val_err).__name__} ({safe_err})")
                        f["ai_brain_status"] = f"Validation error: {type(val_err).__name__}"
                        f["ai_brain_validation_error"] = True
                        f["ai_brain_error_type"] = "exception"
                        f["ai_brain_valid"] = None
                        validations_done += 1

            findings = Normalizer.deduplicate(raw_findings, db=db, scan_id=scan_id)

            # --- PHASE 6.5: RAW SCANNER -> NORMALIZED RECONCILIATION (Phase 7) ---
            # Every raw scanner record must map to a canonical finding or carry an
            # explicit exclusion reason (never silently disappear).
            scanner_reconciliation = None
            try:
                from backend.core.scanner_reconciliation import reconcile_findings
                findings, scanner_reconciliation = reconcile_findings(raw_findings, findings, target=target)
                emit_log(
                    "    [reconciliation] raw="
                    f"{scanner_reconciliation['raw_records_total']} normalized="
                    f"{scanner_reconciliation['normalized_findings_total']} forwarded="
                    f"{scanner_reconciliation['forwarded_canonical']} merged_duplicates="
                    f"{scanner_reconciliation['merged_as_duplicate']} dropped="
                    f"{scanner_reconciliation['dropped']} ok="
                    f"{scanner_reconciliation['reconciliation_ok']}"
                )
            except Exception as rec_err:
                emit_log(f"    [reconciliation] [!] Reconciliation error: {rec_err}")

            # --- PHASE 6.55: EVIDENCE-BASED FINDING VALIDATION ---
            # Deterministic, offline engine. Four statuses (CONFIRMED/LIKELY/
            # INCONCLUSIVE/REJECTED), separate from severity and from RF output.
            validation_summary = None
            try:
                from backend.core.finding_validation import (
                    correlate_findings,
                    summarize_validation,
                    validate_findings,
                )
                findings = validate_findings(findings, target=target)
                findings = correlate_findings(findings)
                for _vf in findings:
                    _vstatus = _vf.get("validation_status") or "UNVALIDATED"
                    if isinstance(_vf.get("rf_validation"), dict):
                        _vf["rf_validation"]["evidence_validation_status"] = _vstatus
                    if isinstance(_vf.get("rf_advisory"), dict):
                        _vf["rf_advisory"]["evidence_validation_status"] = _vstatus
                validation_summary = summarize_validation(findings)
                vc = validation_summary["counts"]
                emit_log(
                    "    [evidence-engine] Validation: "
                    f"CONFIRMED={vc['CONFIRMED']} LIKELY={vc['LIKELY']} "
                    f"INCONCLUSIVE={vc['INCONCLUSIVE']} REJECTED={vc['REJECTED']}"
                )
            except Exception as engine_err:
                emit_log(f"    [evidence-engine] [!] Validation engine error: {engine_err}")
            
            # --- PHASE 6.6: GENERATE & PERSIST AI-BRAIN SECURITY ANALYST SUMMARY ---
            emit_log("[*] Phase 6.6: GENERATING AI-BRAIN SECURITY ANALYST SUMMARY")
            validated_findings = [f for f in findings if f.get("ai_brain_validation") or f.get("ai_validation")]
            validated_count = len(validated_findings)
            for f in findings:
                if f.get("ai_brain_verdict") is None:
                    val_obj = f.get("ai_brain_validation") or f.get("ai_validation")
                    if isinstance(val_obj, dict) and val_obj:
                        verdict_label, manual_review = classify_llm_verdict(
                            val_obj,
                            is_tp=f.get("ai_brain_valid") is True,
                            threshold=OPERATIONAL_THRESHOLD,
                        )
                        f["ai_brain_verdict"] = verdict_label
                        f["ai_brain_manual_review"] = manual_review
            counts = count_verdicts(findings, threshold=OPERATIONAL_THRESHOLD * 100.0)
            states = count_validation_states(findings)
            tp_count = counts["tp"]
            fp_count = counts["fp"]
            manual_count = counts["manual"]
            unvalidated_count = counts["unvalidated"]
            # Corrected counters: Manual Review is NOT a validated result.
            validated_confirmed = states["validated_confirmed"]
            validated_rejected = states["validated_rejected"]
            manual_review_required = states["manual_review_required"]
            validation_error_count = states["validation_error"]
            unvalidated_states = states["unvalidated"]
            validated_final = validated_confirmed + validated_rejected
            avg_conf = (
                sum((f.get("ai_brain_validation") or f.get("ai_validation") or {}).get("confidence_score", 0.85) for f in validated_findings) / validated_count
            ) if validated_count > 0 else 0.0

            executive_verdict = ""
            if findings:
                try:
                    critical_count = sum(1 for f in findings if str(f.get("severity", "")).upper() == "CRITICAL")
                    high_count = sum(1 for f in findings if str(f.get("severity", "")).upper() == "HIGH")
                    medium_count = sum(1 for f in findings if str(f.get("severity", "")).upper() == "MEDIUM")
                    
                    sample_titles = ", ".join([f.get("name") or f.get("type", "") for f in findings[:5]])
                    synth_prompt = (
                        f"Target: {target}\n"
                        f"Scan Mode: {mode}\n"
                        f"Total Findings: {len(findings)} (Critical: {critical_count}, High: {high_count}, Medium: {medium_count})\n"
                        f"Validation states: validated_confirmed={validated_confirmed}, validated_rejected={validated_rejected}, "
                        f"manual_review_required={manual_review_required}, unvalidated={unvalidated_states}, "
                        f"validation_error={validation_error_count}. These are not manual ground truth. "
                        f"Avg AI confidence: {round(avg_conf*100, 1)}%\n"
                        f"Key Issues: {sample_titles}\n\n"
                        f"Provide a concise executive security analyst summary (max 3-4 sentences in Indonesian):\n"
                        f"1. Postur keamanan target secara keseluruhan.\n"
                        f"2. Vektor ancaman paling kritis yang butuh perhatian segera.\n"
                        f"3. Rekomendasi prioritas perbaikan."
                    )
                    synth_resp = call_llm_for_user(db, scan.user_id, [
                        {"role": "system", "content": "You are AI-BRAIN Lead Security Analyst for Corvus Scanner. Give a direct executive summary without think tags."},
                        {"role": "user", "content": synth_prompt}
                    ], target_ai="auto")
                    if synth_resp and not str(synth_resp.get("result", "")).startswith("Error"):
                        executive_verdict = synth_resp.get("result", "").strip()
                except Exception as synth_err:
                    emit_log(f"    [AI-Analyst] Executive summary synthesis skipped: {synth_err}")

            if not executive_verdict:
                if tp_count > 0 or len(findings) > 0:
                    executive_verdict = (
                        f"Audit selesai dengan {len(findings)} temuan scanner. "
                        f"{validated_confirmed} temuan terkonfirmasi AI (validated_confirmed), "
                        f"{validated_rejected} ditolak AI (validated_rejected), "
                        f"{manual_review_required} masuk antrean Manual Review (manual_review_required), "
                        f"{unvalidated_states} belum tervalidasi (unvalidated), dan "
                        f"{validation_error_count} mengalami error validasi (validation_error). "
                        "Status ini bukan ground truth manual."
                    )
                else:
                    executive_verdict = "Audit selesai. Tidak ditemukan kerentanan berisiko tinggi pada target pemindaian."

            ai_summary_data = {
                "title": "AI-BRAIN SECURITY ANALYST",
                "subtitle": "Autonomous verification & False Positive elimination engine",
                "summary_schema_version": 2,
                "total_findings": len(findings),
                # Corrected validation-state terminology. Manual Review is not validated.
                "validated_confirmed": validated_confirmed,
                "validated_rejected": validated_rejected,
                "manual_review_required": manual_review_required,
                "unvalidated": unvalidated_states,
                "validation_error": validation_error_count,
                "validated_total": validated_final,
                # Legacy keys kept for UI compatibility. validated_count now only
                # counts final AI decisions (confirmed + rejected), not Manual Review.
                "validated_count": validated_final,
                "tp_count": tp_count,
                "fp_count": fp_count,
                "manual_review_count": manual_count,
                "unvalidated_count": unvalidated_count,
                "validation_error_count": validation_error_count,
                "avg_confidence": round(avg_conf, 4),
                "avg_ai_confidence": round(avg_conf, 4),
                "ai_reviewed_count": validated_count,
                "validation_summary": validation_summary,
                "validation_counts": (validation_summary or {}).get("counts"),
                "ground_truth_note": (
                    "Scanner findings, AI-assisted triage, RF predictions, and Manual Review "
                    "queue entries are not independently verified ground truth."
                ),
                "executive_summary": executive_verdict,
                "timestamp": datetime.utcnow().isoformat()
            }

            scan.findings = findings
            scan.ai_summary = ai_summary_data
            if not scan.tool_outputs:
                scan.tool_outputs = {}
            scan.tool_outputs["ai_brain_summary"] = ai_summary_data
            if scanner_reconciliation is not None:
                scan.tool_outputs["scanner_reconciliation"] = scanner_reconciliation

            # --- PHASE 6.58: PASSIVE RAW-EVIDENCE COLLECTION ---
            # Separate from validation: this stores only raw scanner/HTTP
            # artifacts that already exist, or explicit NOT_CAPTURED_BY_SOURCE
            # records. It performs zero network requests.
            try:
                from backend.core.evidence_collection import EvidenceCollectionEngine
                evidence_summary = EvidenceCollectionEngine(db=db).collect_scan(
                    scan, policy="PASSIVE_COLLECTION", user_id=scan.user_id
                )
                scan.tool_outputs["evidence_collection"] = {
                    "run_id": evidence_summary.get("run_id"),
                    "policy": evidence_summary.get("policy"),
                    "engine": evidence_summary.get("engine"),
                    "findings_total": evidence_summary.get("findings_total"),
                    "findings_processed": evidence_summary.get("findings_processed"),
                    "network_requests": evidence_summary.get("network_requests", 0),
                    "status_counts": evidence_summary.get("status_counts", {}),
                    "errors": evidence_summary.get("errors", []),
                }
                ai_summary_data["evidence_collection_summary"] = scan.tool_outputs["evidence_collection"]
                emit_log(
                    "    [evidence-collection] Passive capture: "
                    f"findings={evidence_summary.get('findings_processed')} "
                    f"records={sum((evidence_summary.get('status_counts') or {}).values())} "
                    f"network_requests={evidence_summary.get('network_requests', 0)}"
                )
            except Exception as ev_collect_err:
                emit_log(f"    [evidence-collection] [!] Passive collection error: {ev_collect_err}")

            scan.status = "COMPLETED"
            scan.current_step = "AUDIT COMPLETED"
            scan.progress = 100
            scan.finished_at = datetime.utcnow()
            scan.duration_seconds = round(time.perf_counter() - scan_started, 3)
            db.commit()

            # Save parameters.json
            output_dir = os.path.join("tools_output", str(scan_id))
            os.makedirs(output_dir, exist_ok=True)
            params = {
                "scan_id": scan_id,
                "target": target,
                "mode": mode,
                "timestamp": scan.finished_at.isoformat(),
                "findings_count": len(findings),
                "status": scan.status,
                "duration_seconds": scan.duration_seconds,
                "version": "2.1.0-Red"
            }
            with open(os.path.join(output_dir, "parameters.json"), "w") as f:
                json.dump(params, f, indent=4)

            emit_log("=== CORVUS SCAN ENGINE FINISHED ===")
            emit_log(f"[✓] Status: {scan.status} | Total Findings: {len(findings)} unique issues.")
            emit_log(f"[✓] Measured Duration: {scan.duration_seconds}s")
            
        except Exception as e:
            err_msg = f"Orchestrator error: {str(e)}"
            print(f"\n[ERROR] {err_msg}")
            if scan:
                try:
                    curr = list(scan.logs or [])
                    curr.append(f"[{datetime.utcnow().strftime('%H:%M:%S')}] [!] {err_msg}")
                    scan.logs = curr
                    scan.status = "FAILED"
                    scan.current_step = f"ERROR: {str(e)}"
                    scan.duration_seconds = round(time.perf_counter() - scan_started, 3)
                    db.commit()
                except Exception:
                    pass
        finally:
            db.close()
