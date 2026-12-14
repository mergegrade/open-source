"""H19 history collector (H19-PREREGISTRATION.md): for every file of V4's analysis table, count the
commits, authors and churn on its path in the 90, 180 and 365 days before the PR's base commit.

Needs clones of the default branches (H19_CLONES, one directory per repository named owner_name).
Writes h19-history.csv and h19-prs.csv. Author emails are counted in memory and never written.
    python h19_collect.py
"""
import csv
import json
import os
import subprocess
from datetime import datetime, timedelta, timezone

import pandas as pd

from v4_analyze import file_table, jsonl

CLONES = os.environ.get("H19_CLONES", "/home/user/v2clones")
WORK = os.environ.get("H19_WORK", "/tmp/h19-work")  # per-repository results, outside the repository
WINDOWS = (90, 180, 365)
DAY = 86400
COVER_DAYS = 366  # every window must lie inside the clone
MARGIN_DAYS = 240  # first guess for how much older than the merge a base can be


def git(repo_dir, *args, check=True):
    res = subprocess.run(["git", "-C", repo_dir, *args], capture_output=True, text=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {res.stderr.strip()[:300]}")
    return res.stdout.strip()


def is_ancestor(repo_dir, a, b):
    return subprocess.run(["git", "-C", repo_dir, "merge-base", "--is-ancestor", a, b], capture_output=True).returncode == 0


def merge_base(repo_dir, a, b):
    """The merge base, or None when the clone is too shallow to contain it."""
    return git(repo_dir, "merge-base", a, b, check=False) or None


def base_commit(repo_dir, ref, default):
    """(base sha, kind). kind: squash (ref never entered the default branch), merge, dropped, or
    uncovered (the clone must be deepened)."""
    if not is_ancestor(repo_dir, ref, default):
        base = merge_base(repo_dir, ref, default)
        return base, "squash" if base else "uncovered"
    first_parent_line = git(repo_dir, "rev-list", "--first-parent", default).splitlines()
    if ref in set(first_parent_line):
        return None, "dropped"  # fast-forward: ref lies on the first-parent line itself
    # git applies --first-parent before --ancestry-path, so the two sets are intersected here.
    descendants = set(git(repo_dir, "rev-list", "--ancestry-path", f"{ref}..{default}").splitlines())
    merge = [c for c in first_parent_line if c in descendants][-1]  # oldest one that contains ref
    first_parent = git(repo_dir, "rev-parse", f"{merge}^1")
    base = merge_base(repo_dir, ref, first_parent)
    return base, "merge" if base else "uncovered"


def window_counts(commits, t_base, windows=WINDOWS):
    """commits: [(committer time, author, churn)]. Counts per window (t_base − W days, t_base]."""
    out = {}
    for w in windows:
        inside = [c for c in commits if t_base - w * DAY < c[0] <= t_base]
        out[f"commits_{w}"] = len(inside)
        out[f"authors_{w}"] = len({c[1] for c in inside})
        out[f"churn_{w}"] = sum(c[2] for c in inside)
    return out


def parse_log(text):
    """Parses `git log --format=%x01%ct%x09%ae --numstat -- <one path>` into (time, author, churn)."""
    commits = []
    for block in text.split("\x01")[1:]:
        lines = [line for line in block.splitlines() if line.strip()]
        t, author = lines[0].split("\t", 1)
        churn = 0
        for line in lines[1:]:
            added, deleted = line.split("\t")[:2]
            churn += (int(added) if added.isdigit() else 0) + (int(deleted) if deleted.isdigit() else 0)
        commits.append((int(t), author.strip().lower(), churn))
    return commits


def path_history(repo_dir, base, t_base, path):
    since = datetime.fromtimestamp(t_base - (max(WINDOWS) + 1) * DAY, tz=timezone.utc).isoformat()
    text = git(repo_dir, "log", "--no-merges", "--format=%x01%ct%x09%ae", "--numstat", f"--since={since}", base, "--", path)
    return parse_log(text)


def shallow_boundary(repo_dir):
    path = os.path.join(repo_dir, ".git", "shallow")
    if not os.path.exists(path):
        return set()
    with open(path) as f:
        return {line.strip() for line in f if line.strip()}


def reclone(repo_dir, default_branch, since):
    """Replaces a clone whose shallow boundary git can no longer move with a fresh one."""
    url = git(repo_dir, "remote", "get-url", "origin")
    os.rename(repo_dir, repo_dir + ".broken")
    res = subprocess.run(["git", "clone", "-q", "--single-branch", "--branch", default_branch, "--no-tags", f"--shallow-since={since:%Y-%m-%d}", url, repo_dir], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"git clone {url}: {res.stderr.strip()[:300]}")


def deepen(repo_dir, default_branch, refs, since):
    """Deepens to `since`; when git cannot move the shallow boundary, clones again from that date."""
    if not shallow_boundary(repo_dir):
        git(repo_dir, "fetch", "-q", "origin", default_branch, *refs)
        return
    try:
        git(repo_dir, "fetch", "-q", f"--shallow-since={since:%Y-%m-%d}", "origin", default_branch, *refs)
    except RuntimeError:
        reclone(repo_dir, default_branch, since)
        git(repo_dir, "fetch", "-q", f"--shallow-since={since:%Y-%m-%d}", "origin", default_branch, *refs)


def prepare_repo(repo_dir, prs):
    """Fetches the reference commits and deepens the clone until every window is covered."""
    default = git(repo_dir, "symbolic-ref", "refs/remotes/origin/HEAD")
    branch = default.rsplit("/", 1)[-1]
    refs = sorted(set(prs["ref"]))
    since = pd.to_datetime(prs["mergedAt"]).min().to_pydatetime() - timedelta(days=COVER_DAYS + MARGIN_DAYS)
    for _ in range(8):
        deepen(repo_dir, branch, refs, since)
        bases = {ref: base_commit(repo_dir, ref, default) for ref in refs}
        uncovered = any(kind == "uncovered" for _, kind in bases.values())
        boundary = shallow_boundary(repo_dir)
        times = [int(git(repo_dir, "log", "-1", "--format=%ct", b)) for b, _ in bases.values() if b]
        need = datetime.fromtimestamp(min(times) - COVER_DAYS * DAY, tz=timezone.utc) if times else since
        on_boundary = any(b in boundary for b, _ in bases.values() if b)
        if not uncovered and not on_boundary and (not boundary or since <= need):
            return default, bases
        since = min(since, need) - timedelta(days=180)
    raise RuntimeError(f"{repo_dir}: history does not cover the windows after deepening")


def collect_repo(repo, prs, files, first_comment):
    repo_dir = os.path.join(CLONES, repo.replace("/", "_"))
    _, bases = prepare_repo(repo_dir, prs)
    pr_rows, file_rows = [], []
    for pr in prs.itertuples():
        base, kind = bases[pr.ref]
        pr_key = f"{repo}#{pr.pr}"
        if base is None:
            pr_rows.append({"pr_key": pr_key, "kind": kind, "base": "", "base_time": "", "gap_days": ""})
            continue
        t_base = int(git(repo_dir, "log", "-1", "--format=%ct", base))
        gap = (first_comment[pr_key] - t_base) / DAY
        pr_rows.append({"pr_key": pr_key, "kind": kind, "base": base, "base_time": datetime.fromtimestamp(t_base, tz=timezone.utc).isoformat(), "gap_days": round(gap, 1)})
        for f in files[files["pr_key"] == pr_key].itertuples():
            exists = subprocess.run(["git", "-C", repo_dir, "cat-file", "-e", f"{base}:{f.path}"], capture_output=True).returncode == 0
            counts = window_counts(path_history(repo_dir, base, t_base, f.path), t_base)
            file_rows.append({"key": f.key, "new": int(f.status == "added"), "exists_at_base": int(exists), **counts})
    return pr_rows, file_rows


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    comments = pd.DataFrame(jsonl("v4-comments.jsonl"))
    files = file_table(pd.read_csv("v4-files.csv"), comments, pd.DataFrame(jsonl("v4-labels-final.jsonl")).drop_duplicates("id"), pd.DataFrame(jsonl("v4-scores.jsonl")))
    prs = pd.read_csv("v4-prs.csv")
    prs["pr_key"] = prs["repo"] + "#" + prs["pr"].astype(str)
    prs = prs[prs["pr_key"].isin(set(files["pr_key"]))].drop_duplicates("pr_key")
    comments["pr_key"] = comments["repo"] + "#" + comments["pr"].astype(str)
    first_comment = {k: int(pd.Timestamp(v).timestamp()) for k, v in comments.groupby("pr_key")["created"].min().items()}
    pr_rows, file_rows, log = [], [], {}
    os.makedirs(WORK, exist_ok=True)
    for repo, repo_prs in prs.groupby("repo"):
        cache = os.path.join(WORK, repo.replace("/", "_") + ".json")
        if os.path.exists(cache):  # a finished repository is not collected twice after a failed run
            with open(cache) as fh:
                p, f = json.load(fh)
        else:
            p, f = collect_repo(repo, repo_prs, files, first_comment)
            with open(cache, "w") as fh:
                json.dump([p, f], fh)
        pr_rows += p
        file_rows += f
        log[repo] = {"prs": len(p), "files": len(f)}
        print(repo, log[repo], flush=True)
    write_csv("h19-prs.csv", pr_rows)
    write_csv("h19-history.csv", file_rows)
    print(json.dumps({"prs": len(pr_rows), "files": len(file_rows)}))


if __name__ == "__main__":
    main()
