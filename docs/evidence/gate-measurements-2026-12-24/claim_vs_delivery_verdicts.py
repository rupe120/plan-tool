import json, sys, collections, csv
S=sys.argv[1]; d=json.load(open(S+'/judge.json'))
groups={
# plan-time set (indices 0-51)
'D':[0,5,13,16,18,22,24,28,32,34,41,49],
'C':[2,11,15,19,25,30,31,36,38,43,44,45,47,51],
'A':[1,3,4,6,7,8,9,10,12,14,17,20,21,23,26,27,29,33,35,37,39,40,42,46,48,50],
}
# sample-of-190 set
sample={
'A':[105,111,108,107,64,94,78,54,104,66,100,85,87,56,83,77,59,61,102,57,74,62,98,68,91,73],
'B':[76,97,110,52,69,99,65,60,88,67,70],
'C':[71,96,72,106,58,79,80,93,75,53,109,84,89],
'D':[103,95,81,82,63],
'E':[92,90],
'G':[55,101,86],
}
v={}
for g in (groups,sample):
    for c,l in g.items():
        for i in l:
            assert i not in v,i; v[i]=c
ids={r['i'] for r in d['rows']}
assert ids==set(v), (ids-set(v), set(v)-ids)
w=csv.writer(open(S+'/adjudication.tsv','w'),delimiter='\t')
w.writerow('i set plan token verdict cause plan_time commit criterion_excerpt'.split())
for r in sorted(d['rows'],key=lambda r:r['i']):
    w.writerow([r['i'],r['set'],r['plan'],r['token'],'FP',v[r['i']],'known' if r['commit'] else 'unavailable',r['commit'] or '',r['ctx']])
for s in ('sample190','plantime'):
    c=collections.Counter(v[r['i']] for r in d['rows'] if r['set']==s); print(s,sorted(c.items()),sum(c.values()))
