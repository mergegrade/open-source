"""Amendment 3 verdict (P against G, paired). usage: python3 analyze_pointer.py OUT.jsonl ...  (stripped files are fine)"""
import json, statistics as st, sys
from math import comb
runs = {}
for p in sys.argv[1:]:
    for l in open(p):
        r = json.loads(l)
        if r.get("is_error") or r.get("cond") not in ("G", "P"):
            continue
        runs.setdefault(r["task"], {})[r["cond"]] = r
pairs = [(t, v["G"], v["P"]) for t, v in runs.items() if "G" in v and "P" in v]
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
    xs = [(r[cond].get(key) or 0) for _, *rr in pairs for r in [{"G": rr[0], "P": rr[1]}]]
    return st.median(xs) if xs else 0
cost_ratio = med("P", "cost") / max(1e-9, med("G", "cost"))
add_ratio = med("P", "added_lines") / max(1e-9, med("G", "added_lines"))
near = {c: sum(bool(r.get("near_copy")) for _, *rr in pairs for r in [{"G": rr[0], "P": rr[1]}[c]]) for c in ("G", "P")}
print(f"pairs {n} (repos {len(repos)}); uses_x G {un}/{n} ({un/max(1,n):.0%}), P {ut}/{n} ({ut/max(1,n):.0%}); "
      f"P only {t_only}, G only {n_only}, sign test p={p:.4f}; worst leave-one-repo-out (P only - G only) {loo}")
print(f"median cost ratio P/G {cost_ratio:.2f}; median added lines ratio {add_ratio:.2f}; near-copies of X: G {near['G']}, P {near['P']}")
diff = (ut - un) / max(1, n)
if n < 20 or disc < 6 or un / max(1, n) > 0.7:
    verdict = "no verdict (fewer than 20 pairs, fewer than 6 discordant, or G above 70%)"
elif diff >= 0.10 and t_only > n_only and p <= 0.05 and loo > 0:
    verdict = "P better" + (" at a cost" if max(cost_ratio, add_ratio) > 1.3 else "")
else:
    verdict = "not shown"
zero = {c: sum(bool({"G": a, "P": b}[c].get("zero_change")) for _, a, b in pairs) for c in ("G", "P")}
skipped = sorted({t for p_ in sys.argv[1:] for l in open(p_) for r in [json.loads(l)] if r.get("cond") == "skip" for t in [r["task"]]})
print(f"zero-change runs: G {zero['G']}, P {zero['P']}; tasks left out at the start state: {len(skipped)}")
print("->", verdict)
