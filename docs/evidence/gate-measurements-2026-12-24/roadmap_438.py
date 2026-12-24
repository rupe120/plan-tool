import json,glob,os,re,sys,dataclasses as dc,collections,hashlib
from types import SimpleNamespace as NS
from plan_tool import roadmap_candidate_narrative as N
from plan_tool import roadmap_gates as G
V=os.environ['ROADMAP_VERSIONS'].rstrip('/')+'/'
KEYS={'domain':'01-domain.md','constraints':'02-constraints.md','components':'03-components.md','plans':'04-roadmap.md'}
def vdir(v): return V+v
def members(v): return N.parse_member_bytes({k:open(f'{V}{v}/{f}','rb').read() for k,f in KEYS.items()})
ev={os.path.basename(os.path.dirname(f)):json.load(open(f)) for f in glob.glob(V+'*/candidate-evidence.json')}
order=sorted(ev)
def rid(o): return o['row']['id'] if o['op']=='add-row' else o.get('row_id')
print('--- lineage/feedback')
for v in order:
    d=ev[v]; print(v[:8],'<-',d['predecessor_version_id'][:8],'root',d['root_version_id'][:8],sorted({o['feedback_id'] for o in d['normalized_operations']}))
print('--- #438')
rows=[]
for v in order:
    d=ev[v]; c=members(v); p=members(d['predecessor_version_id'])
    base=N.compute_candidate_narrative_evidence(c,p,feedback_free=True)
    carried={k:[r.removed_id for r in p[k].removals] for k in p if p[k].removals}
    own=collections.defaultdict(list)
    for o in d['normalized_operations']:
        if o['op']=='remove-row': own[o['artifact_key']].append(o['row_id'])
    c2=dict(c)
    for k,ids in own.items():
        c2[k]=dc.replace(c[k],removals=tuple(c[k].removals)+tuple(NS(removed_id=i) for i in ids))
    wide=N.compute_candidate_narrative_evidence(c2,p,feedback_free=True)
    old={(f.kind,f.artifact,f.row_id,f.start) for f in base.blocking_findings+base.evidence_items}
    new=[f for f in wide.blocking_findings+wide.evidence_items if (f.kind,f.artifact,f.row_id,f.start) not in old]
    print(v[:8],'own-removals',dict(own),'carried',carried,'baseline',len(old),'new',len(new))
    for f in new:
        body=c[{b:a for a,b in KEYS.items()}[f.artifact]].body
        para=[m.group(0) for m in re.finditer(r'(?ms)^(?![ \t]*$).+?(?=^[ \t]*$|\Z)',body) if m.start()<=f.start<m.end()][0]
        h=hashlib.sha256(para.encode()).hexdigest()[:8]
        rows.append((v[:8],f.kind,f.artifact,f.line,f.row_id,h,f.excerpt))
    # cross-artifact mentions, outside the proposed source
    for k,ids in own.items():
        for i in ids:
            for k2 in KEYS:
                if k2!=k:
                    n=len(re.findall(G._id_token_pattern(i),c[k2].body))
                    if n: print('   cross-artifact (not scanned):',i,'in',KEYS[k2],n)
for r in rows: print(r)
print('items',len(rows),'distinct (row,paragraph)',len({(r[4],r[5]) for r in rows}))

print('=== paragraphs for #438')
seen=set()
for v in order:
    d=ev[v]
    own={(o['artifact_key'],o['row_id']) for o in d['normalized_operations'] if o['op']=='remove-row'}
    if not own: continue
    c=members(v)
    for k,i in own:
        for m in re.finditer(r'(?ms)^(?![ \t]*$).+?(?=^[ \t]*$|\Z)',c[k].body):
            if re.search(G._id_token_pattern(i),m.group(0)):
                h=hashlib.sha256(m.group(0).encode()).hexdigest()[:8]
                if h not in seen:
                    seen.add(h); print('\n##',h,v[:8],i,'\n'+m.group(0))
