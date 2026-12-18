"""Verdicts of the dedup demo (dedup/DEDUP-PREREGISTRATION.md, amendments 1-2).

  python3 -I dedup_analyze.py RUNS.jsonl [TASKS.jsonl ...] > results.md

The last row of each (task, condition) counts. Valid: no error or timeout and, for P, C no longer unimplemented.
Each of I, R, H is paired with N over tasks valid in both, separately for set P and set A; pooled is reference only.
"""
import json
import math
import statistics
import sys
from collections import defaultdict


def sign_p(wins, losses):
    """One-sided exact sign test: P(X >= wins) for X ~ Binomial(wins + losses, 0.5)."""
    n = wins + losses
    if n == 0:
        return 1.0
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def valid(r):
    return r is not None and not r.get("is_error") and not r.get("timed_out") and r.get("still_unimplemented") is not True


def compare(rows, cond):
    pairs = [(t, d["N"], d[cond]) for t, d in rows.items() if valid(d.get("N")) and valid(d.get(cond))]
    n = len(pairs)
    if not n:
        return {"pairs": 0, "verdict": "no verdict"}
    rn = sum(p[1]["uses_x"] for p in pairs) / n
    rc = sum(p[2]["uses_x"] for p in pairs) / n
    win = sum(1 for _, a, b in pairs if b["uses_x"] and not a["uses_x"])
    loss = sum(1 for _, a, b in pairs if a["uses_x"] and not b["uses_x"])
    repos = sorted({p[1]["repo"] for p in pairs})
    loo = []
    for rp in repos:
        sub = [p for p in pairs if p[1]["repo"] != rp]
        if sub:
            loo.append(sum(p[2]["uses_x"] for p in sub) / len(sub) - sum(p[1]["uses_x"] for p in sub) / len(sub))

    def med(key, which):
        vals = [p[which].get(key) or 0 for p in pairs]
        return statistics.median(vals) if vals else 0

    # R and H continue N's session: their cost is the extra call, so compare cost of N+cond against N.
    cost_n = med("cost", 1)
    cost_c = statistics.median([(p[2].get("cost") or 0) + ((p[1].get("cost") or 0) if cond in "RH" else 0) for p in pairs])
    lines_n, lines_c = med("added_lines", 1), med("added_lines", 2)
    out = {"pairs": n, "rate_N": rn, "rate_cond": rc, "diff": rc - rn, "cond_only": win, "N_only": loss,
           "p_better": sign_p(win, loss), "p_worse": sign_p(loss, win), "loo_min": min(loo) if loo else None,
           "loo_max": max(loo) if loo else None, "cost_ratio": (cost_c / cost_n) if cost_n else None,
           "lines_ratio": (lines_c / lines_n) if lines_n else None, "cost_N": cost_n, "cost_cond": cost_c,
           "lines_N": lines_n, "lines_cond": lines_c, "repos": len(repos)}
    if n < 15 or win + loss < 6 or rn > 0.70:
        out["verdict"] = "no verdict"
    elif rc - rn >= 0.20 and out["p_better"] <= 0.05 and loo and min(loo) > 0:
        costly = (out["cost_ratio"] or 0) > 1.3 or (out["lines_ratio"] or 0) > 1.3
        out["verdict"] = "better at a cost" if costly else "better"
    elif rn - rc >= 0.20 and out["p_worse"] <= 0.05 and loo and max(loo) < 0:
        out["verdict"] = "worse"
    else:
        out["verdict"] = "not shown"
    return out


def fmt(o):
    if not o.get("pairs"):
        return "0 pairs | | | | | no verdict"
    f = lambda x: "" if x is None else f"{x:.2f}"
    return (f"{o['pairs']} | {o['rate_N']:.0%} -> {o['rate_cond']:.0%} ({o['diff']:+.0%}) | {o['cond_only']}:{o['N_only']} "
            f"(p={o['p_better']:.3f}) | {f(o['loo_min'])} .. {f(o['loo_max'])} | cost {f(o['cost_ratio'])}x, lines "
            f"{f(o['lines_ratio'])}x | **{o['verdict']}**")


def main():
    runs = [json.loads(l) for l in open(sys.argv[1])]
    x_in_file, xs = {}, {}
    for path in sys.argv[2:]:  # task files: X names and the x_in_file stratum
        for l in open(path):
            t = json.loads(l)
            xs[t["task"]] = t["x"]
            x_in_file[t["task"]] = t.get("x_in_file")
    last = {}
    for r in runs:
        last[(r["task"], r["cond"])] = r
    by_set = defaultdict(lambda: defaultdict(dict))
    for (t, c), r in last.items():
        by_set[r["set"]][t][c] = r
        by_set["pooled (reference)"][t][c] = r
    print("| set | cond | pairs | uses X: N -> cond | cond only : N only (sign p) | leave-one-repo-out diff | cost, added lines vs N | verdict |")
    print("|---|---|---|---|---|---|---|---|")
    for s in ["P", "A", "pooled (reference)"]:
        if s not in by_set:
            continue
        for c in "IRH":
            print(f"| {s} | {c} | {fmt(compare(by_set[s], c))} |")
    print()
    for s in ["P", "A"]:
        rows = by_set.get(s, {})
        if not rows:
            continue
        tasks = len(rows)
        val = {c: sum(1 for d in rows.values() if valid(d.get(c))) for c in "NIRH"}
        cost = sum((r.get("cost") or 0) for d in rows.values() for r in d.values())
        print(f"- {s}: {tasks} tasks; valid runs N {val['N']}, I {val['I']}, R {val['R']}, H {val['H']}; cost US${cost:.2f}")
        h_in = [d for d in rows.values() if valid(d.get("H")) and d["H"].get("hint")]
        hit = [t for t, d in rows.items() if valid(d.get("H")) and d["H"].get("hint")
               and any(f"  {x}(" in d["H"]["hint"] for x in xs.get(t, []))]
        empty = sum(1 for d in rows.values() if d.get("H", {}).get("hint_empty"))
        used = sum(1 for t in hit if rows[t]["H"]["uses_x"])
        print(f"  - H: hint empty (no new function) in {empty} tasks; X in the hint list in {len(hit)} of {len(h_in)}"
              f" tasks with a hint (H used X in {used} of those)")
        if s == "P" and x_in_file:
            for flag in (True, False):
                sub = {t: d for t, d in rows.items() if x_in_file.get(t) is flag}
                if sub:
                    parts = []
                    for c in "NIRH":
                        v = [d[c] for d in sub.values() if valid(d.get(c))]
                        parts.append(f"{c} {sum(r['uses_x'] for r in v)}/{len(v)}")
                    print(f"  - X used elsewhere in C's file = {flag}: " + ", ".join(parts))


if __name__ == "__main__":
    main()
