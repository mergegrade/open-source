import json, subprocess, time, sys, collections
AUTHORS={"copilot-swe-agent":"app/copilot-swe-agent","devin-ai-integration":"app/devin-ai-integration","claude":"app/claude","openhands-agent":"openhands-agent"}
LANGS=["python","typescript","javascript"]
WINS=["2026-06-01..2026-08-31","2026-09-01..2026-11-30"]
res=collections.defaultdict(collections.Counter); totals={}
def search(q,page):
    for a in range(5):
        r=subprocess.run(["gh","api","-X","GET","search/issues","-f",f"q={q}","-f","per_page=100","-f",f"page={page}"],capture_output=True,text=True)
        if r.returncode==0: return json.loads(r.stdout)
        print("err",r.stderr[:150],file=sys.stderr); time.sleep(40)
    return {"items":[]}
for b,a in AUTHORS.items():
  for l in LANGS:
    for w in WINS:
      q=f"is:pr is:merged author:{a} language:{l} merged:{w}"
      seen=0
      for p in range(1,11):
        d=search(q,p); its=d.get("items",[])
        if p==1: totals[q]=d.get("total_count")
        for i in its: res[b][i["repository_url"].split("repos/")[1]]+=1
        seen+=len(its); time.sleep(2.2)
        if len(its)<100: break
      print(q,totals[q],seen,file=sys.stderr,flush=True)
json.dump({"totals":totals,"repos":{b:dict(c) for b,c in res.items()}},open(sys.argv[1],"w"),indent=1)
