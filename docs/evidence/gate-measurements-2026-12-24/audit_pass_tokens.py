import json,os,collections
seen=set();T=collections.defaultdict(list)
for h in ('temp','bitbucket','github'):
    for base,dirs,files in os.walk(os.path.expanduser('~/'+h)):
        dirs[:]=[d for d in dirs if d not in ('node_modules','.git','.venv')]
        if '/.plan-tool/runs/' not in base+'/': continue
        for f in files:
            if not f.endswith('.jsonl') or f in seen: continue
            seen.add(f)
            txt=open(os.path.join(base,f),errors='replace').read()
            if 'audit_pass_end' not in txt: continue
            cap=None;calls=[]
            for l in txt.splitlines():
                if '"audit_pass_end"' in l[:600]: cap=cap or json.loads(l)['cap']
                elif '"claude_call_end"' in l[:600]:
                    e=json.loads(l)
                    if e.get('phase')=='plan_audit': calls.append(e)
            if cap!=3: continue
            for e in calls:
                i,o=e.get('tokens_input'),e.get('tokens_output')
                if i is None or o is None: continue
                n=(i-(e.get('cache_read_tokens') or 0)) if e.get('input_includes_cached') else i+(e.get('cache_creation_tokens') or 0)
                T[e.get('attempt')].append(n+o)
for k,v in sorted(T.items()): v.sort(); print(k,len(v),round(sum(v)/len(v)),v[len(v)//2])
