import json,glob,os,collections
homes=[os.path.expanduser('~/'+d) for d in ('temp','bitbucket','github')]
logs=[]
for h in homes:
    for base,dirs,files in os.walk(h):
        dirs[:]=[d for d in dirs if d not in ('node_modules','.git','.venv')]
        if '/.plan-tool/runs/' in base+'/':
            logs+=[os.path.join(base,f) for f in files if f.endswith('.jsonl')]
seen_runs=set();roots_n=collections.Counter();cap3=collections.Counter();long_=collections.Counter();alln=0
for f in logs:
    seen={}
    for l in open(f,errors='replace'):
        head=l[:600]
        if '"audit_pass_end"' in head:
            e=json.loads(l)
            seen[e['pass_number']]=(e['cap'],e.get('material_new_count') or 0)
        elif '"backend_spawn"' in head:
            e=json.loads(l)
            if e.get('backend') in ('cursor','agy') and (e.get('prompt_bytes') or 0)>=131072:
                long_[(e['backend'],'n')]+=1; long_['max']=max(long_['max'],e['prompt_bytes'])
    key=os.path.basename(f)
    if key in seen_runs: continue
    seen_runs.add(key)
    if 1 in seen and seen[1][0]==3:
        roots_n[f.split("/.plan-tool/")[0].replace(os.path.expanduser("~"),"~")]+=1
        for n,(c,m) in seen.items(): cap3[(n,'ran')]+=1; cap3[(n,'added')]+=m>0
print(len(logs),sorted(cap3.items()),long_)
print(len(seen_runs)); print(len(roots_n), roots_n.most_common(12))
