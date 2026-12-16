"""AIDev agent PRs of eligible repositories -> slop1-agent-candidates.csv (ids only, no code).

Eligible: repository language TypeScript, JavaScript or Python, not a fork, at least one merged
and one closed-unmerged agent PR in AIDev's pull_request table (repositories with 100+ stars).
Run: python3 -I slop1_candidates.py <dir with pull_request.parquet and repository.parquet>
"""
import sys
import pandas as pd

src = sys.argv[1]
pr = pd.read_parquet(f"{src}/pull_request.parquet", columns=["number", "agent", "state", "merged_at", "repo_id"])
rp = pd.read_parquet(f"{src}/repository.parquet", columns=["id", "language", "full_name", "is_forked", "stars"])
d = pr.merge(rp, left_on="repo_id", right_on="id")
d = d[d.language.isin(["TypeScript", "JavaScript", "Python"]) & (~d.is_forked) & (d.state == "closed")]
d["merged"] = d.merged_at.notna().astype(int)
g = d.groupby("full_name").merged.agg(["sum", "size"])
ok = g[(g["sum"] >= 1) & (g["size"] - g["sum"] >= 1)].index
d = d[d.full_name.isin(ok)].sort_values(["full_name", "number"])
d["group"] = d.language.map({"TypeScript": "js", "JavaScript": "js", "Python": "py"})
d[["full_name", "group", "language", "stars", "number", "agent", "merged"]].rename(columns={"full_name": "repo", "number": "pr"}).to_csv("slop1-agent-candidates.csv", index=False)
print(len(ok), "repositories,", len(d), "closed agent PRs")
