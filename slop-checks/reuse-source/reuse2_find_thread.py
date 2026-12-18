import re, json, pandas as pd
exec(open('/tmp/reuse2/find.py').read().split("pr = pd.read_parquet")[0])
A='/home/user/aidev/'
pr = pd.read_parquet(A+'pull_request.parquet', columns=['id','number','agent','repo_id','repo_url','merged_at'])
repo = pd.read_parquet(A+'repository.parquet'); lang=dict(zip(repo.id, repo.language))
pr['lang']=pr.repo_id.map(lang); pr=pr[pr.lang.isin({'TypeScript','JavaScript','Python','Java'})]
pr['repo']=pr.repo_url.str.replace('https://api.github.com/repos/','',regex=False)
P=pr.set_index('id')
rows=[]
for f,tcol in [('pr_reviews','submitted_at'),('pr_comments','created_at')]:
    d=pd.read_parquet(A+f+'.parquet', columns=['id','pr_id','user','user_type','body',tcol])
    d=d[d.pr_id.isin(P.index) & (d.user_type!='Bot') & ~d.user.fillna('').str.contains(AGENT) & d.body.fillna('').str.contains(PATTERN)]
    for r in d.itertuples():
        names=set()
        for m in NAME.finditer(r.body):
            n=(m.group(1) or m.group(2)).split('.')[-1]
            if len(n)>=4 and n not in STOP and not n.isupper(): names.add(n)
        if not names: continue
        p=P.loc[r.pr_id]
        rows.append({'comment_id':f'{f}:{r.id}','repo':p.repo,'pr':int(p.number),'pr_id':int(r.pr_id),'agent':p.agent,'lang':p.lang,'time':str(getattr(r,tcol)),'names':sorted(names),'merged':not pd.isna(p.merged_at)})
print(len(rows), len({(x['repo'],x['pr']) for x in rows}))
json.dump(rows,open('/tmp/reuse2/cands2.json','w'))
