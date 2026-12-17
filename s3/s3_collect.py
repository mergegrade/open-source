"""S3 stage 1, which commit of each PR is graded (PREREGISTRATION-S3.md, "What is graded").

  python3 s3_collect.py dev|test <work folder>

Appends {repo, pr, role, merged, agent, head, base, head_rule, review_commits} to heads.jsonl in the
work folder, outside the repository. GitHub is only read. `test` refuses to start before the freeze.

S3b sets S3_SAMPLE=s3b-sample.csv (and a work folder of its own); the default is S3's sample.

A commit "changes no file the analyzer scores" when the PR's diff at that commit (from its merge
base) has none. An account without a name (deleted) counts as a person other than the author.
"""
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from s3_sample import GitHub, Missing, is_bot, scored, when

HERE = Path(__file__).resolve().parent


def first_feedback(gh, repo, number, author):
    """The earliest word on the PR by someone who is neither a bot nor its author."""
    told = [(r.get("submitted_at"), r["user"]) for r in gh.pages(f"/repos/{repo}/pulls/{number}/reviews")]
    told += [(c["created_at"], c["user"]) for path in ("pulls", "issues") for c in gh.pages(f"/repos/{repo}/{path}/{number}/comments")]
    login = (author or {}).get("login")
    others = [when(at) for at, user in told if at and not is_bot(user) and (user is None or user["login"] != login)]
    return min(others, default=None)


def diff_at(gh, repo, base, sha):
    """(merge base, whether the PR changes a scored file at `sha`)."""
    compared = gh.get(f"/repos/{repo}/compare/{base}...{sha}?per_page=1")[0]
    names = [f["filename"] for f in compared.get("files") or [] if f["status"] != "removed"]
    return compared["merge_base_commit"]["sha"], bool(names and scored(names))


def choose(gh, repo, number):
    pull = gh.get(f"/repos/{repo}/pulls/{number}")[0]
    commits = gh.pages(f"/repos/{repo}/pulls/{number}/commits")
    feedback = first_feedback(gh, repo, number, pull["user"])
    base = pull["base"]["sha"]
    early = [i for i, c in enumerate(commits) if feedback is None or when(c["commit"]["committer"]["date"]) <= feedback]
    if early:
        index = early[-1] if feedback else len(commits) - 1
        merge_base, source = diff_at(gh, repo, base, commits[index]["sha"])
        if source:
            return commits, index, merge_base, "before_feedback" if feedback else "no_feedback"
    for index, commit in enumerate(commits):
        merge_base, source = diff_at(gh, repo, base, commit["sha"])
        if source:
            return commits, index, merge_base, "first_source_commit"
    raise LookupError("no commit changes a scored file")


def frozen():
    """Whether the check scripts are committed and pushed with the sha256 of s3-setup.json."""
    return subprocess.run(["node", str(HERE / "s3-run.mjs"), "frozen"]).returncode == 0


def main():
    role, work = sys.argv[1], Path(sys.argv[2])
    if role == "test" and not frozen():
        raise SystemExit("no freeze commit: no PR of a test repository is fetched")
    path = work / "heads.jsonl"
    done = {(r["repo"], r["pr"]) for r in map(json.loads, path.read_text().splitlines())} if path.exists() else set()
    gh = GitHub()
    with path.open("a") as out:
        for row in csv.DictReader((HERE / os.environ.get("S3_SAMPLE", "s3-sample.csv")).open()):
            if row["role"] != role or (row["repo"], row["pr"]) in done:
                continue
            found = {k: row[k] for k in ("repo", "group", "pr", "role", "merged", "agent")}
            try:
                commits, index, base, rule = choose(gh, row["repo"], row["pr"])
                found |= {"head": commits[index]["sha"], "base": base, "head_rule": rule, "review_commits": len(commits) - 1 - index, "status": ""}
            except LookupError:
                found |= {"status": "excluded_files"}
            except Missing as err:
                found |= {"status": "error", "error": f"GitHub {err}"}
            out.write(json.dumps(found) + "\n")
            out.flush()
            print(row["repo"], row["pr"], found["status"] or found["head_rule"], f"({gh.calls} calls)", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
