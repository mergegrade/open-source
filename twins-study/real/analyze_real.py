"""Amendment 2 verdict. usage: python3 analyze_real.py OUT_dev.jsonl OUT_eval.jsonl ...  (stripped files are fine)"""
import json, statistics as st, sys
from math import comb
runs = {}
for p in sys.argv[1:]:
    for l in open(p):
        r = json.loads(l)
        if r.get("is_error") or r.get("cond") not in ("N", "T3"):
            continue
        runs.setdefault(r["task"], {})[r["cond"]] = r
pairs = [(t, v["N"], v["T3"]) for t, v in runs.items() if "N" in v and "T3" in v]
n = len(pairs)
un = sum(bool(a.get("uses_x")) for _, a, _ in pairs); ut = sum(bool(b.get("uses_x")) for _, _, b in pairs)
t_only = sum(bool(b.get("uses_x")) and not a.get("uses_x") for _, a, b in pairs)
n_only = sum(bool(a.get("uses_x")) and not b.get("uses_x") for _, a, b in pairs)
disc = t_only + n_only
p = min(1.0, 2 * sum(comb(disc, i) for i in range(min(t_only, n_only) + 1)) / 2 ** disc) if disc else 1.0
repos = sorted({a["repo"] for _, a, _ in pairs})
loo = min(((sum(bool(b.get("uses_x")) and not a.get("uses_x") for _, a, b in pairs if a["repo"] != r)
            - sum(bool(a.get("uses_x")) and not b.get("uses_x") for _, a, b in pairs if a["repo"] != r)) for r in repos), default=0)
def med(cond, key):
    xs = [(r[cond].get(key) or 0) for _, *rr in pairs for r in [{"N": rr[0], "T3": rr[1]}]]
    return st.median(xs) if xs else 0
cost_ratio = med("T3", "cost") / max(1e-9, med("N", "cost"))
add_ratio = med("T3", "added_lines") / max(1e-9, med("N", "added_lines"))
near = {c: sum(bool(r.get("near_copy")) for _, *rr in pairs for r in [{"N": rr[0], "T3": rr[1]}[c]]) for c in ("N", "T3")}
print(f"pairs {n} (repos {len(repos)}); uses_x N {un}/{n} ({un/max(1,n):.0%}), T3 {ut}/{n} ({ut/max(1,n):.0%}); "
      f"T3 only {t_only}, N only {n_only}, sign test p={p:.4f}; worst leave-one-repo-out (T3 only - N only) {loo}")
print(f"median cost ratio T3/N {cost_ratio:.2f}; median added lines ratio {add_ratio:.2f}; near-copies of X: N {near['N']}, T3 {near['T3']}")
diff = (ut - un) / max(1, n)
if n < 20 or disc < 6 or un / max(1, n) > 0.7:
    verdict = "no verdict (fewer than 20 pairs, fewer than 6 discordant, or N above 70%)"
elif diff >= 0.10 and t_only > n_only and p <= 0.05 and loo > 0:
    verdict = "T3 better" + (" at a cost" if max(cost_ratio, add_ratio) > 1.3 else "")
else:
    verdict = "not shown"
print("->", verdict)
