"""S2 step 0 (PREREGISTRATION-S2.md, "Hand check"): draws the cleanups whose export comparison is
checked by reading, up to 10 with a removed or changed export and 10 with none, seed 20261223, from
the sorted S1 rows of s2-kept.csv.

  python3 s2_handcheck.py    → set,task,arm,flagged on standard output
"""
import csv
import random
from pathlib import Path

SEED = 20261223
EACH = 10


def drawn(rows):
    mine = sorted((row for row in rows if row["set"] == "s1" and row["status"] == "ok"), key=lambda row: (row["task"], row["arm"]))
    flagged = [row for row in mine if int(row["exports_removed"]) + int(row["exports_changed"]) > 0]
    clean = [row for row in mine if row not in flagged]
    rnd = random.Random(SEED)
    return [(row, int(group is flagged)) for group in (flagged, clean) for row in rnd.sample(group, min(EACH, len(group)))]


if __name__ == "__main__":
    with (Path(__file__).resolve().parent / "s2-kept.csv").open(newline="") as source:
        for row, flag in sorted(drawn(list(csv.DictReader(source))), key=lambda pair: (-pair[1], pair[0]["task"], pair[0]["arm"])):
            print(row["set"], row["task"], row["arm"], flag, sep=",")
