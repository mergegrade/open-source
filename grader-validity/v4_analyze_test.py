import numpy as np
import pandas as pd

from v4_analyze import clogit, file_table, or_ci, verdict, within_pr_concordance


def synthetic(effect, n_prs=300, seed=3):
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(n_prs):
        for i in range(4):
            score = rng.normal(75, 8)
            lines = int(rng.integers(50, 600))
            logit = -1 + effect * (score - 75) / 10 + 0.3 * np.log(lines / 200)
            rows.append({"pr_key": f"r#{p}", "score": score, "lines": lines, "changed": int(rng.integers(1, 80)), "group": int(rng.random() < 1 / (1 + np.exp(-logit)))})
    df = pd.DataFrame(rows)
    g = df.groupby("pr_key")["group"]
    df = df[g.transform("min").eq(0) & g.transform("max").eq(1)].reset_index(drop=True)
    df["score10"], df["log_lines"], df["log_changed"] = df["score"] / 10, np.log(df["lines"]), np.log1p(df["changed"])
    return df


def test_strong_effect_passes_and_none_does_not():
    df = synthetic(-0.8)
    o, lo, hi, _ = or_ci(clogit(df, ["score10", "log_lines", "log_changed"]), "score10")
    assert hi < 1 and verdict(df["pr_key"].nunique(), o, lo, hi) == "pass"
    assert within_pr_concordance(df, "score") > 0.6
    df0 = synthetic(0.0, n_prs=600)
    o0, lo0, hi0, _ = or_ci(clogit(df0, ["score10", "log_lines", "log_changed"]), "score10")
    assert lo0 < 1 < hi0


def test_file_table_groups():
    files = pd.DataFrame([
        {"repo": "a/b", "pr": 1, "path": "x.ts", "status": "modified", "additions": 3, "deletions": 1},
        {"repo": "a/b", "pr": 1, "path": "y.ts", "status": "modified", "additions": 5, "deletions": 0},
        {"repo": "a/b", "pr": 1, "path": "z.ts", "status": "modified", "additions": 5, "deletions": 0},
    ])
    comments = pd.DataFrame([
        {"id": 1, "repo": "a/b", "pr": 1, "path": "x.ts", "reply": 0},
        {"id": 2, "repo": "a/b", "pr": 1, "path": "z.ts", "reply": 0},
    ])
    labels = pd.DataFrame([{"id": 1, "label": "M"}, {"id": 2, "label": "O"}])
    scores = pd.DataFrame([{"key": f"a/b#1:{p}", "status": "scored", "score": s, "llm": 3.0, "lines": 100} for p, s in [("x.ts", 60), ("y.ts", 80), ("z.ts", 70)]])
    t = file_table(files, comments, labels, scores)
    assert dict(zip(t["path"], t["group"])) == {"x.ts": 1, "y.ts": 0}
