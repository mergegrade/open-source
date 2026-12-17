"""S3b, the sample (PREREGISTRATION-S3B.md, "Sample"): S3's walk continued.

  python3 s3b_sample.py <slop1-agent-candidates.csv> <folder with slop1-sample.csv, slop2-sample.csv> <work folder>

Same candidate list, same shuffled order of each group, same screen and per-repository order as
s3_sample.py (imported, not changed). Each group's walk starts after the last repository that S3's
walk screened (the last of that group's order with a row in s3-screen.csv). The first 60 js and 40 py
repositories to qualify are the sample, all with role `test`. Writes s3b-screen.csv and
s3b-sample.csv; s3-screen.csv and s3-sample.csv are only read. Resumable through its own journal
(s3b-screen.jsonl in the work folder).
"""
import csv
import json
import sys
from pathlib import Path

import s3_sample as s3

REPOS = {"js": 60, "py": 40}


def walk(gh, pool, order, group, journal, log):
    """s3_sample.walk's body over a given order (that function shuffles the whole group itself)."""
    found = {}
    for repo in order:
        if len(found) == REPOS[group]:
            break
        kept = []
        for merged in ("1", "0"):
            good = 0
            for index, number in enumerate(s3.shuffled(pool[repo][merged], f"{s3.SEED}:{repo}:{merged}")[:s3.TRIES], 1):
                key = f"{repo}#{number}"
                if key not in journal:
                    result = s3.screen(gh, repo, number, merged)
                    journal[key] = {"repo": repo, "group": group, "pr": number, "merged": merged, "agent": pool[repo][merged][number], "order": index, "result": result}
                    log.write(json.dumps(journal[key]) + "\n")
                    log.flush()
                if journal[key]["result"] == "kept":
                    good += 1
                    kept.append((number, merged))
                if good == s3.NEED:
                    break
            if good < s3.NEED:
                break
        else:
            found[repo] = kept
            print(group, len(found), repo, f"({gh.calls} calls)", flush=True)
    return found


def main():
    listing, slop, work = sys.argv[1:4]
    screened = list(csv.DictReader((s3.HERE / "s3-screen.csv").open()))
    seen = {row["repo"] for row in screened}
    path = Path(work) / "s3b-screen.jsonl"
    journal = {f"{r['repo']}#{r['pr']}": r for r in map(json.loads, path.read_text().splitlines())} if path.exists() else {}
    pool, gh, sample = s3.candidates(listing, slop), s3.GitHub(), []
    with path.open("a") as log:
        for group in REPOS:
            order = s3.shuffled([r for r in pool if pool[r]["group"] == group], s3.SEED)
            last = max(i for i, repo in enumerate(order) if repo in seen)
            rest = order[last + 1:]
            assert not seen & set(rest)
            print(group, "starts after", last + 1, "of", len(order), flush=True)
            found = walk(gh, pool, rest, group, journal, log)
            if len(found) < REPOS[group]:
                raise SystemExit(f"{group}: only {len(found)} repositories qualify")
            sample += [{"repo": repo, "group": group, "pr": n, "merged": m, "agent": pool[repo][m][n], "role": "test"}
                       for repo, kept in found.items() for n, m in kept]
    s3.write("s3b-screen.csv", s3.SCREEN, journal.values())
    s3.write("s3b-sample.csv", s3.SAMPLE, sample)
    print("done", len(sample), "PRs", flush=True)


if __name__ == "__main__":
    main()
