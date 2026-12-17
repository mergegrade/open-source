"""AI slop check 1c: maintainer review comments that point at duplicated code, from AIDev.

Writes
  slop1c-candidates.csv  ids, split and location of each candidate comment (no comment text, no code)
  slop1c-items.jsonl     what the labellers read: comment body and the tail of its diff hunk (kept out of git)
  slop1c-negpool.csv     agent PRs reviewed by people (3+ human inline comments) with no candidate comment

Run: python3 -I slop1c_candidates.py <dir with AIDev pull_request, repository, pr_review_comments parquet>
Rules: SLOP1C-PREREGISTRATION.md.
"""
import hashlib
import json
import re
import sys

import pandas as pd

SPLIT_SEED = "20261219"
LANGS = {"TypeScript", "JavaScript", "Python", "Java"}
MIN_STARS = 100
NEG_MIN_COMMENTS = 3
HUNK_TAIL = 12
BODY_MAX = 2000
AGENT_ACCOUNT = re.compile(r"\[bot\]|copilot|codex|claude|devin|cursor|jules", re.I)
PATTERN = re.compile(
    r"(?:already (?:exists|have|has|implemented|defined|available)|duplicat|reuse|re-use"
    r"|existing (?:helper|util|function|method|component|hook|implementation|code)"
    r"|use the existing|copy[- ]?past|\bDRY\b)",
    re.I,
)
HUNK_HEAD = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def split_of(repo: str) -> str:
    """Development 40% / evaluation 60%, by repository, from a fixed hash."""
    h = int(hashlib.sha256(f"{SPLIT_SEED}:{repo}".encode()).hexdigest(), 16)
    return "dev" if h % 100 < 40 else "eval"


def commented_line(hunk: str):
    """New-file line number of the hunk's last line (the line GitHub attaches the comment to); None for a
    comment on a removed line or an unreadable hunk."""
    lines = hunk.split("\n") if isinstance(hunk, str) else []
    m = HUNK_HEAD.match(lines[0]) if lines else None
    if not m:
        return None
    line = int(m.group(1)) - 1
    for text in lines[1:]:
        if not text.startswith("-"):
            line += 1
    return None if lines[-1].startswith("-") else line


def load(src: str):
    pr = pd.read_parquet(f"{src}/pull_request.parquet", columns=["id", "number", "agent", "state", "merged_at", "repo_id", "user"])
    rp = pd.read_parquet(f"{src}/repository.parquet", columns=["id", "language", "full_name", "stars"])
    rp = rp[rp.language.isin(LANGS) & (rp.stars >= MIN_STARS)].rename(columns={"id": "rid"})
    pr = pr.merge(rp, left_on="repo_id", right_on="rid")
    pr["key"] = pr.full_name + "#" + pr.number.astype(str)
    rc = pd.read_parquet(
        f"{src}/pr_review_comments.parquet",
        columns=["id", "user", "user_type", "body", "pull_request_url", "path", "diff_hunk", "original_commit_id", "created_at", "in_reply_to_id"],
    )
    url = rc.pull_request_url.str.extract(r"repos/([^/]+/[^/]+)/pulls/(\d+)$")
    rc["key"] = url[0] + "#" + url[1]
    rc = rc.merge(pr[["key", "full_name", "number", "language", "agent", "merged_at", "user"]].rename(columns={"user": "author"}), on="key")
    human = (rc.user_type != "Bot") & (rc.user != rc.author) & ~rc.user.fillna("").str.contains(AGENT_ACCOUNT)
    return pr, rc[human]


def main(src: str) -> None:
    pr, rc = load(src)
    top = rc[rc.in_reply_to_id.isna()]
    cand = top[top.body.fillna("").str.contains(PATTERN)].copy().sort_values("id")
    cand["split"] = cand.full_name.map(split_of)
    cand["line"] = cand.diff_hunk.map(commented_line)
    cand["merged"] = cand.merged_at.notna().astype(int)
    cols = ["id", "key", "full_name", "number", "language", "agent", "merged", "split", "path", "line", "original_commit_id", "created_at"]
    cand[cols].rename(columns={"full_name": "repo", "number": "pr", "id": "comment_id"}).to_csv("slop1c-candidates.csv", index=False)
    with open("slop1c-items.jsonl", "w") as f:
        for r in cand.itertuples():
            tail = "\n".join(str(r.diff_hunk or "").split("\n")[-HUNK_TAIL:])
            f.write(json.dumps({"comment_id": int(r.id), "repo": r.full_name, "path": r.path, "body": str(r.body)[:BODY_MAX], "hunk_tail": tail}) + "\n")
    per = rc.groupby("key").size()
    flagged = set(rc[rc.body.fillna("").str.contains(PATTERN)].key)
    neg = sorted(k for k, n in per.items() if n >= NEG_MIN_COMMENTS and k not in flagged)
    info = pr.drop_duplicates("key").set_index("key")
    pd.DataFrame(
        {
            "key": neg,
            "repo": [info.at[k, "full_name"] for k in neg],
            "pr": [info.at[k, "number"] for k in neg],
            "language": [info.at[k, "language"] for k in neg],
            "split": [split_of(info.at[k, "full_name"]) for k in neg],
            "human_comments": [int(per[k]) for k in neg],
        }
    ).to_csv("slop1c-negpool.csv", index=False)
    print(len(cand), "candidate comments,", cand.key.nunique(), "PRs,", cand.full_name.nunique(), "repos;", len(neg), "negative pool PRs")
    print(cand.groupby("split").key.nunique().to_dict())


if __name__ == "__main__":
    main(sys.argv[1])
