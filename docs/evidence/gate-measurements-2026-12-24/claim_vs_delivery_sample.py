import sys, json, re, subprocess, random, collections
from pathlib import Path
sys.path.insert(0,'.')
from plan_tool.review import detect_claim_vs_delivery, _plan_body_sections, _excise_fenced_code
from plan_tool.parser import parse_plan
root=Path('.').resolve(); S=Path(sys.argv[1]); (S/'pt').mkdir(exist_ok=True)
d=json.load(open(S/'replay_ext.json'))
def git(*a): return subprocess.run(['git',*a],capture_output=True,text=True).stdout
def ctx(p,token):
    acc=_excise_fenced_code(_plan_body_sections(p).get('acceptance criteria',''))
    items=re.split(r'\n(?=\s*(?:[-*]|\d+\.) )',acc)
    for it in items:
        for m in re.finditer(r'`([^`]+)`',it):
            if token in m.group(1).lower() or token in m.group(1):
                t=' '.join(it.split()); i=t.lower().find(token.lower())
                return t[max(0,i-220):i+180]
    return '?'
def files(plan):
    return {s.id:[s.title[:60],list(s.all_files)] for s in plan.steps}
out=[];plans={}
for o in d['ok']:
    f=o['plan']
    if not (o['first'].split()[-1]>'2026-10-21'): continue
    base=Path(f).name; live='docs/implementation-plans/'+base
    ah=None
    for path in (live,f):
        for h in git('log','--reverse','--format=%h','--',path).split():
            text=git('show',f'{h}:{path}')
            if text and not text.startswith('---'): text=text[text.find('\n---\n')+1:]
            if text.startswith('---'): ah=h;name=path;break
        if ah: break
    if not ah: print('nover',f); continue
    p=S/'pt'/Path(f).name; p.write_text(text)
    try: plan=parse_plan(p)
    except Exception as e: print('unparsed',f,str(e)[:80]); continue
    recs=detect_claim_vs_delivery(plan,root,plan_name=p.stem,plan_path=p)
    plans[f]=dict(commit=ah,files=files(plan),status=collections.Counter(s.status.value for s in plan.steps))
    slug=Path(f).stem.split('-',1)[1]
    green=git('log','--all','--format=%h','--fixed-strings',f'--grep=plan({slug}): step').split()
    changed=sorted({x for c in green for x in git('show','--name-only','--format=',c).split()})
    plans[f]['exec_commits']=green; plans[f]['exec_changed']=changed
    for r in recs:
        tok=r.title.split('`')[1]
        out.append(dict(plan=f,token=tok,commit=ah,ctx=ctx(p,tok),set='plantime'))
pop=[r for r in json.load(open(S/'replay.json'))['rows']]
random.seed(110)
samp=random.sample(pop,60)
for r in samp:
    p=Path(r['plan']); plan=parse_plan(p)
    plans.setdefault(r['plan'],dict(commit='HEAD',files=files(plan)))
    out.append(dict(plan=r['plan'],token=r['token'],commit=None,ctx=ctx(p,r['token']),set='sample190'))
# presence signals
for i,r in enumerate(out):
    r['i']=i
    tok=r['token']
    ref=r['commit'] or 'HEAD'
    hits=git('grep','-il','-F',tok,ref,'--','plan_tool','tests','integrations','*.toml','docs/*.md','*.md').split('\n')
    hits=[h.split(':',1)[1] if ref+':' in h else h for h in hits if h]
    hits=[h for h in hits if not h.startswith('docs/implementation-plans') and 'BACKLOG' not in h]
    declared={x for v in plans[r['plan']]['files'].values() for x in v[1]}
    r['pre_in']=hits[:4]; r['pre_n']=len(hits); r['pre_in_declared']=[h for h in hits if h in declared][:3]
    r['base']=name
    ch=plans[r['plan']].get('exec_changed',[])
    if r['set']=='plantime' and ch:
        g=plans[r['plan']]['exec_commits']
        diff=''.join(git('show','--format=','-U0',c) for c in g)
        cur=None;found=set()
        for l in diff.split('\n'):
            if l.startswith('+++ b/'): cur=l[6:]
            elif l[:1] in '+-' and tok in l.lower() and cur and 'implementation-plans' not in cur: found.add(cur)
        r['exec_token_in']=sorted(found)[:4]; r['exec_undeclared']=sorted(found-declared)[:4]
json.dump(dict(rows=out,plans=plans),open(S/'judge.json','w'))
print(len(out), sum(1 for r in out if r['set']=='plantime'))
