"""The seeded walk of the planted cases (PREREGISTRATION-S3.md, "Planted cases") as JSON on stdout:
{group: [{repo, draws}]}; `draws` are the seeded numbers that order a repository's functions and
pick the importer that is left behind. Repositories of the sample and the slop samples are left out."""
import csv
import json
import random
import sys
from pathlib import Path

from s3_sample import REPOS, SEED, candidates, shuffled

sample = list(csv.DictReader((Path(__file__).resolve().parent / "s3-sample.csv").open()))
if sys.argv[1] == "dev":  # the trial before the freeze: the dev repositories only
    pool, used = {row["repo"]: {"group": row["group"]} for row in sample if row["role"] == "dev"}, set()
else:
    pool, used = candidates(*sys.argv[1:3]), {row["repo"] for row in sample}
out = {}
for group in REPOS:
    out[group] = []
    for repo in shuffled([r for r in pool if pool[r]["group"] == group], SEED):
        if repo not in used:
            rnd = random.Random(f"{SEED}:{repo}:planted")
            out[group].append({"repo": repo, "draws": [rnd.random() for _ in range(200)]})
json.dump(out, sys.stdout)
