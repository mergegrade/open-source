"""H25 cheap check, analysis (H25-PREREGISTRATION.md): are existing cleanups, read blind and on
their own, picked over the code they started from?

Reads h25-items.csv, h25-read-claude.csv, h25-read-aside.csv, h25-label-calls.csv,
../grader-validity/h15-runs.csv, r6-runs.csv and r5-tasks.csv. Writes results-h25.md and results-h25.json.
"""
import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261219
ROUNDS = 2000
WIN = 0.60
IMPROVED = 1.7  # W4's bar for "the score rose"
# group: (part, arm, readable items needed, decided items needed)
GROUPS = {"W4-P": ("file", "P", 40, 25), "W4-G": ("file", "G", 40, 25),
          "R6-F": ("change", "F", 20, 15), "R6-RF": ("change", "RF", 20, 15), "R6-S": ("change", "S", 20, 15)}
PRIMARY = "W4-P"
NAMES = {"W4-P": "W4, the product's fix prompt on one file (the verdict)", "W4-G": "W4, the generic instruction on one file",
         "R6-F": "R6, fix-prompt turn after a task without the rules", "R6-RF": "R6, fix-prompt turn after a task with the rules",
         "R6-S": "R6, generic turn after a task without the rules"}


def read_csv(path):
    return list(csv.DictReader(path.open())) if path.exists() else []


def number(text):
    return float(text) if text not in ("", None) else None


def answers(rows):
    return {row["item"]: row for row in rows if row["status"] == "ok" and row["answer"]}


def outcome(claude, aside):
    """"after" or "before" when both labellers name it, "same" when both say same, else "split"."""
    return claude if claude == aside else "split"


def file_meta(runs):
    meta = {}
    for run in runs:
        before, after = number(run["score_before"]), number(run["score_after"])
        meta[(run["file_id"], run["prompt"])] = {
            "repo": run["repo"], "band": run["band"], "valid": run["valid"] == "1", "structural": run["structural"] == "1",
            "delta": None if before is None or after is None else after - before}
    return meta


def change_meta(runs, repo_of):
    meta = {}
    for run in runs:
        start, after = number(run["score_start"]), number(run["score_after"])
        meta[(run["task"], run["arm"])] = {
            "repo": repo_of.get(run["task"], ""), "band": "", "structural": None,
            "valid": run["tests_ok"] == "1" and run["typecheck_ok"] != "0",
            "delta": None if start is None or after is None else after - start}
    return meta


def item_rows(items, claude, aside, meta):
    """One row per item both labellers read."""
    rows = []
    for item in items:
        c, a = claude.get(item["item"]), aside.get(item["item"])
        if c is None or a is None:
            continue
        rows.append({**item, **meta[item["part"]][(item["unit"], item["arm"])], "claude": c["answer"], "aside": a["answer"],
                     "outcome": outcome(c["answer"], a["answer"]), "clipped": "1" in (c["clipped"], a["clipped"])})
    return rows


def after_share(rows):
    counts = Counter(row["outcome"] for row in rows)
    decided = counts["after"] + counts["before"]
    return counts["after"] / decided if decided else None


def interval(rows, seed=SEED, rounds=ROUNDS):
    """Percentile interval of the share picking "after" among decided items, resampling items."""
    rnd = random.Random(seed)
    shares = []
    for _ in range(rounds):
        share = after_share([rnd.choice(rows) for _ in rows]) if rows else None
        if share is not None:
            shares.append(share)
    shares.sort()
    return (shares[int(0.025 * len(shares))], shares[min(len(shares) - 1, int(0.975 * len(shares)))]) if shares else (None, None)


def leave_one_out(rows):
    shares = [after_share([row for row in rows if row["repo"] != repo]) for repo in sorted({row["repo"] for row in rows})]
    shares = [share for share in shares if share is not None]
    return (min(shares), max(shares)) if shares else (None, None)


def decide(counts, share, low, high, loo, need_readable, need_decided):
    readable = sum(counts.values())
    decided = counts["after"] + counts["before"]
    if readable < need_readable:
        return "none (too few items read)"
    if counts["same"] >= readable / 2:
        return "no practical difference"
    if decided < need_decided:
        return "none (too few decided items)"
    if share >= WIN and low > 0.5 and loo[0] > 0.5:
        return "after better"
    if share <= 1 - WIN and high < 0.5 and loo[1] < 0.5:
        return "before better"
    return "not shown"


def verdict(rows, need_readable, need_decided):
    counts = Counter(row["outcome"] for row in rows)
    share = after_share(rows)
    low, high = interval(rows)
    loo = leave_one_out(rows)
    return {"readable": len(rows), "after": counts["after"], "before": counts["before"], "same": counts["same"],
            "split": counts["split"], "share": share, "low": low, "high": high, "leave_one_out_low": loo[0],
            "leave_one_out_high": loo[1], "verdict": decide(counts, share, low, high, loo, need_readable, need_decided)}


def mean(values):
    values = [value for value in values if value is not None]
    return sum(values) / len(values) if values else None


def score_link(rows):
    """Does a rise of the grader's own score go with being picked? Descriptive."""
    decided = [row for row in rows if row["outcome"] in ("after", "before") and row["delta"] is not None]
    rose = [row for row in decided if row["delta"] >= IMPROVED]
    flat = [row for row in decided if row["delta"] < IMPROVED]
    return {"mean_delta_after": mean(row["delta"] for row in decided if row["outcome"] == "after"),
            "mean_delta_before": mean(row["delta"] for row in decided if row["outcome"] == "before"),
            "rose": len(rose), "rose_after_share": after_share(rose), "flat": len(flat), "flat_after_share": after_share(flat)}


def agreement(rows):
    if not rows:
        return {"items": 0, "same_answer": None, "kappa": None}
    same = sum(row["claude"] == row["aside"] for row in rows) / len(rows)
    c, a = Counter(row["claude"] for row in rows), Counter(row["aside"] for row in rows)
    chance = sum(c[k] * a[k] for k in c) / len(rows) ** 2
    return {"items": len(rows), "same_answer": same, "kappa": (same - chance) / (1 - chance) if chance < 1 else None}


def group_result(rows, need_readable, need_decided):
    result = verdict(rows, need_readable, need_decided)
    result["unclipped"] = verdict([row for row in rows if not row["clipped"]], need_readable, need_decided)
    result["valid_only"] = verdict([row for row in rows if row["valid"]], need_readable, need_decided)
    result["by_band"] = {band: dict(Counter(row["outcome"] for row in rows if row["band"] == band))
                         for band in sorted({row["band"] for row in rows} - {""})}
    result["by_repo"] = {repo: dict(Counter(row["outcome"] for row in rows if row["repo"] == repo)) for repo in sorted({row["repo"] for row in rows})}
    result["picks"] = {name: dict(Counter(row[name] for row in rows)) for name in ("claude", "aside")}
    result["score"] = score_link(rows)
    result["agreement"] = agreement(rows)
    return result


def prompt_difference(rows, seed=SEED, rounds=ROUNDS):
    """W4: share picking "after" under the fix prompt minus under the generic instruction, resampling files."""
    by_file = {}
    for row in rows:
        if row["part"] == "file":
            by_file.setdefault(row["unit"], []).append(row)
    files = sorted(by_file)

    def difference(chosen):
        picked = [row for unit in chosen for row in by_file[unit]]
        p, g = (after_share([row for row in picked if row["arm"] == arm]) for arm in ("P", "G"))
        return None if p is None or g is None else p - g

    rnd = random.Random(seed)
    draws = sorted(d for d in (difference([rnd.choice(files) for _ in files]) for _ in range(rounds) if files) if d is not None)
    point = difference(files) if files else None
    return {"difference": point, "low": draws[int(0.025 * len(draws))] if draws else None,
            "high": draws[min(len(draws) - 1, int(0.975 * len(draws)))] if draws else None}


def labelling(calls):
    return {"calls": len(calls), "failed": sum(call["status"] != "ok" for call in calls),
            "minutes": sum(float(call["seconds"]) for call in calls) / 60,
            "claude_cost_usd": sum(float(call["cost_usd"] or 0) for call in calls if call["labeller"] == "claude")}


def analyze():
    items = read_csv(HERE / "h25-items.csv")
    repo_of = {row["task"]: row["repo"] for row in read_csv(HERE / "r5-tasks.csv")}
    meta = {"file": file_meta(read_csv(HERE.parent / "grader-validity" / "h15-runs.csv")),
            "change": change_meta(read_csv(HERE / "r6-runs.csv"), repo_of)}
    rows = item_rows(items, answers(read_csv(HERE / "h25-read-claude.csv")), answers(read_csv(HERE / "h25-read-aside.csv")), meta)
    groups = {name: group_result([row for row in rows if (row["part"], row["arm"]) == (part, arm)], need_readable, need_decided)
              for name, (part, arm, need_readable, need_decided) in GROUPS.items()}
    return {"verdict": groups[PRIMARY]["verdict"], "items": len(items), "read_by_both": len(rows), "groups": groups,
            "fix_prompt_minus_generic": prompt_difference(rows), "labelling": labelling(read_csv(HERE / "h25-label-calls.csv"))}


def pct(value):
    return "n/a" if value is None else f"{100 * value:.1f}%"


def num(value):
    return "n/a" if value is None else f"{value:+.1f}"


def group_lines(name, g):
    score = g["score"]
    lines = [f"## {NAMES[name]}", "", f"- Verdict: **{g['verdict']}**.",
             f"- Items read by both labellers {g['readable']}: both pick the code after the change in {g['after']}, the code before in {g['before']}, "
             f"both say same in {g['same']}, they differ in {g['split']}.",
             f"- After is picked in {pct(g['share'])} of the decided items (95% interval {pct(g['low'])} to {pct(g['high'])}; "
             f"with one repository left out {pct(g['leave_one_out_low'])} to {pct(g['leave_one_out_high'])}).",
             f"- Secondary: without items cut at the length cap, {g['unclipped']['after']} after and {g['unclipped']['before']} before "
             f"({pct(g['unclipped']['share'])}); valid changes only, {g['valid_only']['after']} after and {g['valid_only']['before']} before "
             f"({pct(g['valid_only']['share'])}).",
             f"- Picks: Claude Code {g['picks']['claude']}, Aside {g['picks']['aside']}; same answer on {pct(g['agreement']['same_answer'])} "
             f"(kappa {'n/a' if g['agreement']['kappa'] is None else format(g['agreement']['kappa'], '.2f')}).",
             f"- Score change of the grader (descriptive): mean {num(score['mean_delta_after'])} where after is picked, "
             f"{num(score['mean_delta_before'])} where before is picked; after is picked in {pct(score['rose_after_share'])} of the {score['rose']} "
             f"decided items whose score rose by {IMPROVED} or more and in {pct(score['flat_after_share'])} of the other {score['flat']}."]
    if g["by_band"]:
        lines.append("- By start-score band: " + "; ".join(f"{band} {counts}" for band, counts in g["by_band"].items()) + ".")
    return lines + [""]


def report(r):
    diff, lab = r["fix_prompt_minus_generic"], r["labelling"]
    lines = ["# H25 cheap check: existing cleanups read blind, each on its own", "",
             f"Items {r['items']}, read by both labellers {r['read_by_both']}.", "",
             f"**Verdict (W4, fix prompt): {r['verdict']}**", ""]
    for name, group in r["groups"].items():
        lines += group_lines(name, group)
    lines += ["## Across groups (secondary)", "",
              f"- W4, fix prompt minus generic instruction, share picking after: {num(None if diff['difference'] is None else 100 * diff['difference'])} points "
              f"(95% interval {num(None if diff['low'] is None else 100 * diff['low'])} to {num(None if diff['high'] is None else 100 * diff['high'])}).",
              f"- Labelling: {lab['calls']} calls, {lab['failed']} failed, {lab['minutes']:.1f} minutes, Claude Code list price US${lab['claude_cost_usd']:.2f} "
              "(Aside's is not reported by its CLI).", ""]
    return "\n".join(lines)


def main():
    result = analyze()
    (HERE / "results-h25.json").write_text(json.dumps(result, indent=1) + "\n")
    (HERE / "results-h25.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
