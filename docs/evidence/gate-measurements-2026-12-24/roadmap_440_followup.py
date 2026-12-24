import json,glob,hashlib,os
V=os.environ['ROADMAP_VERSIONS'].rstrip('/')+'/'
L=json.load(open('listed.json'))
def ev(v): return json.load(open(glob.glob(V+v+'*/candidate-evidence.json')[0]))
d=ev('8a802c3c')
for o in ev('191f8156')['normalized_operations']:
    s=[s for m in ev('191f8156')['capsule']['full_members'] for s in m['source_spans'] if s['span_id']==o['span_id']][0]
    print('FOLLOWUP corrected',hashlib.sha256(s['text'].encode()).hexdigest()[:8],o['artifact_key'],o['feedback_id'],'\n  NEW:',o['replacement'])
print()
for o in L:
    if o[0]=='8a802c3c': print('##',o[3],o[1],o[4],'\n'+o[6],'\n')
print('=== OPS 8a802c3c')
for o in d['normalized_operations']:
    if o['op']=='correct-prose': print('correct-prose',o['artifact_key'],o['replacement'][:150]);continue
    r=o.get('row') or {}
    print(o['op'],o['artifact_key'],o.get('row_id') or r.get('id'),json.dumps({k:v for k,v in r.items() if k not in('id',)}), 'ORDER='+json.dumps(o['ordering']) if o.get('ordering') else '', 'AMEND='+o['prose_amendment']['fragment'] if o.get('prose_amendment') else '')
