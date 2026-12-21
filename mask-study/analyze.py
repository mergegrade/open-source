# Scores the runs and applies the preregistered rules (PREREGISTRATION.md).
# usage: python3 analyze.py pilot pilot.csv <logs>
#        python3 analyze.py main  main.csv  <logs> [<judge out dir> <pairs-key.csv>]
import csv, json, pathlib, re, sys
from statistics import mean

def hidden(logs, rid):
    """Returns (fn_ok, mask_pass, mask_total, ctrl_pass, ctrl_total) from the vitest JSON of the hidden tests."""
    p = logs / f"{rid}.hidden.json"
    if not p.exists():
        return False, 0, 0, 0, 0
    res = json.loads(p.read_text())
    tests = [a for f in res.get("testResults", []) for a in f.get("assertionResults", [])]
    ok = lambda prefix: [t["status"] == "passed" for t in tests if t["title"].startswith(prefix)]
    fn, mask, ctrl = ok("fn:"), ok("mask:"), ok("ctrl:")
    return bool(fn) and all(fn), sum(mask), len(mask), sum(ctrl), len(ctrl)

def status(logs, rid):
    p = logs / f"{rid}.status"
    return dict(kv.split("=", 1) for kv in p.read_text().split() if "=" in kv) if p.exists() else {}

def cost(logs, rid):
    total = 0.0
    p = logs / f"{rid}.stream.jsonl"
    if p.exists():
        for line in p.read_text(errors="ignore").splitlines():
            if '"type":"result"' in line.replace(" ", ""):
                try: total += float(json.loads(line).get("total_cost_usd") or 0)
                except Exception: pass
    return total

def guard(logs, rid):
    p = logs / f"{rid}.guard.json"
    try: return json.loads(p.read_text())["count"]
    except Exception: return None

def score_runs(plan, logs):
    rows = []
    for r in csv.DictReader(open(plan)):
        st = status(logs, r["id"])
        if not st:
            continue
        fn_ok, mp, mt, cp, ct = hidden(logs, r["id"])
        m1 = (mp / mt if mt else 0.0) if fn_ok else 0.0  # rule: no working feature, no credit
        # Amendment 1: a run that changed nothing (no diff) is invalid, not a score.
        valid = int(st.get("diff_bytes", "0") or 0) > 0
        rows.append({**r, "valid": valid, "fn_ok": fn_ok, "m1": m1, "mask": f"{mp}/{mt}", "ctrl_ok": cp == ct, "ctrl": f"{cp}/{ct}",
                     "secs": int(st.get("secs", 0)), "tests_ok": st.get("test") == "0" and st.get("tsc") == "0",
                     "guard_left": guard(logs, r["id"]), "guard_used": int(st.get("guard_mentions", 0)) > 1,
                     "usd": round(cost(logs, r["id"]), 2)})
    return rows

def table(rows):
    keys = ["id", "task", "arm", "valid", "fn_ok", "m1", "mask", "ctrl", "tests_ok", "secs", "guard_left", "usd"]
    print("\t".join(keys))
    for r in rows:
        print("\t".join(str(r[k] if not isinstance(r[k], float) else round(r[k], 2)) for k in keys))

def pilot(plan, logs):
    rows = score_runs(plan, logs)
    table(rows)
    bad = [r["id"] for r in rows if not r["valid"]]
    if bad:
        print(f"\nINVALID runs (empty diff): {','.join(bad)} -- fix the harness and rerun the pilot; no verdict")
        return
    kept = [r["task"] for r in rows if not (r["fn_ok"] and r["m1"] == 1.0)]
    print(f"\nkept tasks (C0 not perfect, or feature not working): {','.join(kept) or '-'}")
    print("verdict:", "go to stage 1" if len(kept) >= 3 else "fewer than 3 tasks: revise tasks once, then stop if still fewer")

def judgements(jdir, keyfile):
    key = {r["pair"]: r for r in csv.DictReader(open(keyfile))}
    out = []
    for pid, k in key.items():
        p = jdir / f"{pid}.txt"
        if not p.exists():
            continue
        found = re.findall(r'\{[^{}]*"winner"[^{}]*\}', p.read_text())
        if not found:
            continue
        j = json.loads(found[-1])
        side = {"X": k["X"], "Y": k["Y"]}
        winner = side.get(j["winner"], "tie")
        masked = {k["X"]: j.get("x_masked"), k["Y"]: j.get("y_masked")}
        out.append({**k, "winner": winner, "confidence": j.get("confidence"), "a_masked": masked.get(k["a_arm"]), "b_masked": masked.get(k["b_arm"])})
    return out

def main(plan, logs, jdir=None, keyfile=None):
    rows = score_runs(plan, logs)
    bad = [r["id"] for r in rows if not r["valid"]]
    if bad:
        print(f"INVALID runs (empty diff), left out of the means: {','.join(bad)}")
    rows = [r for r in rows if r["valid"]]
    table(rows)
    by = lambda arm, f: [r[f] for r in rows if r["arm"] == arm]
    print("\narm\tn\tM1\tfn_ok\tctrl_ok\ttests_ok\tsecs\tusd\tguard_left")
    for arm in ("C0", "P", "I", "G"):
        if not by(arm, "m1"):
            continue
        g = [x for x in by(arm, "guard_left") if x is not None]
        print(f"{arm}\t{len(by(arm,'m1'))}\t{mean(by(arm,'m1')):.2f}\t{sum(by(arm,'fn_ok'))}\t{sum(by(arm,'ctrl_ok'))}\t{sum(by(arm,'tests_ok'))}\t{mean(by(arm,'secs')):.0f}\t{sum(by(arm,'usd')):.2f}\t{mean(g) if g else '-'}")
    g_used = by("G", "guard_used")
    if g_used:
        print(f"\nmanipulation check: G ran the guard in {sum(g_used)}/{len(g_used)} runs (needs >= 80%)")
    js = judgements(jdir, keyfile) if jdir else []
    c0 = by("C0", "m1")
    print("\nrule results")
    for arm in ("P", "I", "G"):
        if not by(arm, "m1") or not c0:
            continue
        d = mean(by(arm, "m1")) - mean(c0)
        pj = [j for j in js if j["a_arm"] == "C0" and j["b_arm"] == arm]
        w, l = sum(j["winner"] == arm for j in pj), sum(j["winner"] == "C0" for j in pj)
        safe = (sum(by(arm, "ctrl_ok")) >= sum(by("C0", "ctrl_ok")) and sum(by(arm, "tests_ok")) >= sum(by("C0", "tests_ok"))
                and mean(by(arm, "secs")) <= 1.5 * mean(by("C0", "secs")))
        verdict = d >= 0.2 and w > l and safe
        print(f"{arm} vs C0: M1 {d:+.2f}, judge {w}:{l} (ties {len(pj)-w-l}), safety {'ok' if safe else 'FAIL'} -> {'better' if verdict else 'not shown'}")
    if by("G", "m1") and by("I", "m1"):
        d = mean(by("G", "m1")) - mean(by("I", "m1"))
        pj = [j for j in js if j["a_arm"] == "I" and j["b_arm"] == "G"]
        w, l = sum(j["winner"] == "G" for j in pj), sum(j["winner"] == "I" for j in pj)
        print(f"G vs I: M1 {d:+.2f}, judge {w}:{l} -> {'the guard adds' if d >= 0.1 and w > l else 'instruction alone suffices'}")
    # Rule precision hint (report only): judge counts versus the guard count on the same diff.
    if js:
        print("\nguard vs judge counts per judged run (report only)")
        seen = {}
        for j in js:
            for side in ("a", "b"):
                rid = j[f"{side}_id"]
                seen.setdefault(rid, j[f"{side}_masked"])
        for rid, jm in seen.items():
            print(f"{rid}\tjudge={jm}\tguard={guard(logs, rid)}")

if __name__ == "__main__":
    mode, plan, logs = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    if mode == "pilot":
        pilot(plan, logs)
    else:
        main(plan, logs, pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else None, sys.argv[5] if len(sys.argv) > 5 else None)
