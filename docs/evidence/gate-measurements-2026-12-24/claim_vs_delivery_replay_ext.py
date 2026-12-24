import sys, glob, json, re, subprocess, collections
from pathlib import Path
sys.path.insert(0, '.')
from plan_tool.review import detect_claim_vs_delivery
from plan_tool.parser import parse_plan
root = Path('.').resolve()
S=Path(sys.argv[1]); (S/'stripped').mkdir(exist_ok=True)
rows=[];ok=[];bad=[]
for f in sorted(glob.glob('docs/implementation-plans/*.md')+glob.glob('docs/implementation-plans/archive/*.md')):
    if f.endswith('README.md'): continue
    t=Path(f).read_text()
    p=Path(f); banner=False
    if not t.startswith('---'):
        i=t.find('\n---\n')
        if i<0: bad.append((f,'no frontmatter'));continue
        p=S/'stripped'/Path(f).name; p.write_text(t[i+1:]); banner=True
    try: plan=parse_plan(p)
    except Exception as e: bad.append((f,str(e).replace('\n',' ')[:120]));continue
    add=subprocess.run(['git','log','--follow','--diff-filter=A','--format=%h %ad','--date=short','--',f],capture_output=True,text=True).stdout.split('\n')
    add=[x for x in add if x]; first=add[-1] if add else 'none'
    st=collections.Counter(str(getattr(s.status,'value',s.status)) for s in plan.steps)
    done = set(st)=={'done'}
    recs=detect_claim_vs_delivery(plan,root,plan_name=Path(f).stem,plan_path=p)
    ok.append(dict(plan=f,n=len(recs),first=first,done=done,banner=banner,archived='/archive/' in f))
    for r in recs:
        rows.append(dict(plan=f,token=r.title.split('`')[1],first=first,done=done,banner=banner,archived='/archive/' in f,path=str(p)))
json.dump(dict(rows=rows,ok=ok,bad=bad),open(S/'replay_ext.json','w'),indent=1)
def summ(sel,name):
    s=[o for o in ok if sel(o)]; print(name,'plans',len(s),'with findings',sum(1 for o in s if o['n']),'findings',sum(o['n'] for o in s))
summ(lambda o:not o['banner'],'as-is');summ(lambda o:o['banner'],'banner');summ(lambda o:o['done'],'done');summ(lambda o:not o['archived'],'live')
summ(lambda o:o['first'].split()[-1]>'2026-10-21','post-squash')
summ(lambda o:o['done'] and o['first'].split()[-1]>'2026-10-21','post-squash done')
print(len(bad), collections.Counter(b[1][:50] for b in bad))
