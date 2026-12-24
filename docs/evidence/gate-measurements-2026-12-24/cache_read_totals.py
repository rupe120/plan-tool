import json,glob,os,collections
n=collections.Counter();worst=(0,0,0,'')
seen=set()
for h in ('temp','bitbucket','github'):
    for base,dirs,files in os.walk(os.path.expanduser('~/'+h)):
        dirs[:]=[d for d in dirs if d not in ('node_modules','.git','.venv')]
        if not ('.streams' in base and '.plan-tool' in base): continue
        for f in files:
            per={};res=None;sub=False
            for l in open(os.path.join(base,f),errors='replace'):
                try:e=json.loads(l)
                except: continue
                if not isinstance(e,dict): continue
                if e.get('type')=='assistant':
                    m=e.get('message') or {}
                    if e.get('parent_tool_use_id'): sub=True; continue
                    u=m.get('usage') or {}
                    per[m.get('id')]=u.get('cache_read_input_tokens') or 0
                elif e.get('type')=='result': res=e
            if not res or len(per)<2: continue
            key=res.get('uuid') or res.get('session_id')
            if key in seen: continue
            seen.add(key)
            s=sum(per.values());r=(res.get('usage') or {}).get('cache_read_input_tokens') or 0
            if not s: continue
            n['multi']+=1; n['sub']+=sub; n['all_bdrk' if any('bdrk' in str(k) for k in per) else 'all_api']+=1
            if abs(s-r)>0.01*s:
                n['differ']+=1; n['differ_sub']+=sub; bk='bedrock' if any('bdrk' in str(k) for k in per) else 'api'; n[(bk,sub)]+=1
                if s-r>worst[0]: worst=(s-r,r,s,os.path.join(base,f))
print(n,worst)
