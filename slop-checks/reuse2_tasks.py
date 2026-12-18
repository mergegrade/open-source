"""Reuse list experiment round 2: one task per PR from reuse2-f.csv (REUSE-PREREGISTRATION-2.md), task text,
drops and Q1. Writes reuse2-tasks.csv (in git) and reuse2-tasks.jsonl (texts, kept out of git).
python3 reuse2_tasks.py (needs pandas and the AIDev parquet files)"""
import csv
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from reuse_tasks import MAX_CHARS  # noqa: E402
from reuse_text import first_paragraph, fixed_issues, mentions, original_prompt, scrub  # noqa: E402

csv.field_size_limit(10 ** 9)
AIDEV = os.environ.get("AIDEV", "/home/user/aidev")


def main():
    f = [r for r in csv.DictReader(open(os.path.join(HERE, "reuse2-f.csv")))]
    by_pr = {}
    for r in f:
        by_pr.setdefault((r["repo"], int(r["pr"])), []).append(r)
    pr = pd.read_parquet(f"{AIDEV}/pull_request.parquet", columns=["id", "number", "title", "body", "agent", "repo_url"])
    pr["repo"] = pr.repo_url.str.replace("https://api.github.com/repos/", "", regex=False)
    rel = pd.read_parquet(f"{AIDEV}/related_issue.parquet")
    iss = pd.read_parquet(f"{AIDEV}/issue.parquet", columns=["id", "number", "title", "body"])
    out, texts = [], []
    for (repo, num), rs in by_pr.items():
        xs = sorted({r["named"].split(".")[-1] for r in rs if r["named_in_f"] == "1"})
        m = pr[(pr.repo == repo) & (pr.number == num)].iloc[0]
        row = {"repo": repo, "pr": num, "agent": m.agent, "comments": ";".join(r["comment_id"] for r in rs), "family": rs[0]["family"],
               "base": rs[0]["base"], "x": ";".join(xs)}
        if not xs:
            out.append({**row, "status": "dropped", "reason": "X not in F (tree-sitter)"}); continue
        body = m.body or ""
        text, source, issue = original_prompt(body), "original_prompt", ""
        if not text:
            ids = rel[rel.pr_id == m.id].issue_id.tolist()
            issues = {int(i.number): i for _, i in iss[iss.id.isin(ids)].iterrows()}
            for n in fixed_issues(body, repo):
                if n in issues:
                    text, source, issue = f"{issues[n].title}\n\n{issues[n].body or ''}".strip(), "issue", n
                    break
                extra = os.path.join(HERE, "reuse-issues", f"{repo.replace('/', '__')}#{n}.json")
                if os.path.exists(extra):
                    i = json.load(open(extra))
                    text, source, issue = f"{i['title']}\n\n{i.get('body') or ''}".strip(), "issue", n
                    break
                out.append({**row, "status": "need_issue", "reason": f"issue #{n} not in AIDev"})
                text = "NEED"
                break
        if text == "NEED":
            continue
        if not text:
            earliest = min(rs, key=lambda r: r["commented"])
            new = [n for n in earliest["new_names"].split(";") if n]
            text, source = scrub(f"{m.title}\n\n{first_paragraph(body)}".strip(), new), "title_paragraph"
        text = text[:MAX_CHARS]
        row.update(source=source, issue=issue, chars=len(text))
        if any(mentions(text, x) for x in xs):
            out.append({**row, "status": "dropped", "reason": "task text names X"}); continue
        out.append({**row, "status": "task"})
        texts.append({"repo": repo, "pr": num, "base": rs[0]["base"], "x": xs, "source": source, "text": text})
    keys = ["repo", "pr", "agent", "comments", "family", "base", "x", "source", "issue", "chars", "status", "reason"]
    with open(os.path.join(HERE, "reuse2-tasks.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="ignore"); w.writeheader(); w.writerows(out)
    with open(os.path.join(HERE, "reuse2-tasks.jsonl"), "w") as fh:
        for t in texts:
            fh.write(json.dumps(t) + "\n")
    n = sum(r["status"] == "task" for r in out)
    print(f"tasks {n} of {len(out)}; Q1 {'pass' if n >= 20 else 'STOP (fewer than 20)'}")
    for r in out:
        print(r["repo"], r["pr"], r["x"], r.get("source", ""), r.get("chars", ""), r["status"], r.get("reason", ""))


if __name__ == "__main__":
    main()
