exec(open('roadmap_438.py').read().split("print('--- lineage")[0])
import collections
out=[]
for v in order:
    d=ev[v]; ops=d['normalized_operations']
    changed={(o['artifact_key'],rid(o)) for o in ops if o['op'] in('add-row','replace-row','remove-row')}
    corrected={(o['artifact_key'],o['span_id']) for o in ops if o['op']=='correct-prose'}
    spans={}
    for m in d['capsule']['full_members']:
        k=m['identity']['artifact_key']
        for s in m['source_spans']:
            spans[(k,s['span_id'])]=(tuple(s.get('owning_row_ids') or [s['row_id']]),s['text'])
    c=members(d['predecessor_version_id']); n=members(v)
    listed=[(k,sid,[o for o in ow if (k,o) in changed],txt) for (k,sid),(ow,txt) in spans.items() if (k,sid) not in corrected and any((k,o) in changed for o in ow)]
    print(v[:8],'changed',len(changed),'issued',len(spans),'corrected',len(corrected),'listed',len(listed))
    for k,sid,hit,txt in listed:
        still=txt.strip() in n[k].body
        out.append((v[:8],k,sid[-8:],hashlib.sha256(txt.encode()).hexdigest()[:8],hit,still,txt,d['root_version_id'][:8]))
json.dump(out,open('listed.json','w'),indent=1)
print('total',len(out),'distinct paragraphs',len({o[3] for o in out}))
for o in out: print(o[0],o[1],o[3],o[4],'intact' if o[5] else 'MODIFIED')
