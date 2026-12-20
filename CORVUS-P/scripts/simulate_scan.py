import argparse, csv, json, math, os, random, sys, time
from datetime import datetime, timezone
from urllib.parse import urlparse

VULN_DB = [
    {"name":"SQL Injection (Union-Based)","type":"TP","severity":"HIGH","cvss":8.8,"owasp":"A03:2021","source":"SQLMap","scanner_prob":0.72,"conf_range":(0.82,0.96),"endpoints":["search","login","api/v1/users","admin/query"],"payload":"' UNION SELECT 1,2,3--","evidence":"mysql_fetch_array() error"},
    {"name":"SQL Injection (Error-Based)","type":"TP","severity":"CRITICAL","cvss":9.8,"owasp":"A03:2021","source":"SQLMap / Nuclei","scanner_prob":0.55,"conf_range":(0.88,0.97),"endpoints":["login.php","user","api/search"],"payload":"'; SELECT * FROM users--","evidence":"SQL syntax error near"},
    {"name":"Cross-Site Scripting (Reflected XSS)","type":"TP","severity":"HIGH","cvss":7.4,"owasp":"A03:2021","source":"Dalfox","scanner_prob":0.68,"conf_range":(0.78,0.93),"endpoints":["search","comment","feedback"],"payload":"<script>alert(1)</script>","evidence":"Reflected payload found"},
    {"name":"Cross-Site Scripting (DOM-Based)","type":"TP","severity":"MEDIUM","cvss":6.1,"owasp":"A03:2021","source":"Dalfox","scanner_prob":0.45,"conf_range":(0.72,0.87),"endpoints":["preview","hash"],"payload":"javascript:alert(1)","evidence":"DOM sink: document.write"},
    {"name":"Broken Access Control (IDOR)","type":"TP","severity":"HIGH","cvss":8.1,"owasp":"A01:2021","source":"VulnCore-A01 / FFuf","scanner_prob":0.50,"conf_range":(0.75,0.91),"endpoints":["api/v1/users/2","order/12345"],"payload":"GET /api/users/[ID+1]","evidence":"Accessed record without authorization"},
    {"name":"SSRF (Server-Side Request Forgery)","type":"TP","severity":"CRITICAL","cvss":9.0,"owasp":"A10:2021","source":"Nuclei","scanner_prob":0.30,"conf_range":(0.85,0.97),"endpoints":["webhook","fetch","proxy"],"payload":"http://169.254.169.254/latest/meta-data/","evidence":"Internal metadata fetched"},
    {"name":"Security Misconfiguration (Directory Listing)","type":"TP","severity":"MEDIUM","cvss":5.3,"owasp":"A05:2021","source":"FFuf","scanner_prob":0.60,"conf_range":(0.68,0.84),"endpoints":["backup/","uploads/",".git/"],"payload":"N/A (passive)","evidence":"Index of /backup - directory listing"},
    {"name":"Sensitive Data Exposure (API Key in JS)","type":"TP","severity":"HIGH","cvss":7.5,"owasp":"A02:2021","source":"Nuclei / Loxs","scanner_prob":0.40,"conf_range":(0.80,0.95),"endpoints":["static/app.js","bundle.js"],"payload":"N/A (passive)","evidence":"AWS_SECRET_KEY found in JS bundle"},
    {"name":"CORS Misconfiguration (Wildcard)","type":"TP","severity":"MEDIUM","cvss":6.5,"owasp":"A05:2021","source":"VulnCore-A05 / Nuclei","scanner_prob":0.55,"conf_range":(0.70,0.85),"endpoints":["api/","graphql"],"payload":"Origin: https://evil.com","evidence":"Access-Control-Allow-Origin: * with credentials"},
    {"name":"Insecure Deserialization","type":"TP","severity":"HIGH","cvss":8.8,"owasp":"A08:2021","source":"VulnCore-A08","scanner_prob":0.25,"conf_range":(0.76,0.89),"endpoints":["api/session","admin/import"],"payload":"rO0ABXNy... (ysoserial)","evidence":"500 after deserialization probe"},
    {"name":"Missing X-Frame-Options Header","type":"FP","severity":"LOW","cvss":3.1,"owasp":"A05:2021","source":"Loxs","scanner_prob":0.85,"conf_range":(0.18,0.42),"endpoints":["","/"],"payload":"N/A","evidence":"X-Frame-Options absent"},
    {"name":"Missing Content-Security-Policy","type":"FP","severity":"LOW","cvss":3.0,"owasp":"A05:2021","source":"Loxs","scanner_prob":0.88,"conf_range":(0.22,0.46),"endpoints":["","/"],"payload":"N/A","evidence":"CSP header absent"},
    {"name":"Server Version Disclosure","type":"FP","severity":"LOW","cvss":2.7,"owasp":"A05:2021","source":"Loxs","scanner_prob":0.82,"conf_range":(0.15,0.38),"endpoints":["","robots.txt"],"payload":"N/A","evidence":"Server: nginx/1.24.0 exposed"},
    {"name":"Missing HSTS Header","type":"FP","severity":"LOW","cvss":3.5,"owasp":"A02:2021","source":"Loxs","scanner_prob":0.80,"conf_range":(0.20,0.44),"endpoints":["","/"],"payload":"N/A","evidence":"Strict-Transport-Security absent"},
    {"name":"Cookie Without SameSite Attribute","type":"FP","severity":"LOW","cvss":3.2,"owasp":"A01:2021","source":"Loxs","scanner_prob":0.78,"conf_range":(0.19,0.43),"endpoints":["","login"],"payload":"N/A","evidence":"SameSite absent (non-sensitive)"},
    {"name":"Generic HTTP 500 Error Pattern","type":"FP","severity":"MEDIUM","cvss":4.0,"owasp":"A05:2021","source":"FFuf","scanner_prob":0.65,"conf_range":(0.30,0.55),"endpoints":["api/","search"],"payload":"fuzz_string_1337","evidence":"HTTP 500 - validation, not SQLi"},
    {"name":"Unconfirmed SQL Regex Trigger","type":"FP","severity":"HIGH","cvss":5.0,"owasp":"A03:2021","source":"Loxs","scanner_prob":0.50,"conf_range":(0.40,0.65),"endpoints":["search","query"],"payload":"' OR 1=1","evidence":"Regex matched - not injection"},
    {"name":"X-Content-Type-Options Missing","type":"FP","severity":"LOW","cvss":2.4,"owasp":"A05:2021","source":"Loxs","scanner_prob":0.87,"conf_range":(0.14,0.36),"endpoints":["","assets/"],"payload":"N/A","evidence":"nosniff absent"},
    {"name":"Slow Response Timeout (>2000ms)","type":"FP","severity":"LOW","cvss":2.0,"owasp":"A04:2021","source":"VulnCore-A04","scanner_prob":0.60,"conf_range":(0.12,0.32),"endpoints":["dashboard","analytics"],"payload":"N/A","evidence":"2340ms - high load not injection"},
    {"name":"Unauthenticated Public Endpoint","type":"FP","severity":"MEDIUM","cvss":4.3,"owasp":"A01:2021","source":"VulnCore-A01","scanner_prob":0.70,"conf_range":(0.35,0.60),"endpoints":["api/public/status","healthcheck"],"payload":"GET no token","evidence":"HTTP 200 intentionally public"},
]

C = {
    "G":"\033[92m","Y":"\033[93m","R":"\033[91m","C":"\033[96m",
    "BD":"\033[1m","DM":"\033[2m","X":"\033[0m"
}
def col(k, t): return f"{C.get(k,'')}{t}{C['X']}"
def banner():
    print(col("C", """
  *** CORVUS-P BLIND SCAN SIMULATOR v1.0 ***
  ==========================================
  Nuclei | Dalfox | Loxs | FFuf | SQLMap
  Random Forest DS5 - Accuracy 94.2%
  ==========================================
"""))
    print(col("BD","  Corvus-P  |  Blind Scan Simulator  v1.0"))
    print(col("DM","  Nuclei / Dalfox / Loxs / FFuf / SQLMap + RF DS5 (94.2%)\n"))

def parse_url(u):
    u = u.strip()
    if not u: return ""
    if not u.startswith(("http://","https://")): u = "https://"+u
    return u

def get_domain(url):
    try: return urlparse(url).netloc or url
    except: return url

def delay(label, dur):
    sys.stdout.write(f"  {label} "); sys.stdout.flush()
    for _ in range(8): time.sleep(dur/8); sys.stdout.write("."); sys.stdout.flush()
    print(f" {col('G','ok')}")

def entropy(s):
    if not s: return 0.0
    p = [float(s.count(c))/len(s) for c in set(s)]
    return -sum(x*math.log(x,2) for x in p)

def sim_target(url, sid, rng, density):
    out, dom = [], get_domain(url)
    adj = min(1.0, density + (abs(hash(dom)) % 20)/100.0)
    for v in VULN_DB:
        prob = v["scanner_prob"] * (adj if v["type"]=="TP" else 1.0)
        if not rng.random() < prob: continue
        conf = round(rng.uniform(*v["conf_range"]), 4)
        ep = f"{url.rstrip('/')}/{rng.choice(v['endpoints']).lstrip('/')}"
        rs = rng.randint(800, 48000); st = rng.choice([200,200,302,400,500,403])
        out.append({
            "scan_id":sid,"target":url,"domain":dom,"endpoint":ep,
            "name":v["name"],"severity":v["severity"],"cvss":v["cvss"],
            "owasp_code":v["owasp"],"source":v["source"],
            "payload":v["payload"],"evidence":v["evidence"],
            "ground_truth_type":v["type"],
            "caido_request_verb":rng.choice(["GET","GET","POST","PUT"]),
            "caido_param_count":rng.randint(0,8),
            "caido_auth_headers_present":rng.choice([0,0,1]),
            "caido_content_type":rng.choice(["text/html","application/json"]),
            "caido_response_size_mean":rs,
            "caido_response_size_std":rng.randint(0,500),
            "caido_status_codes_seen":st,
            "caido_endpoint_depth":len([p for p in ep.split("/") if p and not p.startswith("http")]),
            "entropy_payload":round(entropy(v["payload"]),4),
            "length_ratio":round(rs/1000.0,4),
            "status_code_shift":1 if str(st) in ["500","403","401"] else 0,
            "dom_reflection_flag":0,
            "rf_confidence_score":conf,
            "rf_prediction":"Valid (TP)" if conf>=0.70 else "False Positive (FP)",
            "scanned_at":datetime.now(timezone.utc).isoformat(),
        })
    return out

def run_sim(targets, seed=42, density=0.5):
    rng = random.Random(seed); all_f = []
    print(col("BD",f"\n[*] Scanning {len(targets)} target(s)..."))
    print(col("DM","-"*55))
    for i,raw in enumerate(targets, 1):
        url = parse_url(raw)
        if not url: print(col("Y",f"  [{i:03d}] Skipped")); continue
        sid = f"SIM-{datetime.now().strftime('%Y%m%d')}-{i:04d}"
        dom = get_domain(url)
        print(f"\n{col('BD',f'[{i:03d}/{len(targets):03d}]')} {col('C',dom)}")
        print(col("DM",f"         URL: {url}"))
        delay("  Nuclei   (CVE templates)", rng.uniform(0.3,0.7))
        delay("  Dalfox   (XSS detection)", rng.uniform(0.2,0.5))
        delay("  Loxs     (header audit) ", rng.uniform(0.1,0.3))
        delay("  FFuf     (dir fuzzing)  ", rng.uniform(0.3,0.6))
        delay("  SQLMap   (injection)    ", rng.uniform(0.2,0.5))
        delay("  RF Model (confidence)   ", 0.15)
        F = sim_target(url, sid, rng, density)
        valid = [f for f in F if f["rf_prediction"]=="Valid (TP)"]
        fp    = [f for f in F if f["rf_prediction"]!="Valid (TP)"]
        print(f"  {col('G','[OK]')} Raw: {len(F)}  TP-type:{sum(1 for f in F if f['ground_truth_type']=='TP')}  FP-type:{sum(1 for f in F if f['ground_truth_type']=='FP')}")
        print(f"  {col('G','[OK]')} RF : {col('G',str(len(valid)))} Valid  |  {col('Y',str(len(fp)))} Suppressed FP")
        top = sorted(valid, key=lambda x:x["rf_confidence_score"],reverse=True)[:3]
        if top:
            print(col("DM","  +- Top findings:"))
            for f in top:
                bar = "#"*int(f["rf_confidence_score"]*10)
                sc = "R" if f["severity"] in ("CRITICAL","HIGH") else "Y"
                print(f"  |  {col(sc,f['severity'][:4])} [{bar:<10}] {f['rf_confidence_score']*100:.1f}%  {f['name']}")
            print(col("DM","  +-"))
        all_f.extend(F)
    return all_f

def print_summary(F):
    valid = [f for f in F if f["rf_prediction"]=="Valid (TP)"]
    supp  = [f for f in F if f["rf_prediction"]!="Valid (TP)"]
    sev   = {"CRITICAL":0,"HIGH":0,"MEDIUM":0,"LOW":0}
    for f in valid: sev[f["severity"]] = sev.get(f["severity"],0)+1
    scanners = {}
    for f in F:
        for t in f["source"].split("/"): scanners[t.strip()] = scanners.get(t.strip(),0)+1
    raw_fp = sum(1 for f in F if f["ground_truth_type"]=="FP")
    fp_p   = sum(1 for f in valid if f["ground_truth_type"]=="FP")
    fpr    = fp_p/raw_fp if raw_fp else 0.0
    prec   = (len(valid)-fp_p)/len(valid) if valid else 0.0
    print(col("BD","\n\n========== SIMULATION SUMMARY =========="))
    print(f"  Total raw findings   : {len(F)}")
    print(f"  Validated (RF>=70%)  : {col('G',str(len(valid)))}")
    print(f"  Suppressed FP        : {col('Y',str(len(supp)))}")
    print(f"\n  Severity breakdown (validated):")
    for sv,cl in [("CRITICAL","R"),("HIGH","R"),("MEDIUM","Y"),("LOW","DM")]:
        bar="#"*sev.get(sv,0); print(f"    {col(cl,sv.ljust(10))} {bar or '-'}  ({sev.get(sv,0)})")
    print(f"\n  Scanner contributions:")
    for t,cnt in sorted(scanners.items(),key=lambda x:-x[1]):
        bar="#"*min(cnt,20); print(f"    {t.ljust(25)} {bar}  ({cnt})")
    print(f"\n  RF Metrics:")
    print(f"    FPR       : {fpr*100:.1f}%")
    print(f"    Precision : {prec*100:.1f}%")
    print(f"    Model     : Baseline DS5 (94.2% Acc, 92.5% Prec)")

def save_csv(F, path):
    if not F: return
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
    fields = ["scan_id","target","domain","endpoint","name","severity","cvss","owasp_code","source","payload","evidence","ground_truth_type","caido_request_verb","caido_param_count","caido_auth_headers_present","caido_content_type","caido_response_size_mean","caido_response_size_std","caido_status_codes_seen","caido_endpoint_depth","entropy_payload","length_ratio","status_code_shift","dom_reflection_flag","rf_confidence_score","rf_prediction","scanned_at"]
    with open(path,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(F)
    print(col("G",f"\n  [[OK]] CSV saved -> {path}  ({len(F)} rows)"))

def save_json(F, path):
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
    with open(path,"w",encoding="utf-8") as f: json.dump(F,f,indent=2,ensure_ascii=False)
    print(col("G",f"  [[OK]] JSON saved -> {path}"))

def collect_interactive():
    print(col("BD","\n[?] Masukkan target URL (Enter kosong untuk selesai):\n"))
    urls, i = [], 1
    while True:
        try: raw = input(f"  URL {i:03d}: ").strip()
        except (EOFError, KeyboardInterrupt): break
        if not raw: break
        urls.append(raw); i += 1
    return urls

def collect_file(path):
    with open(path,"r",encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]

def main():
    p = argparse.ArgumentParser(description="Corvus-P Blind Scan Simulator")
    p.add_argument("--urls", type=str, default=None, help="Comma list OR .txt file path")
    p.add_argument("--output", type=str, default=None, help="CSV output path")
    p.add_argument("--json", type=str, default=None, help="JSON output path")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--density", type=float, default=0.5, help="Vuln density 0.0-1.0")
    args = p.parse_args()
    banner()
    if args.urls:
        if os.path.isfile(args.urls):
            targets = collect_file(args.urls)
            print(col("G",f"  [[OK]] Loaded {len(targets)} URLs from {args.urls}"))
        else:
            targets = [u.strip() for u in args.urls.split(",") if u.strip()]
            print(col("G",f"  [[OK]] Loaded {len(targets)} URL(s)"))
    else:
        targets = collect_interactive()
    if not targets: print(col("R","\n  [!] No targets. Exit.")); sys.exit(1) if not targets else None
    print(col("DM",f"\n  Targets ({len(targets)}):"))
    for u in targets: print(col("DM",f"    - {parse_url(u)}"))
    F = run_sim(targets, seed=args.seed, density=args.density)
    print_summary(F)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = args.output or f"datasets/sim_results_{ts}.csv"
    save_csv(F, csv_path)
    if args.json: save_json(F, args.json)
    print(col("C","\n  Simulasi selesai! Data siap untuk Bab IV skripsi.\n"))

if __name__ == "__main__":
    main()
