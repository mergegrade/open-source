"""H25 Amendment 1 (H25-AMENDMENT-1.md): a check of the readers.

  python3 h25_check.py draw                               reading order → h25-check-items.csv
  python3 h25_check.py read W4_DATA R6_DATA V1_WORK [LABELLER]
                                                          → h25-check-<labeller>.csv, h25-check-calls-<labeller>.csv

Parts:
  control  V1's rule-made variants of 50 public files (V1_WORK/src/<id>.<ext> against
           V1_WORK/variants/<id>/<kind>.<ext>), shown as versions A and B with H25's file prompt.
           Read by all three labellers. D1, D5, D6 should lose to the original; I2, I3 should be "same".
  file     H25's W4 items from public repositories, read again by the outside labeller only.
  change   H25's R6 second turns, read again by the outside labeller only.
  pair     R6's 30 F-against-R pairs (r6-pair-prompt.md), read by the outside labeller only.
The outside labeller is an OpenAI model run by the `codex` CLI in an empty folder. Claude Code and
Aside see opposite sides of a control item; the outside labeller sees what Claude Code sees.
Each labeller writes its own two files, so the three can run side by side. A stopped reading
resumes where it stopped.
"""
import csv
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import h25_measure as h25
from r6_measure import diff_path, pair_prompt

HERE = Path(__file__).resolve().parent
GRADER = HERE.parent / "grader-validity"
SEED = 20261221
PER_KIND = 20
WORSE = ("D1", "D5", "D6")   # the variant should read worse
EQUAL = ("I2", "I3")         # the variant should read the same
WEAK = ("D3",)               # comments removed: the prompt says fewer comments alone is not worse; descriptive
PUBLIC = ("hono", "excalidraw")
JS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
CODEX_MODEL = "gpt-5.6-terra"
CODEX_EFFORT = "medium"
# The model Aside's log shows for the earlier readings; "default" runs Aside as those readings did,
# with no model named.
ASIDE_MODEL = os.environ.get("H25_ASIDE_MODEL", "anthropic/claude-opus-5-5")
ITEM_FIELDS = ["item", "part", "unit", "arm", "shown"]
READ_FIELDS = ["item", "answer", "raw", "reason", "clipped", "status"]
CALL_FIELDS = ["labeller", "model", "item", "seconds", "cost_usd", "status"]
LABELLERS = {"control": ("claude", "aside", "codex"), "file": ("codex",), "change": ("codex",), "pair": ("codex",)}
# The outside labeller runs on a subscription with a usage limit: the parts the verdicts need go first.
PRIORITY = {("control", ""): 0, ("file", "P"): 1, ("pair", ""): 2, ("file", "G"): 3, ("change", ""): 4}
FLIP = {**h25.FLIP, "original": "variant", "variant": "original", "F": "R", "R": "F"}


def control_units(manifest, sample):
    """{kind: [file ids]} of V1's applicable JS/TS variants of the kinds the check uses."""
    language = {row["id"]: row["path"].endswith(JS) for row in sample}
    units = {}
    for row in manifest:
        if row["kind"] in WORSE + EQUAL + WEAK and row["applicable"] == "1" and language.get(row["id"]):
            units.setdefault(row["kind"], []).append(row["id"])
    return units


def check_order(manifest, sample, w4_runs, h25_items, r6_pairs, seed=SEED):
    """Every item of the check in one seeded order, each with the side Claude Code and the outside
    labeller see."""
    rnd = random.Random(seed)
    items = []
    for kind, ids in sorted(control_units(manifest, sample).items()):
        for unit in sorted(rnd.sample(sorted(ids), min(PER_KIND, len(ids)))):
            items.append({"part": "control", "unit": unit, "arm": kind, "shown": rnd.choice(["original", "variant"])})
    public = {row["file_id"] for row in w4_runs if row["repo"] in PUBLIC}
    for item in sorted(h25_items, key=lambda i: int(i["item"])):
        if item["part"] == "file" and item["unit"] in public:
            items.append({"part": "file", "unit": item["unit"], "arm": item["arm"], "shown": rnd.choice(["before", "after"])})
        elif item["part"] == "change":
            items.append({"part": "change", "unit": item["unit"], "arm": item["arm"], "shown": rnd.choice(["forward", "reverse"])})
    for pair in sorted(r6_pairs, key=lambda p: p["task"]):
        if pair["comparison"] == "FR":
            items.append({"part": "pair", "unit": pair["task"], "arm": "FR", "shown": rnd.choice(["F", "R"])})
    rnd.shuffle(items)
    return [{"item": i, **item} for i, item in enumerate(items, 1)]


def draw():
    rows = check_order(h25.read_csv(GRADER / "manifest.csv"), h25.read_csv(GRADER / "sample.csv"), h25.read_csv(GRADER / "h15-runs.csv"),
                       h25.read_csv(HERE / "h25-items.csv"), h25.read_csv(HERE / "r6-pair-items.csv"))
    write_csv("h25-check-items.csv", ITEM_FIELDS, rows)


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def shown_to(item, labeller):
    return FLIP[item["shown"]] if labeller == "aside" else item["shown"]


# --- the three labellers -------------------------------------------------------------------------

def ask_aside(prompt, item):
    model = [] if ASIDE_MODEL == "default" else ["--model", ASIDE_MODEL]
    done = subprocess.run(["aside", "exec", "--agent", "claude-code", *model, "--title", f"H25 check {item}", "--timeout", "30m", prompt],
                          capture_output=True, text=True, timeout=2400, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"aside exited {done.returncode}: {done.stderr[:200]}")
    return done.stdout, 0.0


def ask_codex(prompt, _item):
    """One `codex exec` call in an empty folder: read-only sandbox, no session kept, the user's
    configuration ignored. The reply is the last message file, or stdout when there is none."""
    with tempfile.TemporaryDirectory() as empty:
        last = Path(empty) / "last-message.txt"
        done = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--ignore-user-config",
                               "-m", CODEX_MODEL, "-c", f'model_reasoning_effort="{CODEX_EFFORT}"', "--output-last-message", str(last), prompt],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900, cwd=empty, check=False)
        if done.returncode != 0:
            raise RuntimeError(f"codex exited {done.returncode}: {done.stderr[-300:]}")
        return (last.read_text() if last.exists() else done.stdout), 0.0


CALLS = {"claude": h25.ask_claude, "aside": ask_aside, "codex": ask_codex}
MODELS = {"claude": "claude-sonnet-5-5", "aside": ASIDE_MODEL, "codex": f"{CODEX_MODEL} ({CODEX_EFFORT})"}


def asked_twice(labeller, item, prompt, parse):
    """The parsed answer, asking once more when a reply does not parse; None after two failures."""
    for _ in range(2):
        started, cost, parsed = time.time(), 0.0, None
        try:
            reply, cost = CALLS[labeller](prompt, item)
            parsed = parse(reply)
        except (RuntimeError, subprocess.TimeoutExpired, ValueError, OSError) as error:
            print(labeller, item, "failed:", str(error)[:200], flush=True)
        rows = h25.read_csv(HERE / f"h25-check-calls-{labeller}.csv")
        rows.append({"labeller": labeller, "model": MODELS[labeller], "item": item, "seconds": round(time.time() - started),
                     "cost_usd": cost, "status": "ok" if parsed is not None else "failed"})
        write_csv(f"h25-check-calls-{labeller}.csv", CALL_FIELDS, rows)
        if parsed is not None:
            return parsed
    return None


# --- one reader per part: (answer, raw, reason, clipped) or None ---------------------------------

def control_texts(v1_work, item):
    source = sorted((Path(v1_work) / "src").glob(f"{item['unit']}.*"))
    variant = sorted((Path(v1_work) / "variants" / item["unit"]).glob(f"{item['arm']}.*"))
    if len(source) != 1 or len(variant) != 1:
        raise RuntimeError(f"expected one original and one {item['arm']} variant for {item['unit']}")
    return {"original": source[0].read_text(errors="replace"), "variant": variant[0].read_text(errors="replace")}


def two_versions(labeller, item, texts, instructions):
    """A and B reading of two texts keyed by their names; the answer is a name or "same"."""
    shown_a = shown_to(item, labeller)
    clipped = int(max(len(text) for text in texts.values()) > h25.MAX_VERSION)
    parsed = asked_twice(labeller, item["item"], h25.file_prompt(instructions, texts[shown_a], texts[FLIP[shown_a]]), h25.parse_better)
    if parsed is None:
        return None
    return {"A": shown_a, "B": FLIP[shown_a], "same": "same"}[parsed[0]], parsed[0], parsed[1], clipped


def read_control(labeller, item, data, prompts):
    return two_versions(labeller, item, control_texts(data["v1"], item), prompts["file"])


def read_file(labeller, item, data, prompts):
    folder = h25.run_dir(data["w4"], item)
    target = h25.json.loads((folder / "run.json").read_text())["path"]
    texts = {side: h25.version_text(folder / side, target) for side in ("before", "after")}
    return two_versions(labeller, item, texts, prompts["file"])


def read_change(labeller, item, data, prompts):
    diff = (Path(data["r6"]) / "r6-runs" / f"{item['unit']}-{item['arm']}" / "turn.patch").read_text(errors="replace")
    direction = shown_to(item, labeller)
    shown = h25.strip_index(diff) if direction == "forward" else h25.reverse_diff(diff)
    parsed = asked_twice(labeller, item["item"], h25.change_prompt(prompts["change"], shown), h25.parse_after)
    return None if parsed is None else (h25.change_answer(parsed[0], direction), parsed[0], parsed[1], int(len(shown) > h25.MAX_CHANGE))


def read_pair(labeller, item, data, prompts):
    arm_a = shown_to(item, labeller)
    diffs = {arm: diff_path(data["r6"], item["unit"], arm).read_text(errors="replace") for arm in ("F", "R")}
    if diffs["F"] == diffs["R"]:  # nothing to compare: recorded without a call, as R6 did
        return "same", "identical", "identical diffs", 0
    task_text = (Path(data["r6"]) / "runs" / f"{item['unit']}-with" / "prompt.txt").read_text(errors="replace")
    parsed = asked_twice(labeller, item["item"], pair_prompt(prompts["pair"], task_text, diffs[arm_a], diffs[FLIP[arm_a]]), h25.parse_better)
    if parsed is None:
        return None
    return {"A": arm_a, "B": FLIP[arm_a], "same": "same"}[parsed[0]], parsed[0], parsed[1], int(max(map(len, diffs.values())) > 30_000)


READERS = {"control": read_control, "file": read_file, "change": read_change, "pair": read_pair}


def reading_order(items, labeller):
    """A labeller's items: the drawn order, and for the outside labeller the parts in PRIORITY order."""
    mine = [item for item in items if labeller in LABELLERS[item["part"]]]
    if labeller != "codex":
        return mine
    return sorted(mine, key=lambda i: (PRIORITY.get((i["part"], i["arm"]), PRIORITY.get((i["part"], ""))), int(i["item"])))


def read_with(labeller, data, prompts):
    target = f"h25-check-{labeller}.csv"
    rows = [row for row in h25.read_csv(HERE / target) if row["status"] == "ok"]
    done = {row["item"] for row in rows}
    for item in reading_order(h25.read_csv(HERE / "h25-check-items.csv"), labeller):
        if item["item"] in done:
            continue
        result = READERS[item["part"]](labeller, item, data, prompts)
        if result is None:
            rows.append({"item": item["item"], "answer": "", "raw": "", "reason": "", "clipped": "", "status": "failed"})
        else:
            answer, raw, reason, clipped = result
            rows.append({"item": item["item"], "answer": answer, "raw": raw, "reason": reason, "clipped": clipped, "status": "ok"})
        write_csv(target, READ_FIELDS, rows)
        print(labeller, item["item"], item["part"], rows[-1]["status"], flush=True)


def read(w4_data, r6_data, v1_work, only=None):
    data = {"w4": w4_data, "r6": r6_data, "v1": v1_work}
    prompts = {"file": (HERE / "h25-file-prompt.md").read_text().strip(), "change": (HERE / "h25-change-prompt.md").read_text().strip(),
               "pair": (HERE / "r6-pair-prompt.md").read_text().strip()}
    for labeller in [only] if only else ("codex", "claude", "aside"):
        read_with(labeller, data, prompts)


def main():
    if sys.argv[1:] == ["draw"]:
        return draw()
    if len(sys.argv) in (5, 6) and sys.argv[1] == "read" and (len(sys.argv) == 5 or sys.argv[5] in CALLS):
        return read(*(Path(arg).expanduser() for arg in sys.argv[2:5]), *sys.argv[5:])
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
