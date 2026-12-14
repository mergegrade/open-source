"""M3 analysis: agent PRs vs human PRs, paired within match_id (see ANALYSIS-PLAN.md).

Usage: python3 m3/analyze.py PAIRS_TSV FORK_PRS_TSV RESULTS_CSV OUT_MD
Pure functions take plain lists so the tests need no files.
"""
import csv
import json
import math
import statistics
import sys

MARGINS = {"delta": 1.0, "score": 5.0}
EXCLUDE_SETS = {"without epam/ketcher": "epam/ketcher", "without mlflow/mlflow": "mlflow/mlflow"}


def _betacf(a, b, x):
    """Continued fraction for the regularized incomplete beta (Numerical Recipes)."""
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-30 else 1e-30)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)),
                   -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1 + aa * d
            d = 1 / (d if abs(d) > 1e-30 else 1e-30)
            c = 1 + aa / c
            c = c if abs(c) > 1e-30 else 1e-30
            h *= d * c
        if abs(d * c - 1) < 1e-12:
            break
    return h


def t_cdf(t, df):
    """Student t cumulative distribution."""
    x = df / (df + t * t)
    lbeta = math.lgamma(df / 2) + math.lgamma(0.5) - math.lgamma(df / 2 + 0.5)
    front = math.exp(math.log(x) * df / 2 + math.log(1 - x) * 0.5 - lbeta)
    if x < (df / 2 + 1) / (df / 2 + 2.5):
        ib = front * _betacf(df / 2, 0.5, x) / (df / 2)
    else:
        ib = 1 - front * _betacf(0.5, df / 2, 1 - x) / 0.5
    return 1 - ib / 2 if t > 0 else ib / 2


def t_quantile(p, df):
    """Inverse of t_cdf by bisection (p in (0.5, 1))."""
    lo, hi = 0.0, 100.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def interval(values, level):
    """Two-sided t-interval for the mean; None when fewer than 2 values."""
    n = len(values)
    if n < 2:
        return None
    mean = statistics.fmean(values)
    se = statistics.stdev(values) / math.sqrt(n)
    half = t_quantile(0.5 + level / 2, n - 1) * se
    return mean - half, mean + half


def verdict(values, margin):
    """Equivalence verdict from the plan: TOST via the 90% interval, difference via the 95% one."""
    ci90, ci95 = interval(values, 0.90), interval(values, 0.95)
    if ci90 is None:
        return "inconclusive", ci90, ci95
    inside = -margin < ci90[0] and ci90[1] < margin
    excludes0 = ci95[0] > 0 or ci95[1] < 0
    if inside:
        return ("equivalent, small difference" if excludes0 else "equivalent"), ci90, ci95
    return ("different" if excludes0 else "inconclusive"), ci90, ci95


def build_prs(pairs_rows, fork_rows, result_rows):
    """Join the three tables into one dict per PR: match_id, repo, kind, author, score, delta, status."""
    authors = {(r["match_id"], r["kind"]): r["author"] for r in pairs_rows}
    results = {(r["fork"], str(r["fork_pr"])): r for r in result_rows}
    prs = []
    for f in fork_rows:
        res = results.get((f["fork"], str(f["fork_pr"])), {})
        prs.append({
            "match_id": f["match_id"], "repo": f["repo"], "kind": f["kind"],
            "author": authors.get((f["match_id"], f["kind"]), ""),
            "status": res.get("status") or "not graded",
            "score": _num(res.get("score")), "delta": _num(res.get("delta")),
            "grade": res.get("grade") or "",
        })
    return prs


def _num(value):
    return None if value in (None, "", "null") else float(value)


def paired(prs, metric, skip_repo=None):
    """Differences agent − human per match_id where both sides have the metric."""
    sides = {}
    for p in prs:
        if p["repo"] == skip_repo or p["status"] != "done" or p[metric] is None:
            continue
        sides.setdefault(p["match_id"], {"repo": p["repo"]})[p["kind"]] = p
    out = []
    for mid, s in sorted(sides.items()):
        if "agent" in s and "human" in s:
            out.append({"match_id": mid, "repo": s["repo"], "bot": s["agent"]["author"],
                        "d": s["agent"][metric] - s["human"][metric]})
    return out


def repo_means(diffs):
    by = {}
    for x in diffs:
        by.setdefault(x["repo"], []).append(x["d"])
    return {r: statistics.fmean(v) for r, v in sorted(by.items())}


def _fmt_ci(ci):
    return "n/a" if ci is None else f"{ci[0]:+.2f} to {ci[1]:+.2f}"


def report(prs):
    """Markdown report and a JSON-able summary."""
    lines, summary = ["# M3 results: agent vs human PRs", ""], {}
    excluded = [p for p in prs if p["status"] != "done" or p["delta"] is None]
    lines += [f"PRs: {len(prs)}; graded done: {sum(p['status'] == 'done' for p in prs)}.", ""]
    lines += ["## Primary (TOST)", "", "| Metric | Margin | Pairs | Mean d | 90% CI | 95% CI | Verdict |",
              "|---|---|---|---|---|---|---|"]
    for metric, margin in MARGINS.items():
        diffs = paired(prs, metric)
        values = [x["d"] for x in diffs]
        v, ci90, ci95 = verdict(values, margin)
        mean = statistics.fmean(values) if values else float("nan")
        summary[metric] = {"pairs": len(values), "mean": mean, "ci90": ci90, "ci95": ci95, "verdict": v}
        lines.append(f"| {metric} | ±{margin:g} | {len(values)} | {mean:+.2f} | {_fmt_ci(ci90)} | {_fmt_ci(ci95)} | **{v}** |")
    lines += ["", "## Secondary", ""]
    for metric, margin in MARGINS.items():
        diffs = paired(prs, metric)
        means = repo_means(diffs)
        lines.append(f"### {metric}")
        if len(means) < 2:
            lines += ["- fewer than two repositories with pairs", ""]
            continue
        lines.append(f"- Repository-level (n={len(means)}): mean {statistics.fmean(means.values()):+.2f}, 95% CI {_fmt_ci(interval(list(means.values()), 0.95))}")
        lines.append("- Per repository: " + ", ".join(f"{r} {m:+.2f}" for r, m in means.items()))
        for repo in means:
            sub = [x["d"] for x in paired(prs, metric, skip_repo=repo)]
            lines.append(f"  - without {repo}: {verdict(sub, margin)[0]}, 90% CI {_fmt_ci(interval(sub, 0.90))}")
        for label, repo in EXCLUDE_SETS.items():
            sub = [x["d"] for x in paired(prs, metric, skip_repo=repo)]
            lines.append(f"- {label}: n={len(sub)}, mean {statistics.fmean(sub):+.2f}, verdict {verdict(sub, margin)[0]}")
        ds = [x["d"] for x in diffs]
        lines.append(f"- Signs: agent higher {sum(d > 0 for d in ds)}, lower {sum(d < 0 for d in ds)}, tied {sum(d == 0 for d in ds)}")
        bots = {}
        for x in diffs:
            bots.setdefault(x["bot"], []).append(x["d"])
        lines.append("- By bot: " + ", ".join(f"{b} {statistics.fmean(v):+.2f} (n={len(v)})" for b, v in sorted(bots.items())))
        lines.append("")
    lines.append("### Tails (delta, counts per side)")
    for kind in ("agent", "human"):
        d = [p["delta"] for p in prs if p["kind"] == kind and p["status"] == "done" and p["delta"] is not None]
        lines.append(f"- {kind}: n={len(d)}, ≤−2 {sum(x <= -2 for x in d)}, ≤−1 {sum(x <= -1 for x in d)}, ≥+1 {sum(x >= 1 for x in d)}, ≥+2 {sum(x >= 2 for x in d)}")
    lines += ["", "### Grades"]
    for kind in ("agent", "human"):
        g = [p["grade"] for p in prs if p["kind"] == kind and p["status"] == "done"]
        lines.append(f"- {kind}: " + ", ".join(f"{k} {g.count(k)}" for k in sorted(set(g))))
    lines += ["", "### Left out", ""]
    lines += [f"- {p['match_id']} {p['kind']}: {p['status'] if p['status'] != 'done' else 'no delta'}" for p in excluded] or ["- none"]
    return "\n".join(lines) + "\n", summary


def _read(path, delimiter):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter=delimiter))


def main(argv):
    pairs_tsv, fork_tsv, results_csv, out_md = argv
    prs = build_prs(_read(pairs_tsv, "\t"), _read(fork_tsv, "\t"), _read(results_csv, ","))
    text, summary = report(prs)
    with open(out_md, "w") as fh:
        fh.write(text)
    with open(out_md.rsplit(".", 1)[0] + ".json", "w") as fh:
        json.dump(summary, fh, indent=2)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
