"""Agreed labels, positives and negatives for SLOP1C-PREREGISTRATION.md.

  python3 -I slop1c_targets.py labels      → slop1c-labels-agreed.csv, agreement report on stdout
  python3 -I slop1c_targets.py targets     → slop1c-targets.csv (evaluation positives and their negatives)
  python3 -I slop1c_targets.py devtest     → slop1c-targets-devtest.csv (3 development targets from Claude's
                                             labels only, to try the runner; never used for a verdict)

Agreement: a comment's class counts when both labellers give it. A comment is a bot comment, and never a
positive, when either labeller flags it. User decisions on disagreements (slop1c-labels-user.csv:
comment_id,class) override, once they exist.
"""
import csv
import os
import random
import sys
from collections import Counter

NEG_SEED = 20261220
POSITIVE = {"existing", "within_pr"}


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def last_labels(path):
    """The last row with a class for each comment (the codex runner appends retries)."""
    out = {}
    for r in rows(path):
        if r.get("class"):
            out[r["comment_id"]] = r
    return out


def agreed():
    claude, codex = last_labels("slop1c-labels-claude.csv"), last_labels("slop1c-labels-codex.csv")
    user = {r["comment_id"]: r["class"] for r in rows("slop1c-labels-user.csv")}
    out = []
    for cand in rows("slop1c-candidates.csv"):
        cid = cand["comment_id"]
        a, b = claude.get(cid), codex.get(cid)
        if not a or not b:
            continue
        bot = int(a["bot"]) or int(b["bot"])
        cls = a["class"] if a["class"] == b["class"] else user.get(cid, "")
        out.append({**cand, "claude": a["class"], "codex": b["class"], "bot": bot, "class": cls})
    return out


def report(items):
    n = len(items)
    same = sum(i["claude"] == i["codex"] for i in items)
    print(f"labelled by both: {n}, class agreement {same}/{n} = {same / n:.1%}" if n else "no overlap yet")
    print("agreed (non-bot) by split:", Counter((i["split"], i["class"]) for i in items if i["class"] and not i["bot"]))
    pos = [i for i in items if i["class"] == "existing" and not i["bot"]]
    print("agreed existing positives (comments):", len(pos), "PRs:", len({i["key"] for i in pos}))
    print("pairs (claude, codex):", Counter((i["claude"], i["codex"]) for i in items).most_common(20))


def write(path, out, keys):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(out)


def targets(items, split="eval"):
    pos = sorted((i for i in items if i["class"] in POSITIVE and not i["bot"] and i["split"] == split), key=lambda i: int(i["comment_id"]))
    out, seen, order = [], set(), []
    for i in pos:
        k = (i["repo"], i["pr"], i["original_commit_id"])
        if k not in seen:
            seen.add(k)
            out.append({"key": f"{i['repo']}#{i['pr']}@{i['original_commit_id'][:12]}", "role": "pos", "repo": i["repo"], "pr": i["pr"], "commit": i["original_commit_id"], "language": i["language"]})
        if i["key"] not in order:
            order.append(i["key"])
    pool = sorted((r for r in rows("slop1c-negpool.csv") if r["split"] == split), key=lambda r: r["key"])
    lang = {i["key"]: (i["repo"], i["language"]) for i in pos}
    rng, taken = random.Random(NEG_SEED), set()
    for key in order:
        repo, language = lang[key]
        same = [r for r in pool if r["repo"] == repo and r["key"] not in taken]
        if len(same) < 2:
            same = [r for r in pool if r["language"] == language and r["key"] not in taken]
        for r in rng.sample(same, min(2, len(same))):
            taken.add(r["key"])
            out.append({"key": r["key"], "role": "neg", "repo": r["repo"], "pr": r["pr"], "commit": "", "language": r["language"]})
    return out


KEYS = ["key", "role", "repo", "pr", "commit", "language"]

if __name__ == "__main__":
    step = sys.argv[1]
    if step == "labels":
        items = agreed()
        report(items)
        write("slop1c-labels-agreed.csv", items, list(items[0].keys()) if items else ["comment_id"])
    elif step == "targets":
        out = targets(agreed())
        write("slop1c-targets.csv", out, KEYS)
        print(Counter(t["role"] for t in out))
    elif step == "devtest":
        claude = last_labels("slop1c-labels-claude.csv")
        items = [{**c, "class": claude[c["comment_id"]]["class"], "bot": int(claude[c["comment_id"]]["bot"])} for c in rows("slop1c-candidates.csv")]
        out = targets(items, split="dev")
        pick = [t for t in out if t["role"] == "pos"][:2] + [t for t in out if t["role"] == "neg"][:1]
        write("slop1c-targets-devtest.csv", pick, KEYS)
        print(pick)
