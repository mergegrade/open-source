"""AI slop check 1b, step 0: label matching and parameter choice on development data.

  python3 slop1b_dev_choose.py tolabel   -> slop1b-dev-tolabel.csv (blocks no earlier label covers)
  python3 slop1b_dev_choose.py choose    -> slop1b-dev-results.md, slop1b-dev-results.json

Labels: check 1's runs 1 and 2 (Claude, blind) matched by repo, PR, path and overlapping lines; blocks
nothing covers are labelled anew (slop1b-dev-labels-claude.csv, keyed by block id). Development data
only: the values chosen here are fixed in the preregistration and judged on run 3.
Choice rule (plan Doc), for each threshold set separately: among parameter settings whose planted exact copies are found (and not skipped) at
90% or more and whose skipped correct blocks are at most 5% of correct blocks, the highest precision;
ties go to the larger N. A set whose best setting is under 85% precision is dropped; if both are, step 0
stops and run 3 is not drawn.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
COMBOS = ["k25w4", "k25w8", "k50w4", "k50w8"]
SHARES = {"50": 0.5, "70": 0.7}
MIN_FILES = [2, 3, 4]
SETS = ["t100", "t50"]
CORRECT = {"call", "extract"}
PER_PR = 5  # run 3 reads at most 5 blocks per PR; precision here is measured the same way


def read(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def conv(b, share):
    return int(b[f"conv{share}"] or 0)


def block_id(b):
    return f"{b['repo']}#{b['pr']}:{b['path']}:{b['start']}-{b['end']}:{b['other_path']}:{b['other_start']}-{b['other_end']}"


def capped(blocks):
    """At most PER_PR blocks of each PR, in a fixed pseudo-random order (hash of the block id)."""
    import hashlib
    by = defaultdict(list)
    for b in blocks:
        by[(b["repo"], b["pr"])].append(b)
    out = []
    for lst in by.values():
        lst.sort(key=lambda b: hashlib.sha256(("20261217" + block_id(b)).encode()).hexdigest())
        out += lst[:PER_PR]
    return out


def parse_id(i):
    head, path, lines, other, olines = i.rsplit(":", 4) if i.count(":") >= 4 else (None,) * 5
    repo, pr = head.split("#")
    s, e = lines.split("-")
    return repo, pr, path, int(s), int(e), other


def new_labels():
    """Step 0 labels, keyed like old ones so they cover overlapping blocks of other parameter sets."""
    out = defaultdict(list)
    for r in read("slop1b-dev-labels-claude.csv"):
        repo, pr, path, s, e, other = parse_id(r["id"])
        out[(repo, pr, path)].append((s, e, other, r["label"]))
    return out


def old_labels():
    """Earlier labelled items: (repo, pr, path) -> [(start, end, other_path, label)]."""
    out = defaultdict(list)
    for review, labels in [("slop1-review.csv", "slop1-labels-claude.csv"), ("slop2-review.csv", "slop2-labels-claude.csv")]:
        lab = {r["n"]: r["label"] for r in read(labels)}
        for r in read(review):
            if r["n"] in lab:
                out[(r["repo"], r["pr"], r["path"])].append((int(r["start"]), int(r["end"]), r["other_path"], lab[r["n"]]))
    return out


def overlap(a0, a1, b0, b1):
    """Shared lines as a share of the shorter range."""
    shared = min(a1, b1) - max(a0, b0) + 1
    return shared / min(a1 - a0 + 1, b1 - b0 + 1) if shared > 0 else 0


def label_of(b, old, new):
    best = None
    for s, e, other, label in old.get((b["repo"], b["pr"], b["path"]), []) + new.get((b["repo"], b["pr"], b["path"]), []):
        o = overlap(int(b["start"]), int(b["end"]), s, e)
        if o >= 0.5:
            score = (other == b["other_path"], o)
            if best is None or score > best[0]:
                best = (score, label)
    return best[1] if best else None


def shown_sets(blocks):
    """The capped shown blocks of every parameter set."""
    for combo in COMBOS:
        for st in SETS:
            mine = [b for b in blocks if b["combo"] == combo and b["set"] == st]
            for share in SHARES:
                for n in MIN_FILES:
                    yield combo, st, share, n, mine, capped([b for b in mine if conv(b, share) < n])


def tolabel():
    old, new = old_labels(), new_labels()
    blocks = read("slop1b-dev-blocks.csv")
    need = {}
    for *_, shown in shown_sets(blocks):
        for b in shown:
            if label_of(b, old, new) is None:
                need[block_id(b)] = b
    # One block stands for every other block of the same PR and file it overlaps by half or more.
    reps = []
    for b in sorted(need.values(), key=lambda b: -(int(b["end"]) - int(b["start"]))):
        if not any(r["repo"] == b["repo"] and r["pr"] == b["pr"] and r["path"] == b["path"] and overlap(int(b["start"]), int(b["end"]), int(r["start"]), int(r["end"])) >= 0.5 for r in reps):
            reps.append(b)
    with (HERE / "slop1b-dev-tolabel.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id"])
        for b in sorted(reps, key=block_id):
            w.writerow([block_id(b)])
    print(len(reps), "blocks to label (", len(need), "uncovered )")


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [max(0, mid - half), min(1, mid + half)]


MIN_SIZE = {"t100": (100, 10), "t50": (50, 6)}


def in_scope(s):
    """Run 2 planted only in-scope functions (Amendment 2). Run 1 planted any 8-40 line function from any
    source; its cases count only when the function reaches the set's minimum size and neither side is
    standalone code (slop1b-dev-planted-scope.csv, from slop1b-planted-scope.mjs)."""
    scope = {(r["repo"], r["pr"]): r for r in read("slop1b-dev-planted-scope.csv")}
    tokens, lines = MIN_SIZE[s]

    def ok(run, repo, pr):
        if run == "2":
            return True
        r = scope.get((repo, pr))
        return bool(r) and r["standalone"] == "0" and int(r["tokens"]) >= tokens and int(r["lines"]) >= lines
    return ok


def planted(combo, s, share, n):
    rows = [r for r in read("slop1b-dev-seeded.csv") if r["variant"] == "exact"]
    ok = in_scope(s)
    cases = {(r["run"], r["repo"], r["pr"]) for r in rows if r["combo"] in ("done", *COMBOS) and ok(r["run"], r["repo"], r["pr"])}
    found = {(r["run"], r["repo"], r["pr"]) for r in rows if r["combo"] == combo and r["set"] == s and conv(r, share) < n and ok(r["run"], r["repo"], r["pr"])}
    return len(found), len(cases)


def evaluate():
    old, new = old_labels(), new_labels()
    blocks = read("slop1b-dev-blocks.csv")
    out = []
    for combo, st, share, n, mine, shown in shown_sets(blocks):
        all_shown = [b for b in mine if conv(b, share) < n]
        skipped = [b for b in mine if conv(b, share) >= n]
        lab = [label_of(b, old, new) for b in shown]
        labelled = [x for x in lab if x]
        correct = sum(x in CORRECT for x in labelled)
        skip_lab = [label_of(b, old, new) for b in skipped]
        skip_correct = sum(x in CORRECT for x in skip_lab if x)
        skip_unlabelled = sum(x is None for x in skip_lab)
        all_correct = sum(label_of(b, old, new) in CORRECT for b in all_shown)
        found, cases = planted(combo, st, share, n)
        out.append({
            "combo": combo, "set": st, "share": SHARES[share], "min_files": n,
            "shown": len(all_shown), "read": len(shown), "labelled": len(labelled), "pending": len(shown) - len(labelled),
            "correct": correct, "precision": correct / len(labelled) if labelled else None, "ci": wilson(correct, len(labelled)),
            "skipped": len(skipped), "skipped_correct": skip_correct, "skipped_unlabelled": skip_unlabelled,
            "skipped_correct_share": skip_correct / (skip_correct + all_correct) if skip_correct + all_correct else None,
            "planted_found": found, "planted": cases, "recall": found / cases if cases else None,
            "prs_flagged": len({(b["repo"], b["pr"]) for b in all_shown}),
        })
    return out


def choose(rows):
    """Per set: the eligible row with the highest precision, ties to the larger N. A set whose best is under 85% drops out."""
    picked = []
    for st in SETS:
        ok = [r for r in rows if r["set"] == st and r["recall"] is not None and r["recall"] >= 0.9 and (r["skipped_correct_share"] or 0) <= 0.05 and r["precision"] is not None and r["pending"] == 0]
        ok.sort(key=lambda r: (r["precision"], r["min_files"]), reverse=True)
        if ok and ok[0]["precision"] >= 0.85:
            picked.append(ok[0])
    return picked


def timing():
    prs = [r for r in read("slop1b-dev-prs.csv") if r["status"] == "ok"]

    def q(vals, p):
        vals = sorted(vals)
        if not vals:
            return None
        i = (len(vals) - 1) * p
        lo, hi = int(i), min(int(i) + 1, len(vals) - 1)
        return vals[lo] + (vals[hi] - vals[lo]) * (i - lo)

    t = {"prs": len(prs)}
    cold = [int(r["ms_cold_fetch"]) + int(r["ms_cold_tokenize"]) for r in prs if r["ms_cold_fetch"]]
    t["cold_ms"] = {"repos": len(cold), "p50": q(cold, 0.5), "p95": q(cold, 0.95), "max": max(cold) if cold else None}
    for c in COMBOS:
        per = [int(r["ms_head_fetch"]) + int(r[f"ms_{c}"]) // 2 for r in prs]  # both sets ran; one set's share
        t[f"query_{c}_ms"] = {"p50": q(per, 0.5), "p95": q(per, 0.95)}
        fp = [int(r[f"fp_{c}"]) for r in prs]
        t[f"index_{c}_bytes"] = {"p50": q(fp, 0.5) * 24 if fp else None, "p95": q(fp, 0.95) * 24 if fp else None}
    return t


def render(rows, picked, t):
    pct = lambda x: "–" if x is None else f"{100 * x:.0f}%"
    lines = ["# AI slop check 1b, step 0: development results", "",
             "Development data (check 1 runs 1 and 2, Claude labels); not a result. Generated by `python3 slop1b_dev_choose.py choose`.", ""]
    best = max((r["precision"] or 0) for r in rows)
    lines.append(f"Best precision of any set: {pct(best)}. Stop rule: under 85% → no run 3.")
    lines.append("Chosen (per set, at least 85%): " + ("; ".join(json.dumps({k: r[k] for k in ('combo', 'set', 'share', 'min_files', 'precision')}) for r in picked) if picked else "none meets the rule: stop"))
    lines += ["", "| combo | set | share | N | shown | precision | planted found | skipped correct | PRs flagged |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['combo']} | {r['set']} | {r['share']} | {r['min_files']} | {r['shown']} | {pct(r['precision'])} {r['correct']}/{r['labelled']} (pending {r['pending']}) | {r['planted_found']}/{r['planted']} | {r['skipped_correct']} of {r['skipped']} ({r['skipped_unlabelled']} unlabelled) | {r['prs_flagged']} |")
    lines += ["", "## Time", "", "```", json.dumps(t, indent=1), "```", ""]
    return "\n".join(lines)


def main():
    if sys.argv[1] == "tolabel":
        return tolabel()
    rows = evaluate()
    picked = choose(rows)
    t = timing()
    (HERE / "slop1b-dev-results.json").write_text(json.dumps({"rows": rows, "chosen": picked, "timing": t}, indent=1))
    (HERE / "slop1b-dev-results.md").write_text(render(rows, picked, t))
    print(render(rows, picked, t))


if __name__ == "__main__":
    main()
