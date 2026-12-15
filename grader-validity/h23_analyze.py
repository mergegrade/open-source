"""H23 observational check, analysis (H23-PREREGISTRATION.md): does the complexity of a new source
file go with the complexity of the files beside it, beyond the repository's level?

Reads h23-units.csv, h23-versions.jsonl and h23-measures.csv. Writes results-h23.md and results-h23.json.
"""
import csv
import json
import math
import random
import statistics
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEED = 20261220
ROUNDS = 2000
MIN_UNITS = 200
MIN_REPOS = 8
MIN_MEASURED = 3      # neighbours, and placebo files, with at least one function
EFFECT = 0.15         # standardised coefficient that counts as "follows"
MEASURES = {"mean": "mean cognitive complexity per function (the verdict)", "max": "highest cognitive complexity of a function"}


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def file_value(row, kind):
    """log(1 + measure) of one measured file, or None when it has no function or did not parse."""
    if row is None or row["status"] != "ok" or int(row["functions"]) < 1:
        return None
    raw = int(row["cc_sum"]) / int(row["functions"]) if kind == "mean" else int(row["cc_max"])
    return math.log1p(raw)


def unit_rows(units, versions, measures, kind):
    """One row per unit whose new file and enough neighbours and placebo files were measured."""
    by_unit = {}
    for version in versions:
        row = measures.get((version["repo"], version["rev"], version["path"]))
        by_unit.setdefault(str(version["unit"]), {}).setdefault(version["role"], []).append((row, file_value(row, kind)))
    rows = []
    for unit in units:
        roles = by_unit.get(unit["unit"], {})
        new_row, new = roles.get("new", [(None, None)])[0]
        near = [value for _, value in roles.get("neighbour", []) if value is not None]
        far = [value for _, value in roles.get("placebo", []) if value is not None]
        if new is None or len(near) < MIN_MEASURED or len(far) < MIN_MEASURED:
            continue
        rows.append({"repo": unit["repo"], "agent": unit["agent"] == "1", "y": new, "x": statistics.median(near),
                     "z": statistics.median(far), "size": math.log(int(new_row["lines"]))})
    return rows


def demeaned(rows):
    """y, x, z and size with each repository's mean taken out, per repository."""
    out = {}
    for repo in sorted({row["repo"] for row in rows}):
        own = [row for row in rows if row["repo"] == repo]
        block = np.array([[row[k] for k in ("y", "x", "z", "size")] for row in own], dtype=float)
        out[repo] = block - block.mean(axis=0)
    return out


def coefficients(blocks):
    """Standardised coefficients of x and z in y ~ x + z + size on within-repository deviations."""
    data = np.vstack(blocks)
    spread = data.std(axis=0)
    if len(data) < 5 or (spread == 0).any():
        return None
    scaled = data / spread
    beta = np.linalg.lstsq(scaled[:, 1:], scaled[:, 0], rcond=None)[0]
    return float(beta[0]), float(beta[1])


def bounds(values):
    values = sorted(values)
    return (values[int(0.025 * len(values))], values[min(len(values) - 1, int(0.975 * len(values)))]) if values else (None, None)


def bootstrap(by_repo, seed=SEED, rounds=ROUNDS):
    """Percentile intervals of the x coefficient and of x minus z, resampling repositories."""
    rnd = random.Random(seed)
    repos = sorted(by_repo)
    near, gap = [], []
    for _ in range(rounds):
        got = coefficients([by_repo[rnd.choice(repos)] for _ in repos])
        if got is not None:
            near.append(got[0])
            gap.append(got[0] - got[1])
    return bounds(near), bounds(gap)


def decide(units, repos, beta, near, gap):
    if units < MIN_UNITS or repos < MIN_REPOS or beta is None:
        return "none (too few units or repositories)"
    if beta[0] >= EFFECT and near[0] > 0 and gap[0] > 0:
        return "follows the neighbours"
    if near[1] < EFFECT:
        return "no association of that size"
    return "not shown"


def fit(rows):
    by_repo = demeaned(rows)
    beta = coefficients(list(by_repo.values())) if by_repo else None
    near, gap = bootstrap(by_repo) if by_repo else ((None, None), (None, None))
    return {"units": len(rows), "repos": len(by_repo), "beta_neighbours": beta[0] if beta else None, "beta_placebo": beta[1] if beta else None,
            "neighbours_low": near[0], "neighbours_high": near[1], "difference": beta[0] - beta[1] if beta else None,
            "difference_low": gap[0], "difference_high": gap[1], "verdict": decide(len(rows), len(by_repo), beta, near, gap)}


def analyze():
    units = read_csv("h23-units.csv")
    versions = [json.loads(line) for line in (HERE / "h23-versions.jsonl").read_text().split("\n") if line]
    measures = {(row["repo"], row["rev"], row["path"]): row for row in read_csv("h23-measures.csv")}
    statuses = {}
    for row in measures.values():
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
    result = {"units_drawn": len(units), "versions_measured": statuses, "measures": {}}
    for kind in MEASURES:
        rows = unit_rows(units, versions, measures, kind)
        result["measures"][kind] = {**fit(rows), "agent_commits": fit([row for row in rows if row["agent"]])}
    result["verdict"] = result["measures"]["mean"]["verdict"]
    return result


def num(value):
    return "n/a" if value is None else f"{value:+.2f}"


def report(r):
    lines = ["# H23 observational check: new files and the files beside them", "",
             f"Units drawn {r['units_drawn']}; file versions measured {r['versions_measured']}.", "",
             f"**Verdict: {r['verdict']}**", ""]
    for kind, name in MEASURES.items():
        m = r["measures"][kind]
        a = m["agent_commits"]
        lines += [f"## {name[0].upper() + name[1:]}", "", f"- Verdict: **{m['verdict']}**.",
                  f"- Units {m['units']} in {m['repos']} repositories.",
                  f"- Standardised coefficient of the neighbours' median {num(m['beta_neighbours'])} (95% interval {num(m['neighbours_low'])} to "
                  f"{num(m['neighbours_high'])}); of the placebo files' median {num(m['beta_placebo'])}.",
                  f"- Neighbours minus placebo {num(m['difference'])} (95% interval {num(m['difference_low'])} to {num(m['difference_high'])}).",
                  f"- Commits with an agent trailer only (descriptive): {a['units']} units in {a['repos']} repositories, neighbours "
                  f"{num(a['beta_neighbours'])} ({num(a['neighbours_low'])} to {num(a['neighbours_high'])}).", ""]
    return "\n".join(lines)


def main():
    result = analyze()
    (HERE / "results-h23.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-h23.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
