"""Reuse list experiment, step 1 (REUSE-PREREGISTRATION.md): task text per accepted X, drops, and Q1.

  python3 reuse_tasks.py

Reads reuse-f.csv, reuse-x.csv (X per comment, from the reader) and reuse-bodies.json. Writes reuse-tasks.csv
(metadata, in git) and reuse-tasks.jsonl (task texts, public PR and issue text, kept out of git).
"""
import csv
csv.field_size_limit(10**9)
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from reuse_text import first_paragraph, fixed_issues, mentions, original_prompt, scrub  # noqa: E402

MAX_CHARS = 6000
KEYS = ["comment_id", "split", "repo", "pr", "family", "x", "x_from", "source", "issue", "chars", "cut", "status", "reason"]


def issue_text(body, repo, issues):
    by_number = {i["number"]: i for i in issues}
    for n in fixed_issues(body, repo):
        if n in by_number:
            i = by_number[n]
            return f"{i['title']}\n\n{i['body']}".strip(), n
        extra = os.path.join(HERE, "reuse-issues", f"{repo.replace('/', '__')}#{n}.json")
        if os.path.exists(extra):
            i = json.load(open(extra))
            return f"{i['title']}\n\n{i.get('body') or ''}".strip(), n
    return None, None


def task_text(b, new_names):
    op = original_prompt(b["body"])
    if op:
        return op, "original_prompt", ""
    text, n = issue_text(b["body"], b["repo"], b["issues"])
    if text:
        return text, "issue", n
    para = first_paragraph(b["body"])
    return scrub(f"{b['title']}\n\n{para}".strip(), new_names), "title_paragraph", ""


def main():
    f_rows = {r["comment_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "reuse-f.csv")))}
    x_rows = {r["comment_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "reuse-x.csv")))}
    bodies = json.load(open(os.path.join(HERE, "reuse-bodies.json")))
    out, texts = [], []
    for cid, f in f_rows.items():
        x = x_rows.get(cid, {})
        row = {k: f.get(k, "") for k in ("comment_id", "split", "repo", "pr", "family")}
        row.update({"x": x.get("x", ""), "x_from": x.get("x_from", "")})
        if not row["x"]:
            out.append({**row, "status": "dropped", "reason": x.get("reason") or f.get("error") or "no X"})
            continue
        new_names = [n for n in f.get("new_names", "").split(";") if n]
        text, source, issue = task_text(bodies[cid], new_names)
        cut = len(text) > MAX_CHARS
        text = text[:MAX_CHARS]
        row.update({"source": source, "issue": issue, "chars": len(text), "cut": int(cut)})
        if mentions(text, row["x"]):
            out.append({**row, "status": "dropped", "reason": "task text names X"})
            continue
        out.append({**row, "status": "task"})
        texts.append({"comment_id": cid, "repo": f["repo"], "pr": f["pr"], "base": f["base"], "x": row["x"], "source": source,
                      "text": text})
    with open(os.path.join(HERE, "reuse-tasks.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, KEYS, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    with open(os.path.join(HERE, "reuse-tasks.jsonl"), "w") as fh:
        for t in texts:
            fh.write(json.dumps(t) + "\n")
    n = sum(r["status"] == "task" for r in out)
    print(f"tasks {n} of {len(out)}; Q1 {'pass' if n >= 25 else 'STOP (fewer than 25)'}")


if __name__ == "__main__":
    main()
