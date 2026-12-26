import json,glob,os,hashlib,re
sigs={}
for f in sorted(glob.glob('tools_output/*/caido_profile.json')):
    d=json.load(open(f,encoding='utf-8'))
    host=next(iter(d)).split('//')[-1] if d else ''
    norm=json.dumps({re.sub(r'^https?://[^/]+','HOST',k):v for k,v in d.items()},sort_keys=True)
    h=hashlib.md5(norm.encode()).hexdigest()[:10]
    sigs.setdefault(h,[]).append(os.path.basename(os.path.dirname(f)))
    print(os.path.basename(os.path.dirname(f))[:8], 'keys',len(d),'norm-hash',h)
print('distinct normalized:',len(sigs))
for h,v in sigs.items(): print(h,len(v))
