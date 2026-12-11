"""V6b: task and pair counts per subset, from labels and patch headers only (no score is read). python3 v6b_counts.py <data-dir>"""
import csv,gzip,json,re,sys,collections
data=sys.argv[1]
meta={(r['model_id'],r['task_id']):r for r in (json.loads(l) for l in gzip.open(data+'/gate1_1269_runs.jsonl.gz','rt'))}
runs=list(csv.DictReader(open('v6-runs.csv')))
status={}
for l in open('v6-scores.jsonl'):
    x=json.loads(l); status[x['key']]=x['status']   # status only, no score values
def flags(m):
    J=m['judges'].values()
    return dict(nonsub=any(v.get('substantive_improvement') is False for v in J),
                behav=any(v.get('behavior_preserved') is False or v.get('no_regression') is False for v in J),
                files=len(set(re.findall(r'(?m)^diff --git a/(\S+)',m['candidate_patch'] or ''))))
def pairs(rows,keep_un):
    by=collections.defaultdict(lambda:[0,0])
    for r in rows:
        if r['resolved']=='1': by[r['task_id']][0]+=1
        elif keep_un(r): by[r['task_id']][1]+=1
    p={t:a*b for t,(a,b) in by.items() if a and b}
    return len(p),sum(p.values())
for scope in ('all patches','scored'):
    rows=[r for r in runs if r['outcome'] in('ok','file_untouched','deleted_or_renamed')]
    if scope=='scored': rows=[r for r in rows if status.get(f"after:{r['model_id']}:{r['task_id']}")=='scored']
    for r in rows: r.update(flags(meta[(r['model_id'],r['task_id'])]))
    un=[r for r in rows if r['resolved']=='0']
    print(f'== {scope}: runs {len(rows)}, unresolved {len(un)}, behav-flagged {sum(r["behav"] for r in un)}, single-file {sum(r["files"]==1 for r in rows)}')
    print(' V6 all          ',pairs(rows,lambda r:True))
    print(' 2a nonsub       ',pairs(rows,lambda r:r['nonsub']))
    print(' 2b no behav flag',pairs(rows,lambda r:not r['behav']))
    single=[r for r in rows if r['files']==1]
    print(' 3 single-file   ',pairs(single,lambda r:True))
    for c in sorted({r['category'] for r in rows}):
        print('   3 single',c,pairs([r for r in single if r['category']==c],lambda r:True), ' all-files',c,pairs([r for r in rows if r['category']==c],lambda r:True))
