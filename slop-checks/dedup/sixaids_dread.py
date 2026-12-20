"""Aid D's two readers on the Mac (SIXAIDS-PREREGISTRATION.md D and Amendment 2).

  python -E -s dedup/sixaids_dread.py D_OUT_DIR LEDGER.jsonl

Each packet in D_OUT_DIR/d-readers/<cand>.txt (the fix hunk and the possible copy) goes, separately, to
- reader1: Claude Code headless, Sonnet, a fresh isolated session per candidate, no tools;
- reader2: codex exec, read-only sandbox, ephemeral, in an empty folder.
Each answers yes / no / unclear to "did the copy need the same fix?". Labels go to D_OUT_DIR/d-labels.csv; the pass
numbers (agreement, precision among candidates both labelled, Wilson 95% lower bound) are printed and written to
D_OUT_DIR/d-precheck.json. Packet text never leaves the Mac except to the two readers.
"""
import csv
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

import sixaids_lib as L

CODEX = os.environ.get("CODEX_BIN", os.path.expanduser("~/.local/bin/codex"))
PROMPT = """Below is a bug fix from a repository's history, and a block of code from another file of the same repository as it was just before the fix. The fix did not touch that other block.

Question: did the other block need the same fix? That is, does it contain the same mistake that the fix corrects, so that leaving it unchanged leaves the same bug there?

Answer "yes", "no" or "unclear" (unclear only if the code shown is not enough to tell). Reply with JSON only: {{"label": "yes" | "no" | "unclear"}}

{packet}"""
LABEL = re.compile(r'"label"\s*:\s*"(yes|no|unclear)"')


def claude_label(text, ledger):
    with tempfile.TemporaryDirectory() as d:
        t0 = time.time()
        r = subprocess.run(["claude", "-p", "--model", "sonnet", "--output-format", "json", "--setting-sources", "",
                            "--strict-mcp-config", "--disable-slash-commands", "--tools", "", "--no-session-persistence"],
                           cwd=d, input=PROMPT.format(packet=text), capture_output=True, text=True, timeout=600)
    try:
        j = json.loads(r.stdout)
    except ValueError:
        j = {}
    ledger.add("D:reader1", j.get("total_cost_usd"), int(time.time() - t0))
    m = LABEL.search(j.get("result") or "")
    return m.group(1) if m else ""


def codex_label(text):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "last.txt")
        work = os.path.join(d, "w")
        os.makedirs(work)
        subprocess.run([CODEX, "exec", "--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral", "-C", work,
                        "-o", out, "-"], input=PROMPT.format(packet=text), capture_output=True, text=True, timeout=900)
        got = open(out).read() if os.path.exists(out) else ""
    m = LABEL.search(got)
    return m.group(1) if m else ""


def wilson_low(k, n, z=1.96):
    if n == 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def main():
    out_dir, ledger_path = sys.argv[1:3]
    ledger = L.Ledger(ledger_path)
    sample = list(csv.DictReader(open(os.path.join(out_dir, "d-sample.csv"))))
    lab_path = os.path.join(out_dir, "d-labels.csv")
    labels = {r["cand"]: r for r in csv.DictReader(open(lab_path))} if os.path.exists(lab_path) else {}
    for r in sample:
        c = r["cand"]
        cur = labels.setdefault(c, {"cand": c, "reader1": "", "reader2": ""})
        text = open(os.path.join(out_dir, "d-readers", f"{c}.txt"), encoding="utf8", errors="replace").read()
        if not cur["reader1"]:
            cur["reader1"] = claude_label(text, ledger) or "failed"
        if not cur["reader2"]:
            cur["reader2"] = codex_label(text) or "failed"
        with open(lab_path, "w", newline="") as fh:
            w = csv.DictWriter(fh, ["cand", "reader1", "reader2"])
            w.writeheader()
            w.writerows(labels.values())
        print(f"{c}: {cur['reader1']} / {cur['reader2']}", flush=True)
    rows = [labels[r["cand"]] for r in sample]
    agree = sum(r["reader1"] == r["reader2"] for r in rows)
    both = [r for r in rows if r["reader1"] in ("yes", "no") and r["reader2"] in ("yes", "no")]
    yes = sum(r["reader1"] == "yes" and r["reader2"] == "yes" for r in both)
    res = {"candidates": len(rows), "agreement": round(agree / len(rows), 3) if rows else 0, "both_labelled": len(both),
           "both_yes": yes, "precision": round(yes / len(both), 3) if both else 0,
           "wilson_low": round(wilson_low(yes, len(both)), 3), "spent": round(ledger.spent, 2)}
    res["pass"] = res["agreement"] >= 0.7 and len(rows) >= 30 and res["precision"] >= 0.7 and res["wilson_low"] >= 0.6
    json.dump(res, open(os.path.join(out_dir, "d-precheck.json"), "w"))
    print(json.dumps(res))


if __name__ == "__main__":
    main()
