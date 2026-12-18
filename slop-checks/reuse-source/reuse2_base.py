import json, os, subprocess, sys, shutil, tempfile
sys.path.insert(0,'/home/user/open-source/slop-checks')
from slopc_functions import checked, extract
from concurrent.futures import ThreadPoolExecutor
r=json.load(open('/tmp/reuse2/checked.json'))
n=[x for x in r if x.get('newly')]
groups={}
for x in n: groups.setdefault((x['repo'],x['base']),[]).append(x)
def git(d,*a,inp=None):
    p=subprocess.run(['git',*a],cwd=d,capture_output=True,timeout=1800,input=inp)
    if p.returncode and a[0]!='grep': raise RuntimeError(p.stderr.decode()[-200:])
    return p.stdout
def one(key):
    repo,base=key; xs=groups[key]
    d=tempfile.mkdtemp(prefix='rb-',dir='/tmp/reuse2')
    try:
        git(d,'init','-q'); git(d,'fetch','-q','--depth=1','https://github.com/'+repo,base)
        names=sorted({m for x in xs for m in x['newly']})
        defs={}
        for nm in names:
            files=[f.split(':',1)[1] for f in git(d,'grep','-l','-w',nm,base).decode().split('\n') if f]
            for f in files:
                if not checked(f): continue
                text=git(d,'show',f'{base}:{f}').decode('utf8','replace')
                if len(text)>512*1024: continue
                try: fns=extract(f,text)
                except Exception: continue
                if any(fn['name']==nm for fn in fns): defs.setdefault(nm,[]).append(f)
        return [{**x,'at_base':{m:defs[m][:3] for m in x['newly'] if m in defs}} for x in xs]
    except Exception as e:
        return [{**x,'at_base':None,'err2':str(e)[:150]} for x in xs]
    finally: shutil.rmtree(d,ignore_errors=True)
out=[]
with ThreadPoolExecutor(6) as ex:
    for i,res in enumerate(ex.map(one,list(groups))):
        out.extend(res); print(i,len(groups),flush=True)
json.dump(out,open('/tmp/reuse2/based.json','w'))
ok=[x for x in out if x.get('at_base')]
print('with X at base:',len(ok),'PRs',len({(x['repo'],x['pr']) for x in ok}),'repos',len({x['repo'] for x in ok}),'errors',sum(1 for x in out if x.get('at_base') is None))
