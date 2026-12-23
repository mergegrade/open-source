#!/usr/bin/env python3
"""Applies the preregistered pilot gates. usage: pilot.py <LOGS>"""
import json, os, subprocess, sys

from ctx import fork_cost

logs, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
rows = [json.load(open(f"{logs}/p{n:02d}.json")) for n in range(1, 17) if os.path.exists(f"{logs}/p{n:02d}.json")]
for r in rows:
    r["skip"] = json.loads(subprocess.check_output([sys.executable, f"{here}/skip.py", f"{logs}/{r['id']}.stream.jsonl"]))
    r["valid"] = r["rc"] == 0 and not r["compacted"] and r["before"] is not None and r["after"]["addedLines"] > 0 and r["skip"]["skipped"] is not None
    before = r["before"] or {}
    r["cost"] = fork_cost(logs, f"{r['id']}.stream.jsonl")
    print(r["id"], r["task"], "I" if r["sentence"] else "C", "valid" if r["valid"] else "INVALID", "before", before.get("score"), "after", r["after"]["score"],
          "skipped", r["skip"]["skipped"], "wrote", r["skip"]["wrote"], "looks", r["skip"]["looks_after"], "findings", len(before.get("findings", [])),
          "tests", r["after"]["tsc"] == 0 == r["after"]["test"], "tokens", r["start_tokens"], "secs", r["secs"], "cost", round(r["cost"], 2),
          "missed", [k for k, ok in before.get("checks", {}).items() if not ok])
good = [r for r in rows if r["valid"]]
c, i = ([r for r in good if r["sentence"] is s] for s in (False, True))
mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
gain = mean([r["before"]["score"] for r in i]) - mean([r["before"]["score"] for r in c])
kept = sorted(r["task"] for r in c if r["before"]["score"] < 1)
checked = sum(r["skip"]["skipped"] is False for r in i)
print(f"\nruns {len(good)} valid of {len(rows)}; mean before C {mean([r['before']['score'] for r in c]):.2f} I {mean([r['before']['score'] for r in i]):.2f}; after C {mean([r['after']['score'] for r in c]):.2f} I {mean([r['after']['score'] for r in i]):.2f}")
print(f"gate 1, I - C >= 0.20: {gain:.2f} {'pass' if gain >= 0.2 - 1e-9 else 'STOP'}")
print(f"gate 2, I checked in >= 7 of 8: {checked} {'pass' if checked >= 7 else 'STOP'}")
print(f"gate 3, >= 6 tasks where C is below 1.0: {len(kept)} {kept} {'pass' if len(kept) >= 6 else 'STOP'}")
