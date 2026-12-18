"""Builds t4-events.csv: one row per event file of the V2b, V2c and DT pairs, with stored scores.

Reads only files committed by those experiments. No history is read here.
Usage: python3 t4_events.py [grader-validity dir] [out csv]
"""
import csv
import json
import sys
from pathlib import Path

FIELDS = ["set", "pair", "group", "repo", "sha", "parent", "path",
          "lines_before", "lines_after", "score_before", "score_after"]
SETS = (("v2b", "v2b-pairs.csv"), ("v2c", "v2c-pairs.csv"), ("dt", "dt-pairs.csv"))


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def nested_scores(rows):
    """V2b and V2c store one row per file with before and after inside it."""
    return {row["key"]: (row["before"]["score"], row["after"]["score"])
            for row in rows
            if row["before"]["status"] == "scored" and row["after"]["status"] == "scored"}


def flat_scores(rows):
    """DT stores one row per side; only the pairs set under the current rubric is used."""
    sides = {}
    for row in rows:
        if row.get("set") == "pairs" and row.get("rubric") == "current" and row.get("status") == "scored":
            sides.setdefault(row["key"], {})[row["side"]] = row["score"]
    return {key: (both["before"], both["after"]) for key, both in sides.items()
            if "before" in both and "after" in both}


def load_scores(folder):
    return {
        "v2b": nested_scores(read_jsonl(folder / "v2b-scores.jsonl")),
        "v2c": nested_scores(read_jsonl(folder / "v2c-scores.jsonl")),
        "dt": flat_scores(read_jsonl(folder / "dt-scores.jsonl")),
    }


def event_rows(folder):
    scores = load_scores(folder)
    rows = []
    for name, filename in SETS:
        with open(folder / filename, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                key = f"{row['repo']}@{row['sha']}:{row['path']}"
                before, after = scores[name].get(key, ("", ""))
                rows.append({
                    "set": name, "pair": row["pair"], "group": row["group"], "repo": row["repo"],
                    "sha": row["sha"], "parent": row["parent"], "path": row["path"],
                    "lines_before": row["linesBefore"], "lines_after": row["linesAfter"],
                    "score_before": before, "score_after": after,
                })
    return rows


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent / "grader-validity"
    out = Path(argv[2]) if len(argv) > 2 else Path(__file__).resolve().parent / "t4-events.csv"
    rows = event_rows(folder)
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} event files, {len({(r['set'], r['pair']) for r in rows})} pairs, "
          f"{len({r['repo'] for r in rows})} repositories, "
          f"{sum(1 for r in rows if r['score_before'] == '')} without a stored score")


if __name__ == "__main__":
    main(sys.argv)
