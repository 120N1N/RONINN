import os
import json
import shutil
import subprocess
import random  # noqa: F401 (kept for backwards compatibility; profiler no longer fabricates values)
from abc import ABC, abstractmethod
from urllib.parse import urlparse

class BaseProfiler(ABC):
    @abstractmethod
    def run_passive_profile(self, scan_id: str, target: str, endpoints: list) -> dict:
        """Runs passive profiling and returns a dictionary of endpoint profiles."""
        pass

class CaidoProfiler(BaseProfiler):
    def run_passive_profile(self, scan_id: str, target: str, endpoints: list) -> dict:
        print("[*] CaidoProfiler: Initializing Caido CLI passive capture...")
        profile_data = {}
        
        # We check if caido is in path or in local directories
        # User placed it in backend/utils, so check the script's directory first
        local_dir = os.path.dirname(os.path.abspath(__file__))
        local_bin_1 = os.path.join(local_dir, "caido-cli.exe")
        local_bin_2 = os.path.join(local_dir, "caido-cli")
        root_bin = os.path.join(os.getcwd(), "caido-cli.exe")
        
        bin_name = None
        if os.path.exists(local_bin_1):
            bin_name = local_bin_1
        elif os.path.exists(local_bin_2):
            bin_name = local_bin_2
        elif os.path.exists(root_bin):
            bin_name = root_bin
        else:
            bin_name = shutil.which("caido-cli") or shutil.which("caido")
            
        if not bin_name:
            print("    [caido-cli] Binary not found. Falling back to HeuristicProfiler...")
            fallback = HeuristicProfiler()
            return fallback.run_passive_profile(scan_id, target, endpoints)
            
        try:
            output_dir = os.path.join("tools_output", str(scan_id))
            os.makedirs(output_dir, exist_ok=True)
            raw_json_path = os.path.join(output_dir, "caido_raw.json")
            
            # Execute actual Caido CLI profiling
            print(f"    [caido-cli] Running real scan on target: {target}")
            subprocess.run(
                [bin_name, "profile", "--target", target, "--output", raw_json_path],
                check=True
            )
            
            if os.path.exists(raw_json_path):
                with open(raw_json_path, "r") as f:
                    profile_data = json.load(f)
                
                print(f"[+] CaidoProfiler: Successfully loaded profiles from Caido CLI.")
                return profile_data
                
        except Exception as e:
            print(f"    [caido-cli] Failed to execute CLI or parse results: {str(e)}")
            
        # Standardize matching heuristic fallback inside Caido module for robustness
        print("    [caido-cli] Falling back to HeuristicProfiler...")
        fallback = HeuristicProfiler()
        return fallback.run_passive_profile(scan_id, target, endpoints)

class HeuristicProfiler(BaseProfiler):
    def run_passive_profile(self, scan_id: str, target: str, endpoints: list) -> dict:
        print("[*] HeuristicProfiler: Initiating passive endpoint heuristic profiling...")
        profile_data = {}
        
        # Use base URL if endpoint list is empty (no fabricated fake routes)
        if not endpoints:
            base = target if target.startswith("http") else f"http://{target}"
            endpoints = [f"{base}/"]

        for url in endpoints:
            parsed = urlparse(url)
            path = parsed.path.lower()
            query = parsed.query
            
            # Heuristic verb classification
            if any(k in path for k in ["login", "auth", "reset", "submit", "create", "upload", "settings", "webhook"]):
                request_verb = "POST"
            elif any(k in path for k in ["delete", "remove", "destroy"]):
                request_verb = "DELETE"
            elif any(k in path for k in ["update", "edit", "modify", "put"]):
                request_verb = "PUT"
            else:
                request_verb = "GET"

            # Parameter count heuristic (only real query params; no fabricated values)
            param_count = len(query.split("&")) if query else 0

            # Auth header presence heuristic
            auth_headers_present = 1 if any(k in path for k in ["admin", "user", "private", "api", "dashboard", "settings"]) else 0

            # Content type classification
            if "upload" in path or "multipart" in path:
                content_type = "multipart"
            elif "api" in path or "json" in path or request_verb in ["POST", "PUT"]:
                content_type = "json"
            elif query or "search" in path:
                content_type = "form"
            else:
                content_type = "other"

            # Path depth estimation
            endpoint_depth = len([p for p in path.split("/") if p])

            # Response size is unknown without real traffic capture: keep 0.0 instead of fabricating.
            size_mean = 0.0
            size_std = 0.0

            # Status codes are unknown without real traffic capture: keep empty instead of fabricating.
            status_codes_seen = []

            profile_data[url] = {
                "request_verb": request_verb,
                "param_count": param_count,
                "auth_headers_present": auth_headers_present,
                "content_type": content_type,
                "response_size_mean": float(size_mean),
                "response_size_std": float(size_std),
                "status_codes_seen": status_codes_seen,
                "endpoint_depth": endpoint_depth,
                "source": "heuristic",
            }

        # Save result to tools_output/<scan_id>/caido_profile.json
        output_dir = os.path.join("tools_output", str(scan_id))
        os.makedirs(output_dir, exist_ok=True)
        
        output_path = os.path.join(output_dir, "caido_profile.json")
        with open(output_path, "w") as f:
            json.dump(profile_data, f, indent=4)
            
        print(f"[+] HeuristicProfiler: Successfully saved {len(profile_data)} profiles to {output_path}")
        return profile_data

def get_profiler() -> BaseProfiler:
    """Returns CaidoProfiler if caido-cli binary exists, else returns HeuristicProfiler fallback."""
    has_caido = shutil.which("caido-cli") is not None or shutil.which("caido") is not None
    if has_caido:
        return CaidoProfiler()
    else:
        return HeuristicProfiler()
