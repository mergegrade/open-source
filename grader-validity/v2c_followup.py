"""V2c follow-up (V2C-FOLLOWUP.md), parts A1-A3 and B. Exploratory.

Reads v2c-pairs.csv and v2c-scores.jsonl, writes results-v2c-followup.md.
Usage: python3 -I v2c_followup.py [dir]
"""
import csv
import json
import random
import sys
from pathlib import Path

LLM = ["cohesion", "analysability", "naming", "error_handling", "types", "testability", "comments", "dead_code"]
MEASURES = LLM + ["file_length", "llm", "score"]
BOOT, SEED = 2000, 20261224


def load(d):
    scores = {}
    for line in (d / "v2c-scores.jsonl").read_text().splitlines():
        if line.strip():
            s = json.loads(line)
            scores[s["key"]] = s
    rows = []
    for r in csv.DictReader((d / "v2c-pairs.csv").open()):
        s = scores[f"{r['repo']}@{r['sha']}:{r['path']}"]
        b, a = s["before"], s["after"]
        delta = {c: a["criteria"][c] - b["criteria"][c] for c in LLM + ["file_length"]}
        delta["llm"] = a["llm"] - b["llm"]
        delta["score"] = a["score"] - b["score"]
        lb = int(r["linesBefore"])
        rows.append({**r, "delta": delta, "share": (int(r["added"]) + int(r["deleted"])) / max(lb, 1), "lb": lb})
    pairs = {}
    for r in rows:
        pairs.setdefault(r["pair"], {})[r["group"]] = r
    return [p for p in pairs.values() if "refactor" in p and "control" in p]


def sign_share(ps, g, m, sign):
    return sum(1 for p in ps if sign * p[g]["delta"][m] > 1e-9) / len(ps)


def stats(ps, m):
    def one(sample):
        rr, cr = sign_share(sample, "refactor", m, 1), sign_share(sample, "control", m, 1)
        rf, cf = sign_share(sample, "refactor", m, -1), sign_share(sample, "control", m, -1)
        md = sum(p["refactor"]["delta"][m] - p["control"]["delta"][m] for p in sample) / len(sample)
        return rr, cr, rf, cf, (rr - rf) - (cr - cf), rr - cr, md
    point = one(ps)
    by_commit = {}
    for p in ps:
        by_commit.setdefault(p["refactor"]["sha"], []).append(p)
    commits = list(by_commit)
    rng = random.Random(SEED)
    boots = []
    for _ in range(BOOT):
        sample = [p for c in (rng.choice(commits) for _ in commits) for p in by_commit[c]]
        boots.append(one(sample))
    def ci(i):
        v = sorted(b[i] for b in boots)
        return v[int(0.025 * BOOT)], v[int(0.975 * BOOT) - 1]
    return point, ci(4), ci(5), ci(6)


def thirds(values):
    v = sorted(values)
    return v[len(v) // 3], v[2 * len(v) // 3]


def bin_of(x, cuts):
    return 0 if x < cuts[0] else 1 if x < cuts[1] else 2


def pct(x):
    return f"{100 * x:.1f}%"


def part_a(ps):
    refs = [p["refactor"] for p in ps]
    d = [r["delta"]["score"] for r in refs]
    out = ["## A. Refactors whose score did not rise", ""]
    out.append(f"- A1: of {len(refs)} refactors, rose {sum(x > 1e-9 for x in d)}, unchanged {sum(abs(x) <= 1e-9 for x in d)}, fell {sum(x < -1e-9 for x in d)}.")
    out.append("")
    for name, key, fmt in (("changed share", "share", lambda x: f"{100 * x:.0f}%"), ("lines before", "lb", lambda x: f"{x:.0f}")):
        cuts = thirds([r[key] for r in refs])
        out += [f"A2, by {name} (cut points from refactors: {fmt(cuts[0])}, {fmt(cuts[1])}):", "",
                "| third | refactors | refactor rose | refactor mean Δ | controls | control rose | control mean Δ |", "|---|---|---|---|---|---|---|"]
        for t, label in enumerate(("low", "middle", "high")):
            rs = [p["refactor"] for p in ps if bin_of(p["refactor"][key], cuts) == t]
            cs = [p["control"] for p in ps if bin_of(p["control"][key], cuts) == t]
            row = [label]
            for g in (rs, cs):
                if g:
                    row += [str(len(g)), pct(sum(x["delta"]["score"] > 1e-9 for x in g) / len(g)), f"{sum(x['delta']['score'] for x in g) / len(g):+.2f}"]
                else:
                    row += ["0", "", ""]
            out.append("| " + " | ".join(row) + " |")
        out.append("")
    rose = [r for r in refs if r["delta"]["score"] > 1e-9]
    flat = [r for r in refs if r["delta"]["score"] <= 1e-9]
    out += ["A3, mean change per criterion:", "", "| criterion | refactors that rose | refactors that did not |", "|---|---|---|"]
    for c in LLM + ["file_length"]:
        out.append(f"| {c} | {sum(r['delta'][c] for r in rose) / len(rose):+.3f} | {sum(r['delta'][c] for r in flat) / len(flat):+.3f} |")
    return out + [""]


def part_b(ps):
    out = ["## B. Criteria one by one", "",
           "Rose / fell = share of file changes whose value went up / down. Net = rose − fell. Differences are refactor − control; 95% CI by bootstrap over refactor commits (2,000, seed 20261224).", "",
           "| measure | refactor rose / fell | control rose / fell | net difference (95% CI) | rose difference (95% CI) | mean Δ difference (95% CI) |", "|---|---|---|---|---|---|"]
    for m in MEASURES:
        (rr, cr, rf, cf, net, rose, md), nci, rci, mci = stats(ps, m)
        out.append(f"| {m} | {pct(rr)} / {pct(rf)} | {pct(cr)} / {pct(cf)} | {100 * net:+.1f} ({100 * nci[0]:+.1f} to {100 * nci[1]:+.1f}) | {100 * rose:+.1f} ({100 * rci[0]:+.1f} to {100 * rci[1]:+.1f}) | {md:+.3f} ({mci[0]:+.3f} to {mci[1]:+.3f}) |")
    return out + [""]


def main():
    d = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
    ps = load(d)
    lines = ["# V2c follow-up results (exploratory; V2C-FOLLOWUP.md)", "", f"Pairs: {len(ps)}. V2c's verdict does not change.", ""]
    lines += part_a(ps) + part_b(ps)
    (d / "results-v2c-followup.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
