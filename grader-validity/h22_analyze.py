"""H22 (h22-PREREGISTRATION.md): do the analyzer's line findings sit near the lines where
reviewers ask for maintainability changes, more than findings placed at random?

    python h22_analyze.py targets            # writes h22-targets.csv (top-level M/O comments)
    H2X_DATA=~/h2x-data python h22_analyze.py analyze [measures]
        # reads h20-measures.jsonl and the fetched files (to place each comment), writes
        # h22-comments.csv (ids, lines, hits; no source text) and results-h22.md
"""
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261214
DRAWS = 1000
WINDOW = 3
TAIL = 8
MIN_COMMENTS = 100
EXT = re.compile(r"\.(ts|tsx|js|jsx|mjs|cjs|py)$")
HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def targets():
    c = pd.DataFrame(jsonl("v4-comments.jsonl"))
    lab = pd.DataFrame(jsonl("v4-labels-final.jsonl")).drop_duplicates("id")
    c["id"] = c["id"].astype(str)
    c = c[(c["reply"] == 0) & c["path"].str.contains(EXT)].merge(lab.assign(id=lab["id"].astype(str)), on="id")
    out = c[["id", "label", "repo", "pr", "path", "commit"]].rename(columns={"commit": "sha"})
    out.to_csv("h22-targets.csv", index=False)
    print(out["label"].value_counts().to_dict(), "-> h22-targets.csv")


def hunk_new_side(hunk):
    """(new-side lines of the hunk, header line of the last one or None, last line is left side)."""
    lines = hunk.replace("\r\n", "\n").split("\n")
    header = HEADER.match(lines[0]) if lines else None
    body = lines[1:] if header else lines
    body = [l for l in body if not l.startswith("\\")]
    if not body or body[-1].startswith("-"):
        return [], None, True
    new = [l[1:] if l[:1] in (" ", "+") else l for l in body if not l.startswith("-")]
    last = int(header.group(1)) + len(new) - 1 if header else None
    return new, last, False


def locate(hunk, file_lines):
    """1-based line the comment is on, or (None, reason)."""
    new, header_line, left = hunk_new_side(hunk)
    if left:
        return None, "left_side"
    tail = [l.rstrip() for l in new[-TAIL:]]
    m = len(tail)
    if m == 0:
        return None, "empty_hunk"
    fl = [l.rstrip() for l in file_lines]
    hits = [i + m for i in range(len(fl) - m + 1) if fl[i : i + m] == tail]
    if len(hits) == 1:
        return hits[0], "matched"
    if len(hits) > 1 and header_line in hits:
        return header_line, "header"
    return None, "no_match" if not hits else "ambiguous"


def file_lines(root, repo, sha, path):
    text = (Path(root) / repo / sha / path).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    if text.endswith("\n"):
        text = text[:-1]
    return text.split("\n") if text else []


def nearest(lines, L):
    """(distance, index) of the finding line nearest to L; (inf, -1) if none."""
    if not len(lines):
        return np.inf, -1
    d = np.abs(np.asarray(lines) - L)
    i = int(d.argmin())
    return float(d[i]), i


def null_shares(groups, n_comments, window, rng, spans=False):
    """Shares of hits over DRAWS random placements. groups: list of (N, findings, comment lines)."""
    hits = np.zeros(DRAWS)
    for N, finds, Ls in groups:
        if not finds or N == 0:
            continue
        Ls = np.asarray(Ls)
        if spans:
            lens = np.array([e - s for s, e in finds])
            for d in range(DRAWS):
                starts = rng.integers(1, np.maximum(N - lens, 1) + 1)
                lo, hi = starts - window, starts + lens + window
                hits[d] += ((Ls[:, None] >= lo[None, :]) & (Ls[:, None] <= hi[None, :])).any(axis=1).sum()
            continue
        k = min(len(finds), N)
        for d in range(DRAWS):
            pos = rng.choice(N, k, replace=False) + 1
            hits[d] += (np.abs(Ls[:, None] - pos[None, :]) <= window).any(axis=1).sum()
    return hits / n_comments


def test(rows, window, rng, key="flines", spans=False):
    """Observed share, null 97.5th percentile, one-sided p, for comment rows with located lines."""
    groups = []
    obs = 0
    for _, g in rows.groupby("mkey"):
        finds = g.iloc[0][key]
        Ls = g["L"].to_numpy()
        if spans:
            obs += sum(any(s - window <= L <= e + window for s, e in finds) for L in Ls)
        else:
            obs += sum(bool(finds) and min(abs(f - L) for f in finds) <= window for L in Ls)
        groups.append((int(g.iloc[0]["N"]), finds, Ls))
    n = len(rows)
    share = obs / n
    null = null_shares(groups, n, window, rng, spans)
    return {"n": n, "share": share, "q975": float(np.percentile(null, 97.5)), "null_mean": float(null.mean()),
            "p": (1 + int((null >= share).sum())) / (DRAWS + 1)}


def build(measures_path):
    root = os.environ.get("H2X_DATA", str(Path.home() / "h2x-data"))
    t = pd.read_csv("h22-targets.csv", dtype={"id": str})
    m = pd.DataFrame(jsonl(measures_path))
    m["mkey"] = m["repo"] + "@" + m["sha"] + ":" + m["path"]
    m = m.drop_duplicates("mkey").set_index("mkey")
    t["mkey"] = t["repo"] + "@" + t["sha"] + ":" + t["path"]
    t["status"] = t["mkey"].map(m["status"]).fillna("not_measured")
    hunks = {str(c["id"]): c["hunk"] for c in jsonl("v4-comments.jsonl")}
    cache = {}
    Ls, reasons = [], []
    for _, r in t.iterrows():
        if r["status"] != "ok":
            Ls.append(None); reasons.append(r["status"]); continue
        if r["mkey"] not in cache:
            cache[r["mkey"]] = file_lines(root, r["repo"], r["sha"], r["path"])
        L, why = locate(hunks[r["id"]], cache[r["mkey"]])
        Ls.append(L); reasons.append(why)
    t["L"], t["locate"] = Ls, reasons
    ok = t[t["L"].notna()].copy()
    ok["L"] = ok["L"].astype(int)
    ok["N"] = ok["mkey"].map(m["lines"]).astype(int)
    fs = ok["mkey"].map(m["findings"])
    ok["flines"] = fs.map(lambda f: sorted({x["line"] for x in f}))
    ok["first15"] = fs.map(lambda f: sorted({x["line"] for x in sorted(f, key=lambda x: x["line"])[:15]}))
    ok["spans"] = fs.map(lambda f: sorted({(x["line"], x["endLine"]) for x in f}))
    ok["lang"] = np.where(ok["path"].str.endswith(".py"), "Python", "JS/TS")

    def nearest_rule(r):
        d, i = nearest([x["line"] for x in m.loc[r["mkey"], "findings"]], r["L"])
        return (d, m.loc[r["mkey"], "findings"][i]["rule"] if i >= 0 else "")

    near = ok.apply(nearest_rule, axis=1)
    ok["dist"] = [d for d, _ in near]
    ok["rule"] = [x for _, x in near]
    return t, ok


def line(name, r):
    return f"| {name} | {r['n']} | {r['share']:.1%} | {r['null_mean']:.1%} | {r['q975']:.1%} | {r['p']:.3f} |"


def analyze(measures_path):
    t, ok = build(measures_path)
    rng = np.random.default_rng(SEED)
    M, O = ok[ok["label"] == "M"], ok[ok["label"] == "O"]
    main = test(M, WINDOW, rng)
    if main["n"] < MIN_COMMENTS:
        verdict = f"no verdict (only {main['n']} comments, below {MIN_COMMENTS})"
    else:
        verdict = "pass" if main["share"] > main["q975"] else "not shown"
    rows = [line("**M, ±3 (primary)**", main), line("O, ±3", test(O, WINDOW, rng))]
    rows += [line("M, first 15 findings, ±3", test(M, WINDOW, rng, key="first15")),
             line("M, ±0", test(M, 0, rng)), line("M, ±10", test(M, 10, rng)),
             line("M, spans ±3", test(M, WINDOW, rng, key="spans", spans=True))]
    for lang in ["JS/TS", "Python"]:
        sub = M[M["lang"] == lang]
        if len(sub) >= 20:
            rows.append(line(f"M {lang}, ±3", test(sub, WINDOW, rng)))
    with_f = M[M["flines"].map(len) > 0]
    by_rule = M[M["dist"] <= WINDOW]["rule"].value_counts().to_dict()
    drop = t[t["L"].isna()].groupby("label")["locate"].value_counts().to_dict()
    ok[["id", "label", "repo", "pr", "path", "sha", "L", "N", "dist", "rule"]].assign(
        findings=ok["flines"].map(len)).to_csv("h22-comments.csv", index=False)
    md = [
        "# H22 results: analyzer findings near reviewer maintainability comments",
        "",
        f"Top-level comments on JS/TS/Python files: {t['label'].value_counts().to_dict()}. Located: M {len(M)}, O {len(O)}. "
        f"Dropped (label, reason): {drop}.",
        "",
        f"**Verdict: {verdict}** (pass: observed share above the null's 97.5th percentile, ≥ {MIN_COMMENTS} M comments).",
        "",
        "| comments | n | hit share | null mean | null 97.5% | one-sided p |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
        f"- M comments on files with at least one finding: {len(with_f)} of {len(M)}; hit share among them {(with_f['dist'] <= WINDOW).mean():.1%}.",
        f"- Rule of the nearest finding for M hits (±3): {by_rule}.",
        f"- Median findings per file version (M comments): {M['flines'].map(len).median():.0f}; median file lines {M['N'].median():.0f}.",
        "",
    ]
    text = "\n".join(md)
    with open("results-h22.md", "w") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    if sys.argv[1] == "targets":
        targets()
    else:
        analyze(sys.argv[2] if len(sys.argv) > 2 else "h20-measures.jsonl")
