import json, subprocess, time, sys, collections
BOTS=["copilot-swe-agent","devin-ai-integration","chatgpt-codex-connector","claude","openhands-agent"]
WIN="2026-06-01..2026-11-30"
out={}
def search(q,page):
    for attempt in range(5):
        r=subprocess.run(["gh","api","-X","GET","search/issues","-f",f"q={q}","-f","per_page=100","-f",f"page={page}"],capture_output=True,text=True)
        if r.returncode==0: return json.loads(r.stdout)
        print("err",r.stderr[:200],file=sys.stderr); time.sleep(30)
    return {"items":[],"total_count":0}
for b in BOTS:
    q=f"is:pr is:merged author:app/{b} merged:{WIN}"
    items=[];total=None
    for p in range(1,11):
        d=search(q,p); total=d.get("total_count")
        items+= [i["repository_url"].split("repos/")[1] for i in d.get("items",[])]
        time.sleep(2.5)
        if len(d.get("items",[]))<100: break
    out[b]={"total":total,"repos":collections.Counter(items)}
    print(b,total,len(items),file=sys.stderr)
json.dump({b:{"total":v["total"],"repos":dict(v["repos"])} for b,v in out.items()},open(sys.argv[1],"w"),indent=1)
