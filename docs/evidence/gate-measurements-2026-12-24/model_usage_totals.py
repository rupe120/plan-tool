import json,os,collections
F=('input_tokens','cache_read_input_tokens','cache_creation_input_tokens')
M=('inputTokens','cacheReadInputTokens','cacheCreationInputTokens')
seen=set();rows=[];orig=None
for h in ('temp','bitbucket','github'):
    for base,dirs,files in os.walk(os.path.expanduser('~/'+h)):
        dirs[:]=[d for d in dirs if d not in ('node_modules','.git','.venv')]
        if not ('.streams' in base and '.plan-tool' in base): continue
        for f in files:
            main={};sub={};res=None
            for l in open(os.path.join(base,f),errors='replace'):
                try:e=json.loads(l)
                except: continue
                if not isinstance(e,dict): continue
                if e.get('type')=='assistant':
                    m=e.get('message') or {}
                    (sub if e.get('parent_tool_use_id') else main)[m.get('id')]=m.get('usage') or {}
                elif e.get('type')=='result': res=e
            if not res or not isinstance(res.get('usage'),dict) or not main: continue
            k=res.get('uuid') or (res.get('session_id'),res.get('total_cost_usd'))
            if k in seen: continue
            seen.add(k)
            u=res['usage'];mu=res.get('modelUsage') or {}
            R=[u.get(x) or 0 for x in F]
            S=[sum(v.get(x) or 0 for v in main.values()) for x in F]
            A=[S[i]+sum(v.get(F[i]) or 0 for v in sub.values()) for i in range(3)]
            U=[sum(v.get(x) or 0 for v in mu.values()) for x in M]
            rows.append(dict(R=R,S=S,A=A,U=U,n=len(main),sub=len(sub),models=len(mu),bdrk=any('bdrk' in str(x) for x in main),f=os.path.join(base,f),
                out=u.get('output_tokens') or 0,uout=sum(v.get('outputTokens') or 0 for v in mu.values()),
                cost=res.get('total_cost_usd'),mcost=sum(v.get('costUSD') or 0 for v in mu.values()),turns=res.get('num_turns')))
def near(a,b): return all(abs(x-y)<=max(1,0.01*max(x,y)) for x,y in zip(a,b))
C=collections.Counter()
for r in rows:
    C['all']+=1
    C['no_modelUsage']+=not r['models']
    C['R==S']+=near(r['R'],r['S']); C['U==R']+=near(r['U'],r['R']); C['U==A']+=near(r['U'],r['A'])
    C['multi_model']+=r['models']>1; C['subagent']+=bool(r['sub'])
    if r['models']: C['cost==mcost']+=abs((r['cost'] or 0)-r['mcost'])<1e-6
    U,R,A=r['U'],r['R'],r['A']
    if r['models']:
        C['U<R somewhere']+=any(u<0.99*x for u,x in zip(U,R)); C['U<A somewhere']+=any(u<0.99*x for u,x in zip(U,A))
print(C)
