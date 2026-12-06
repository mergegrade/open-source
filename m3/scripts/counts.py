import json,subprocess,time,sys
st=json.load(open('stars.json'))
repos=[k for k,v in st.items() if v['stars']>=300 and not v['fork'] and v['lang'] not in ('C',)]
repos+=["microsoft/vscode-python-environments","microsoft/debugpy","microsoft/agent-framework","microsoft/rushstack"]
W="merged:2026-06-01..2026-11-30"
BOTS=["copilot-swe-agent","devin-ai-integration","claude"]
EXCL=" ".join(f"-author:app/{b}" for b in BOTS+["dependabot","renovate","github-actions","pre-commit-ci","copilot-pull-request-reviewer","renovate-bot","mergify"])
def cnt(q):
  for a in range(6):
    p=subprocess.run(["gh","api","-X","GET","search/issues","-f",f"q={q}","-f","per_page=1","--jq",".total_count"],capture_output=True,text=True)
    if p.returncode==0: time.sleep(3); return int(p.stdout)
    print("err",q[:60],p.stderr[:80],file=sys.stderr); time.sleep(60)
  return -1
out={}
for r in repos:
  row={"total":cnt(f"repo:{r} is:pr is:merged {W}")}
  for b in BOTS: row[b]=cnt(f"repo:{r} is:pr is:merged author:app/{b} {W}")
  row["human"]=cnt(f"repo:{r} is:pr is:merged {W} {EXCL}")
  out[r]=row; print(r,row,file=sys.stderr,flush=True)
  json.dump(out,open('counts.json','w'),indent=1)
