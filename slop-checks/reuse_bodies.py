"""Reuse list experiment, step 1 input: PR title, body and agent, and the bodies of issues linked to the PR, from the
AIDev snapshot (pull_request, related_issue, issue parquet files). Writes reuse-bodies.json (public PR text; kept out
of git like slop1c-items.jsonl). Run with an interpreter that has pandas: python3 reuse_bodies.py"""
import csv
import json
import os

import pandas as pd

AIDEV = os.environ.get("AIDEV", "/home/user/aidev")
HERE = os.path.dirname(os.path.abspath(__file__))

comments = [r for r in csv.DictReader(open(os.path.join(HERE, "slopc-kinds-agreed.csv"))) if r["kind"] == "function"]
pr = pd.read_parquet(f"{AIDEV}/pull_request.parquet", columns=["id", "number", "title", "body", "agent", "repo_url"])
pr["repo"] = pr.repo_url.str.replace("https://api.github.com/repos/", "", regex=False)
rel = pd.read_parquet(f"{AIDEV}/related_issue.parquet")
iss = pd.read_parquet(f"{AIDEV}/issue.parquet", columns=["id", "number", "title", "body", "html_url"])
out = {}
for c in comments:
    m = pr[(pr.repo == c["repo"]) & (pr.number == int(c["pr"]))].iloc[0]
    ids = rel[rel.pr_id == m.id].issue_id.tolist()
    issues = []
    for _, i in iss[iss.id.isin(ids)].iterrows():
        issues.append({"number": int(i.number), "title": i.title, "body": i.body or "", "url": i.html_url})
    out[c["comment_id"]] = {"repo": c["repo"], "pr": int(c["pr"]), "agent": m.agent, "title": m.title, "body": m.body or "",
                            "issues": issues}
json.dump(out, open(os.path.join(HERE, "reuse-bodies.json"), "w"), indent=1)
print(len(out), sum(bool(v["issues"]) for v in out.values()))
