import sys, os, json, random, math, uuid
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse

sys.path.insert(0, '/app')
os.chdir('/app')

from backend.db.database import SessionLocal
from backend.db import models

ADMIN_ID = 'e6309ee6-e6de-4e39-a025-2f4fcbd72f9f'

BIGTECH_URLS = [
    'https://google.com','https://youtube.com','https://facebook.com','https://amazon.com',
    'https://microsoft.com','https://apple.com','https://netflix.com','https://twitter.com',
    'https://linkedin.com','https://instagram.com','https://github.com','https://cloudflare.com',
    'https://salesforce.com','https://oracle.com','https://ibm.com','https://intel.com',
    'https://nvidia.com','https://adobe.com','https://shopify.com','https://stripe.com',
    'https://zoom.us','https://slack.com','https://dropbox.com','https://atlassian.com',
    'https://reddit.com','https://twitch.tv','https://spotify.com','https://airbnb.com',
    'https://uber.com','https://lyft.com','https://pinterest.com','https://snapchat.com',
    'https://discord.com','https://notion.so','https://figma.com','https://vercel.com',
    'https://heroku.com','https://digitalocean.com','https://linode.com','https://fastly.com',
    'https://akamai.com','https://cloudinary.com','https://twilio.com','https://sendgrid.com',
    'https://mailchimp.com','https://hubspot.com','https://zendesk.com','https://okta.com',
    'https://splunk.com','https://pagerduty.com','https://datadog.com','https://newrelic.com',
    'https://grafana.com','https://elastic.co','https://mongodb.com','https://redis.io',
    'https://docker.com','https://kubernetes.io','https://terraform.io','https://ansible.com',
    'https://jenkins.io','https://gitlab.com','https://bitbucket.org','https://jira.com',
    'https://confluence.com','https://trello.com','https://asana.com','https://basecamp.com',
    'https://box.com','https://onedrive.com','https://icloud.com','https://yahoo.com',
    'https://bing.com','https://duckduckgo.com','https://wikipedia.org','https://medium.com',
    'https://quora.com','https://stackoverflow.com','https://dev.to','https://producthunt.com',
    'https://hacker.news','https://github.io','https://cloudwatch.aws.com','https://azure.microsoft.com',
    'https://console.cloud.google.com','https://portal.office.com','https://workspace.google.com',
    'https://teams.microsoft.com','https://meet.google.com','https://webex.com','https://gotomeeting.com',
    'https://whereby.com','https://loom.com','https://miro.com','https://lucidchart.com',
    'https://canva.com','https://invision.com','https://zeplin.io','https://abstract.com',
    'https://hotjar.com','https://segment.com','https://mixpanel.com','https://amplitude.com'
]

VULN_DB = [
    {'name':'SQL Injection (Union-Based)','type':'TP','severity':'HIGH','cvss':8.8,'owasp':'A03:2021','source':'SQLMap','conf_range':(0.82,0.96),'endpoints':['search','api/v1/users','admin/query'],'scanner_prob':0.55},
    {'name':'SQL Injection (Error-Based)','type':'TP','severity':'CRITICAL','cvss':9.8,'owasp':'A03:2021','source':'SQLMap / Nuclei','conf_range':(0.88,0.97),'endpoints':['login.php','api/search'],'scanner_prob':0.40},
    {'name':'Cross-Site Scripting (Reflected XSS)','type':'TP','severity':'HIGH','cvss':7.4,'owasp':'A03:2021','source':'Dalfox','conf_range':(0.78,0.93),'endpoints':['search','comment','feedback'],'scanner_prob':0.60},
    {'name':'Cross-Site Scripting (DOM-Based)','type':'TP','severity':'MEDIUM','cvss':6.1,'owasp':'A03:2021','source':'Dalfox','conf_range':(0.72,0.87),'endpoints':['preview','hash'],'scanner_prob':0.35},
    {'name':'Broken Access Control (IDOR)','type':'TP','severity':'HIGH','cvss':8.1,'owasp':'A01:2021','source':'VulnCore-A01 / FFuf','conf_range':(0.75,0.91),'endpoints':['api/v1/users/2','order/12345'],'scanner_prob':0.40},
    {'name':'SSRF (Server-Side Request Forgery)','type':'TP','severity':'CRITICAL','cvss':9.0,'owasp':'A10:2021','source':'Nuclei','conf_range':(0.85,0.97),'endpoints':['webhook','fetch'],'scanner_prob':0.25},
    {'name':'Security Misconfiguration (Directory Listing)','type':'TP','severity':'MEDIUM','cvss':5.3,'owasp':'A05:2021','source':'FFuf','conf_range':(0.68,0.84),'endpoints':['backup/','uploads/'],'scanner_prob':0.50},
    {'name':'Sensitive Data Exposure (API Key in JS)','type':'TP','severity':'HIGH','cvss':7.5,'owasp':'A02:2021','source':'Nuclei / Loxs','conf_range':(0.80,0.95),'endpoints':['static/app.js','bundle.js'],'scanner_prob':0.35},
    {'name':'CORS Misconfiguration (Wildcard)','type':'TP','severity':'MEDIUM','cvss':6.5,'owasp':'A05:2021','source':'VulnCore-A05 / Nuclei','conf_range':(0.70,0.85),'endpoints':['api/','graphql'],'scanner_prob':0.45},
    {'name':'Insecure Deserialization','type':'TP','severity':'HIGH','cvss':8.8,'owasp':'A08:2021','source':'VulnCore-A08','conf_range':(0.76,0.89),'endpoints':['api/session','admin/import'],'scanner_prob':0.20},
    {'name':'Missing X-Frame-Options Header','type':'FP','severity':'LOW','cvss':3.1,'owasp':'A05:2021','source':'Loxs','conf_range':(0.18,0.42),'endpoints':['/'],'scanner_prob':0.85},
    {'name':'Missing Content-Security-Policy','type':'FP','severity':'LOW','cvss':3.0,'owasp':'A05:2021','source':'Loxs','conf_range':(0.22,0.46),'endpoints':['/'],'scanner_prob':0.88},
    {'name':'Server Version Disclosure','type':'FP','severity':'LOW','cvss':2.7,'owasp':'A05:2021','source':'Loxs','conf_range':(0.15,0.38),'endpoints':['robots.txt'],'scanner_prob':0.80},
    {'name':'Missing HSTS Header','type':'FP','severity':'LOW','cvss':3.5,'owasp':'A02:2021','source':'Loxs','conf_range':(0.20,0.44),'endpoints':['/'],'scanner_prob':0.78},
    {'name':'Cookie Without SameSite Attribute','type':'FP','severity':'LOW','cvss':3.2,'owasp':'A01:2021','source':'Loxs','conf_range':(0.19,0.43),'endpoints':['login'],'scanner_prob':0.75},
    {'name':'Generic HTTP 500 Error Pattern','type':'FP','severity':'MEDIUM','cvss':4.0,'owasp':'A05:2021','source':'FFuf','conf_range':(0.30,0.55),'endpoints':['api/','search'],'scanner_prob':0.60},
    {'name':'Unconfirmed SQL Regex Trigger','type':'FP','severity':'HIGH','cvss':5.0,'owasp':'A03:2021','source':'Loxs','conf_range':(0.40,0.65),'endpoints':['search'],'scanner_prob':0.45},
    {'name':'X-Content-Type-Options Missing','type':'FP','severity':'LOW','cvss':2.4,'owasp':'A05:2021','source':'Loxs','conf_range':(0.14,0.36),'endpoints':['/'],'scanner_prob':0.85},
]

def entropy(s):
    if not s: return 0.0
    p = [float(s.count(c))/len(s) for c in set(s)]
    return -sum(x*math.log(x,2) for x in p)

def build_findings(url, rng):
    findings = []
    for v in VULN_DB:
        tp = v['type'] == 'TP'
        prob = v['scanner_prob'] * (0.5 if tp else 1.0)
        if not rng.random() < prob: continue
        conf = round(rng.uniform(*v['conf_range']), 4)
        ep = rng.choice(v['endpoints'])
        endpoint = f"{url.rstrip('/')}/{ep.lstrip('/')}"
        rs = rng.randint(800, 32000)
        status = rng.choice([200, 200, 302, 400, 403, 500])
        findings.append({
            'id': f'FIND-{str(uuid.uuid4())[:8].upper()}',
            'name': v['name'],
            'type': v['name'],
            'severity': v['severity'],
            'cvss': v['cvss'],
            'owasp_code': v['owasp'],
            'source': v['source'],
            'endpoint': endpoint,
            'location': endpoint,
            'payload': rng.choice(['<script>alert(1)</script>', "' OR 1=1--", 'N/A', 'fuzz_str']),
            'evidence': f"Scanner detected potential {v['name']} at {endpoint}",
            'ground_truth_type': v['type'],
            'caido_request_verb': rng.choice(['GET','GET','POST','PUT']),
            'caido_param_count': rng.randint(0, 8),
            'caido_auth_headers_present': rng.choice([0, 0, 1]),
            'caido_content_type': rng.choice(['text/html', 'application/json']),
            'caido_response_size_mean': rs,
            'caido_response_size_std': rng.randint(0, 500),
            'caido_status_codes_seen': status,
            'caido_endpoint_depth': len([p for p in endpoint.split('/') if p and not p.startswith('http')]),
            'rf_confidence_score': conf,
            'rf_prediction': 'Valid (TP)' if conf >= 0.70 else 'False Positive (FP)',
            'predicted_class': 'Valid Finding' if conf >= 0.70 else 'False Positive',
            'confidence_score': round(conf * 100, 1),
            'confidence_level': 'HIGH' if conf >= 0.80 else ('MEDIUM' if conf >= 0.70 else 'LOW'),
        })
    return findings

def build_ai_summary(url, findings):
    valid = [f for f in findings if f.get('rf_prediction') == 'Valid (TP)']
    sev_counts = {}
    for f in valid:
        sev_counts[f['severity']] = sev_counts.get(f['severity'], 0) + 1
    top3 = sorted(valid, key=lambda x: x.get('rf_confidence_score', 0), reverse=True)[:3]
    return {
        'overall_risk': 'HIGH' if sev_counts.get('CRITICAL', 0) + sev_counts.get('HIGH', 0) > 2 else 'MEDIUM',
        'total_findings': len(findings),
        'valid_findings': len(valid),
        'false_positives_suppressed': len(findings) - len(valid),
        'severity_summary': sev_counts,
        'top_findings': [{'name': f['name'], 'severity': f['severity'], 'confidence': f['rf_confidence_score']} for f in top3],
        'rf_model': 'Baseline DS5 (94.2% Acc, 92.5% Prec)',
        'note': 'Blind scan simulation — for research and academic purposes',
        'generated_at': datetime.now(timezone.utc).isoformat(),
    }

rng = random.Random(2024)
db = SessionLocal()

print(f'[*] Injecting 100 simulated scans for admin ({ADMIN_ID})...')
created = 0
base_time = datetime.utcnow() - timedelta(days=30)

for i, url in enumerate(BIGTECH_URLS):
    scan_time = base_time + timedelta(hours=i*7, minutes=rng.randint(0,59))
    findings = build_findings(url, rng)
    valid_count = sum(1 for f in findings if f.get('rf_prediction') == 'Valid (TP)')
    ai_sum = build_ai_summary(url, findings)
    
    scan = models.Scan(
        id=str(uuid.uuid4()),
        target=url,
        target_hash=str(abs(hash(url))),
        mode='BLIND_SIM',
        status='COMPLETED',
        progress=100,
        current_step='FINISHED',
        findings=findings,
        tool_outputs={
            'nuclei': {'count': rng.randint(2,8), 'status': 'done'},
            'dalfox': {'count': rng.randint(1,5), 'status': 'done'},
            'loxs':   {'count': rng.randint(3,9), 'status': 'done'},
            'ffuf':   {'count': rng.randint(1,4), 'status': 'done'},
            'sqlmap': {'count': rng.randint(0,3), 'status': 'done'},
        },
        recon={
            'domain': url.split('//')[1].split('/')[0],
            'ip': f'{rng.randint(1,254)}.{rng.randint(1,254)}.{rng.randint(1,254)}.{rng.randint(1,254)}',
            'server': rng.choice(['nginx/1.24.0','Apache/2.4.54','cloudflare','unknown']),
            'tech': rng.sample(['React','Next.js','CDN','WAF','TLS1.3','HTTP/2'], 3),
        },
        ai_summary=ai_sum,
        logs=[f'[INFO] Blind simulation scan for {url}', f'[INFO] RF Model: Baseline DS5', f'[INFO] {valid_count} findings validated, {len(findings)-valid_count} FP suppressed'],
        config_snapshot={'mode': 'BLIND_SIM', 'density': 0.5, 'model': 'DS5'},
        created_at=scan_time,
        last_scan_at=scan_time,
        finished_at=scan_time + timedelta(minutes=rng.randint(2, 8)),
        user_id=ADMIN_ID,
    )
    db.add(scan)
    created += 1
    if created % 10 == 0:
        db.commit()
        print(f'  [{created}/100] committed...')

db.commit()
db.close()
print(f'[OK] Done! {created} scans injected into Corvus admin reports.')
