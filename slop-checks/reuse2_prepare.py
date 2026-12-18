"""Reuse list experiment round 2 (REUSE-PREREGISTRATION-2.md): re-check X with the round-1 code for the 26 comments
kept in reuse-source/reuse2-candidates.csv. Needs reuse-source/reuse2-commits.csv (comment_id, commented, x_path: the file defining X at base, which sets
the language family).
Writes reuse2-f.csv. /home/user/venv-c/bin/python reuse2_prepare.py"""
import csv
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reuse_prepare as rp  # noqa: E402

csv.field_size_limit(10 ** 9)
OUT = os.path.join(HERE, "reuse2-f.csv")


def main():
    commits = {r["comment_id"]: r for r in csv.DictReader(open(os.path.join(HERE, "reuse-source", "reuse2-commits.csv")))}
    rows = [r for r in csv.DictReader(open(os.path.join(HERE, "reuse-source", "reuse2-candidates.csv"))) if r["reader_x"]]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, rp.KEYS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            t = {"comment_id": r["comment_id"], "repo": r["repo"], "pr": r["pr"], "base": r["base"],
                 "commented": commits[r["comment_id"]]["commented"], "named": r["reader_x"], "path": commits[r["comment_id"]]["x_path"]}
            t0 = time.time()
            try:
                res = rp.prepare(t)
            except Exception as err:  # recorded per comment
                res = {"status": "error", "error": str(err).split("\n")[0][:200], "named": t["named"]}
            w.writerow({"comment_id": t["comment_id"], "split": "", "repo": t["repo"], "pr": t["pr"], **res,
                        "seconds": int(time.time() - t0)})
            fh.flush()
            print(t["comment_id"], t["repo"], res.get("status"), t["named"], "in_f", res.get("named_in_f"), res.get("family"),
                  res.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
