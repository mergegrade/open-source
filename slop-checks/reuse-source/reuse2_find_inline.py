import re, json, pandas as pd
A='/home/user/aidev/'
PATTERN = re.compile(r"(?:already (?:exists|have|has|implemented|defined|available)|duplicat|reuse|re-use|existing (?:helper|util|utility|function|method|component|hook|implementation|code|logic)|use the existing|instead of (?:re)?(?:implement|writ|creat|defin)|copy[- ]?past|\bDRY\b)", re.I)
AGENT = re.compile(r"\[bot\]|copilot|codex|claude|devin|cursor|jules", re.I)
NAME = re.compile(r"`([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)(?:\([^`]*\))?`|\b([A-Za-z_$][\w$]*)\(\)")
STOP = {'true','false','null','None','undefined','this','self','return','const','let','var','async','await','import','export','function','class','new','string','number','int','dict','list','map','set','get','len','str','print','console','log','any'}
pr = pd.read_parquet(A+'pull_request.parquet', columns=['id','number','agent','repo_id','repo_url','state','merged_at'])
repo = pd.read_parquet(A+'repository.parquet')
print(repo.columns.tolist())
lang = dict(zip(repo.id, repo.language)) if 'language' in repo.columns else {}
pr['lang'] = pr.repo_id.map(lang)
pr = pr[pr.lang.isin({'TypeScript','JavaScript','Python','Java'})]
pr['repo'] = pr.repo_url.str.replace('https://api.github.com/repos/','',regex=False)
rc = pd.read_parquet(A+'pr_review_comments.parquet', columns=['id','user','user_type','path','original_commit_id','body','pull_request_url','created_at','in_reply_to_id'])
rc['repo'] = rc.pull_request_url.str.extract(r'repos/([^/]+/[^/]+)/pulls')[0]
rc['number'] = rc.pull_request_url.str.extract(r'/pulls/(\d+)')[0].astype(int)
rc = rc[(rc.user_type!='Bot') & ~rc.user.fillna('').str.contains(AGENT)]
rc = rc[rc.body.fillna('').str.contains(PATTERN)]
rc = rc.merge(pr[['repo','number','id','agent','lang','state','merged_at']].rename(columns={'id':'pr_id'}), on=['repo','number'])
rows=[]
for r in rc.itertuples():
    names=set()
    for m in NAME.finditer(r.body):
        n=(m.group(1) or m.group(2)).split('.')[-1]
        if len(n)>=4 and n not in STOP and not n.isupper(): names.add(n)
    if names: rows.append({'comment_id':r.id,'repo':r.repo,'pr':r.number,'pr_id':r.pr_id,'agent':r.agent,'lang':r.lang,'path':r.path,'commit':r.original_commit_id,'names':sorted(names),'merged':not pd.isna(r.merged_at),'reply':not pd.isna(r.in_reply_to_id)})
print('inline pattern comments in 4 langs (human):', len(rc), 'with a name:', len(rows), 'PRs:', len({(x['repo'],x['pr']) for x in rows}), 'repos:', len({x['repo'] for x in rows}))
json.dump(rows, open('/tmp/reuse2/cands.json','w'))
# non-inline
for f,col in [('pr_reviews','pr_id'),('pr_comments','pr_id')]:
    d=pd.read_parquet(A+f+'.parquet', columns=['pr_id','user','user_type','body'])
    d=d[d.pr_id.isin(set(pr.id)) & (d.user_type!='Bot') & ~d.user.fillna('').str.contains(AGENT) & d.body.fillna('').str.contains(PATTERN)]
    named=d[d.body.str.contains(NAME)]
    print(f, 'pattern', len(d), 'with name', len(named), 'PRs', named.pr_id.nunique())
