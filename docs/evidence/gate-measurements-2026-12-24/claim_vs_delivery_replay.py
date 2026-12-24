import sys, glob, json, collections
from pathlib import Path
sys.path.insert(0, '.')
from plan_tool.review import detect_claim_vs_delivery, _plan_body_sections
from plan_tool.parser import parse_plan as load_plan
root = Path('.').resolve()
files = sorted(glob.glob('docs/implementation-plans/*.md') + glob.glob('docs/implementation-plans/archive/*.md'))
rows=[]; ok=[]; bad=[]
for f in files:
    if f.endswith('README.md'): continue
    try: plan = load_plan(Path(f))
    except Exception as e:
        bad.append((f, str(e)[:100])); continue
    recs = detect_claim_vs_delivery(plan, root, plan_name=Path(f).stem, plan_path=Path(f))
    st = collections.Counter(str(getattr(s.status,'value',s.status)) for s in plan.steps)
    ok.append((f, len(recs), dict(st)))
    for r in recs:
        tok = r.title.split('`')[1]
        rows.append({'plan':f,'token':tok,'archived':'/archive/' in f,'status':dict(st)})
json.dump({'rows':rows,'ok':ok,'bad':bad}, open(Path(sys.argv[1])/'replay.json','w'), indent=1)
print(len(files), len(ok), len(bad), len(rows), sum(1 for o in ok if o[1]))
for b in bad: print(b)
for arch in (True, False):
    s=[o for o in ok if ('/archive/' in o[0])==arch]
    print(arch, len(s), sum(o[1] for o in s), sum(1 for o in s if all(k=='done' for k in o[2])))
    if not arch:
        for o in s: print(o)
