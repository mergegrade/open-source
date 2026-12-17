"""Check C2 analysis (SLOPC2-PREREGISTRATION.md).

  python3 slopc2_analyze.py step1 haiku|sonnet   gold pairs and dev negatives for one model
  python3 slopc2_analyze.py dev                  24 development configurations -> slopc2-dev-configs.md
  python3 slopc2_analyze.py eval                 the frozen configuration on evaluation (needs FROZEN)

Judgements: slopc2-judge-{run}-{model}.csv from slopc2_judge.py (run = dev or eval; gold uses slopc2-judge-gold-{model}.csv).
"""
import math
import sys
from collections import defaultdict

from slopc_analyze import BASE_RATE, NEAR, PARALLEL, load, pair_id, rows, wilson

FROZEN = None  # set by the freezing amendment: {"K": .., "API": .., "UNITS": .., "FIT": .., "MODEL": ..}
FITS = {"main": {"as_is", "small"}, "as_is": {"as_is"}}


def judged(path):
    return {r["pair_id"]: r for r in rows(path) if r["verdict"]}


def flagged_range(p, j, fit_rule):
    """The flagged (path, first, last) of one pair under the preregistered rule, or None."""
    if not j or j["verdict"] != "yes" or j["call_ok"] != "1" or j["already_calls"] == "1" or j["fit"] not in FITS[fit_rule]:
        return None
    if j["first"] == "" or j["last"] == "":
        return None
    first, last = int(j["first"]), int(j["last"])
    if first < int(p["new_start"]) or last > int(p["new_end"]):
        return None
    return p["new_path"], first, last


def kept(p, cfg):
    if cfg["UNITS"] == "function" and p["unit"] != "function":
        return False
    return bool((p["emb_rank"] and int(p["emb_rank"]) <= cfg["K"]) or (cfg["API"] and p["api_rank"]))


def hits(c, ranges):
    return any(path == c["path"] and s - NEAR <= c["line"] <= e + NEAR for path, s, e in ranges)


def neg_rate(targets, pairs, js, cfg):
    flagged = defaultdict(set)
    for p in pairs:
        if kept(p, cfg):
            r = flagged_range(p, js.get(pair_id(p)), cfg["FIT"])
            if r:
                flagged[p["key"]].add(r)
    neg = [k for k, t in targets.items() if t["role"] == "neg" and t["status"] == "ok"]
    return sum(bool(flagged.get(k)) for k in neg), len(neg), flagged


def step1(model):
    targets, pairs, _, located = load("dev")
    gold = rows("slopc2-gold-pairs.csv")
    gj = judged(f"slopc2-judge-gold-{model}.csv")
    by_comment = defaultdict(list)
    for p in gold:
        by_comment[p["comment_id"]].append(p)
    ok = 0
    print(f"# Check C2 step 1 ({model})\n\n| comment | target | gold function | verdict | lines | fit | call ok | correct |\n|---|---|---|---|---|---|---|---|")
    loc = {(c["key"], c["path"]): c for c in located}
    for cid, ps in sorted(by_comment.items()):
        c = loc.get((ps[0]["key"], ps[0]["new_path"]))
        good = False
        for p in ps:
            j = gj.get(pair_id(p))
            r = flagged_range(p, j, "main")
            right = bool(r and c and hits(c, [r]))
            good = good or right
            print(f"| {cid} | {p['key']} | {p['cand_name']} ({p['cand_path']}:{p['cand_start']}) | {j['verdict'] if j else '-'} | "
                  f"{(j or {}).get('first', '')}-{(j or {}).get('last', '')} | {(j or {}).get('fit', '')} | {(j or {}).get('call_ok', '')} | {int(right)} |")
        ok += good
    n = len(by_comment)
    js = judged(f"slopc2-judge-dev-{model}.csv")
    k, m, flagged = neg_rate(targets, pairs, js, {"K": 10, "API": 1, "UNITS": "function+block", "FIT": "main"})
    lo, hi = wilson(ok, n)[1:] if n else (0, 0)
    print(f"\ngold comments correct: {ok}/{n} = {ok / n:.0%} [{lo:.0%}, {hi:.0%}]" if n else "\nno gold comments")
    print(f"negative PRs flagged (k 10, API, function+block, main fit rule): {k}/{m} = {k / m:.0%}")
    judged_neg = sum(1 for p in pairs if targets[p["key"]]["role"] == "neg" and pair_id(p) in js)
    print(f"negative pairs judged: {judged_neg}")
    for key, rs in sorted(flagged.items()):
        if targets[key]["role"] == "neg":
            print(f"- {key}: " + ", ".join(f"{p}:{s}-{e}" for p, s, e in sorted(rs)))
    stop = []
    if n < 8:
        stop.append("fewer than 8 gold comments: report and ask")
    elif ok / n < 0.60:
        stop.append("gold correct < 60%")
    if k > 3:
        stop.append("negative flag rate > 10%")
    print("STOP: " + "; ".join(stop) if stop else "step 1 passes")


def metrics(targets, pairs, js, located, cfg):
    flagged, ms = defaultdict(set), defaultdict(list)
    for p in pairs:
        if not kept(p, cfg):
            continue
        j = js.get(pair_id(p))
        if j is None:
            continue
        ms[p["key"]].append(int(j["ms"] or 0))
        r = flagged_range(p, j, cfg["FIT"])
        if r:
            flagged[p["key"]].add(r)
    fn = [c for c in located if c["kind"] == "function"]
    loc_k = sum(hits(c, flagged.get(c["key"], ())) for c in fn)
    pos_keys = sorted({c["key"] for c in fn})
    pr_k = sum(bool(flagged.get(k)) for k in pos_keys)
    neg = [k for k, t in targets.items() if t["role"] == "neg" and t["status"] == "ok"]
    neg_k = sum(bool(flagged.get(k)) for k in neg)
    loc, nr, pr = wilson(loc_k, len(fn)), wilson(neg_k, len(neg)), wilson(pr_k, len(pos_keys))
    times = []
    for k, t in targets.items():
        if t["status"] != "ok":
            continue
        j = ms.get(k, [])
        judge = max(max(j, default=0), sum(j) / PARALLEL)
        times.append((int(t["ms_embed_new"] or 0) + int(t["ms_query"] or 0) + judge) / 1000)
    times.sort()
    p95 = times[min(len(times) - 1, int(math.ceil(0.95 * len(times))) - 1)] if times else 0
    precision = (pr[0] * BASE_RATE) / (pr[0] * BASE_RATE + nr[0] * (1 - BASE_RATE)) if pr[0] + nr[0] else 0
    return {"cfg": cfg, "loc": (loc_k, len(fn), *loc), "pr": (pr_k, len(pos_keys), *pr), "neg": (neg_k, len(neg), *nr),
            "lift": (pr[0] / nr[0]) if nr[0] else float("inf"), "p95_s": p95, "implied_precision": precision}


def fmt(m):
    c, pct = m["cfg"], lambda t: f"{t[0]}/{t[1]} = {t[2]:.0%} [{t[3]:.0%}, {t[4]:.0%}]"
    return (f"| k {c['K']}, API {int(c['API'])}, {c['UNITS']}, fit {c['FIT']} | {pct(m['loc'])} | {pct(m['pr'])} | "
            f"{pct(m['neg'])} | {m['lift']:.2f} | {m['p95_s']:.1f} |")


HEAD = "| config | location recall | PR recall | negative flag rate | lift | p95 s |\n|---|---|---|---|---|---|"


def dev(model="haiku"):
    targets, pairs, _, located = load("dev")
    js = judged(f"slopc2-judge-dev-{model}.csv")
    ms = [metrics(targets, pairs, js, located, {"K": k, "API": a, "UNITS": u, "FIT": f})
          for u in ("function", "function+block") for f in ("main", "as_is") for a in (0, 1) for k in (3, 5, 10)]
    lines = [f"# Check C2, development configurations ({model})", "", HEAD] + [fmt(m) for m in ms]
    ok5 = [m for m in ms if m["neg"][2] <= 0.05 and m["p95_s"] <= 30]
    ok10 = [m for m in ms if m["neg"][2] <= 0.10 and m["p95_s"] <= 30]
    pool = ok5 or ok10
    order = lambda m: (-m["loc"][2], m["cfg"]["K"], m["cfg"]["API"], m["cfg"]["UNITS"] != "function")
    pick = sorted(pool, key=order)[0] if pool else None
    stop = all(m["loc"][2] < 0.30 or m["neg"][2] > 0.10 for m in ms)
    lines += ["", f"chosen: {fmt(pick) if pick else 'none'}", "STOP: every configuration misses the development rule" if stop else "development passes"]
    text = "\n".join(lines)
    print(text)
    with open("slopc2-dev-configs.md", "w") as f:
        f.write(text + "\n")


def evaluate():
    if not FROZEN:
        sys.exit("FROZEN is not set: freeze by amendment first")
    targets, pairs, _, located = load("eval")
    m = metrics(targets, pairs, judged(f"slopc2-judge-eval-{FROZEN['MODEL']}.csv"), located, FROZEN)
    print(HEAD + "\n" + fmt(m))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "step1":
        step1(sys.argv[2])
    elif cmd == "dev":
        dev(*sys.argv[2:3])
    else:
        evaluate()
