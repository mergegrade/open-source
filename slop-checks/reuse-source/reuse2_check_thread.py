import json, os, re, subprocess, sys, threading, csv
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
R='/tmp/reuse2/repos'
cands=json.load(open('/tmp/reuse2/cands2.json'))
prc=pd.read_parquet('/home/user/aidev/pr_commits.parquet',columns=['sha','pr_id'])
ids={c['pr_id'] for c in cands}
prc=prc[prc.pr_id.isin(ids)]
shas=prc.groupby('pr_id').sha.apply(set).to_dict()
locks={}
SRC=re.compile(r'\.(ts|tsx|js|jsx|mjs|cjs|py|java)$')
def git(d,*a,timeout=600):
    p=subprocess.run(['git',*a],cwd=d,capture_output=True,text=True,timeout=timeout)
    if p.returncode: raise RuntimeError(' '.join(a[:2])+': '+(p.stderr.strip().splitlines() or ['?'])[-1][:150])
    return p.stdout
def repo(r):
    d=os.path.join(R,r.replace('/','__'))
    if not os.path.isdir(d+'/.git'):
        os.makedirs(d,exist_ok=True); git(d,'init','-q'); git(d,'remote','add','origin','https://github.com/'+r)
    return d
def plus(diff, names):
    found={}; path=None
    for l in diff.split('\n'):
        if l.startswith('+++ '): path=l[6:] if l.startswith('+++ b/') else None
        elif l.startswith('+') and path and SRC.search(path):
            for n in names:
                if re.search(r'(?<![\w$])'+re.escape(n)+r'\s*(?:<[^>()]*>)?\(|::'+re.escape(n)+r'\b', l):
                    found.setdefault(n,[]).append(path)
    return found
def one(pr_key, cs):
    repo_name, num, pr_id = pr_key
    d=repo(repo_name)
    lk=locks.setdefault(repo_name, threading.Lock())
    with lk:
        n=len(shas.get(pr_id,()))+3
        try: git(d,'fetch','-q','--filter=blob:none',f'--depth={min(n,400)}','origin',f'refs/pull/{num}/head:refs/pr/{num}')
        except RuntimeError as e: return [{**c,'status':'no_head','err':str(e)} for c in cs]
        head=git(d,'rev-parse',f'refs/pr/{num}').strip()
        chain=git(d,'rev-list','--first-parent',head).split()
        prs=shas.get(pr_id,set())
        base=next((x for x in chain if x not in prs),None)
        if base is None: return [{**c,'status':'no_base'} for c in cs]
        out=[]
        names=sorted({n for c in cs for n in c['names']})
        try: dfin=git(d,'diff','-U0','--no-color',base,head)
        except RuntimeError as e: return [{**c,'status':'diff_err','err':str(e)} for c in cs]
        pf=plus(dfin,names)
        from datetime import datetime
        log=[l.split(' ',1) for l in git(d,'log','--first-parent','--format=%H %cI',head).split('\n') if l]
        dates=[(h,datetime.fromisoformat(t)) for h,t in log]
        for c in cs:
            t=datetime.fromisoformat(c['time'].replace('Z','+00:00'))
            if t.tzinfo is None:
                from datetime import timezone; t=t.replace(tzinfo=timezone.utc)
            commented=next((h for h,dt in dates if (h in prs or h==base) and dt<=t), base)
            try: dc=git(d,'diff','-U0','--no-color',base,commented) if commented!=base else ''
            except RuntimeError as e:
                out.append({**c,'status':'no_commented','err':str(e),'base':base,'head':head}); continue
            pc=plus(dc,c['names'])
            newly=[n for n in c['names'] if n in pf and n not in pc]
            out.append({**c,'status':'ok','base':base,'head':head,'commented':commented,'newly':newly})
        return out
groups={}
for c in cands: groups.setdefault((c['repo'],c['pr'],c['pr_id']),[]).append(c)
res=[]
with ThreadPoolExecutor(8) as ex:
    futs={ex.submit(one,k,v):k for k,v in groups.items()}
    for i,f in enumerate(futs):
        try: res.extend(f.result())
        except Exception as e: res.extend({**c,'status':'error','err':str(e)[:150]} for c in groups[futs[f]])
        if i%20==0: print(i,len(groups),flush=True)
json.dump(res,open('/tmp/reuse2/checked2.json','w'))
from collections import Counter
print(Counter(r['status'] for r in res)); print('newly', sum(1 for r in res if r.get('newly')))
