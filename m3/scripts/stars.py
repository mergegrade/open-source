import json,subprocess,sys
rs=json.load(open('cands.json')); out={}
for i in range(0,len(rs),50):
  parts=[]
  for j,r in enumerate(rs[i:i+50]):
    o,n=r.split('/',1)
    parts.append(f'r{j}: repository(owner:{json.dumps(o)},name:{json.dumps(n)}){{nameWithOwner stargazerCount isFork isArchived primaryLanguage{{name}} pullRequests(states:MERGED){{totalCount}}}}')
  q='query{'+' '.join(parts)+'}'
  p=subprocess.run(['gh','api','graphql','-f',f'query={q}'],capture_output=True,text=True)
  d=json.loads(p.stdout or '{}').get('data') or {}
  for v in d.values():
    if v: out[v['nameWithOwner']]={'stars':v['stargazerCount'],'lang':(v['primaryLanguage'] or {}).get('name'),'fork':v['isFork'],'archived':v['isArchived'],'mergedAll':v['pullRequests']['totalCount']}
json.dump(out,open('stars.json','w'))
big=sorted([(v['stars'],k,v['lang']) for k,v in out.items() if v['stars']>=300 and not v['fork']],reverse=True)
print(len(out),len(big))
for s,k,l in big: print(s,k,l)
