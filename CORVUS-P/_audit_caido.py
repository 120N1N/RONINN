import json,glob,os
for f in sorted(glob.glob('tools_output/*/caido_profile.json'))[:16]:
    d=json.load(open(f,encoding='utf-8'))
    host=next(iter(d)) if d else ''
    print(os.path.basename(os.path.dirname(f)), len(d), host, list(d.keys())[:3])
