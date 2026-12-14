#!/usr/bin/env python3
"""M3 step 2: re-create the PRs of m3/pairs.tsv inside forks, so MergeGrade can grade them.

For each repository in pairs.tsv: fork it under FORK_OWNER (default branch only), create
branch mg/base-N at the PR's base sha and mg/pr-N at its head sha (N = upstream PR number),
then open a PR mg/pr-N -> mg/base-N inside the fork. PR titles and bodies name no upstream PR,
issue or user, so nothing links back upstream or notifies anyone.

At most DAILY_LIMIT PRs are opened per UTC day (whole pairs only); pairs are taken round-robin
across repositories (pair 01 of every repo, then pair 02, ...). Opened PRs are recorded in
m3/fork-prs.tsv, so running the script again on a later day continues where it stopped.

    python3 m3/scripts/forks.py            # fork, create branches, open today's PRs
    python3 m3/scripts/forks.py --dry-run  # show what would be done

Uses the gh CLI for authentication. Never merges anything.
"""
import argparse, csv, re, datetime, json, os, subprocess, sys, time

FORK_OWNER = "Ustay-coder"
DAILY_LIMIT = 20
PR_GAP = 75  # seconds between PRs
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # m3/
PAIRS = os.path.join(HERE, "pairs.tsv")
OUT = os.path.join(HERE, "fork-prs.tsv")
COLS = ["match_id", "repo", "kind", "upstream_number", "fork", "base_branch", "head_branch",
        "base_sha", "head_sha", "fork_pr", "fork_pr_url", "opened_at"]
BODY = ("Re-created from a merged pull request for a code-review grading experiment (M3). "
        "Not for merge.")


def gh(method, path, body=None, ok=(200, 201)):
    cmd = ["gh", "api", "-X", method, path, "-H", "Accept: application/vnd.github+json", "--include"]
    if body is not None:
        cmd += ["--input", "-"]
    for attempt in range(5):
        p = subprocess.run(cmd, input=json.dumps(body) if body is not None else None,
                           capture_output=True, text=True)
        parts = re.split(r"\r?\n\r?\n", p.stdout, maxsplit=1)
        head, text = parts[0], (parts[1] if len(parts) > 1 else "")
        status = int(head.split()[1]) if head.startswith("HTTP") else 0
        data = json.loads(text) if text.strip() else None
        if status in ok:
            return status, data
        if status >= 500 or status == 0 or (status == 403 and "rate limit" in text.lower()):
            time.sleep(15 * (attempt + 1))
            continue
        return status, data
    return status, data


def ensure_fork(upstream, dry):
    name = upstream.split("/")[1]
    status, data = gh("GET", f"/repos/{FORK_OWNER}/{name}", ok=(200,))
    if status == 200:
        if not data.get("fork") or data.get("parent", {}).get("full_name") != upstream:
            sys.exit(f"{FORK_OWNER}/{name} exists but is not a fork of {upstream}")
        return f"{FORK_OWNER}/{name}"
    if dry:
        print(f"would fork {upstream}")
        return f"{FORK_OWNER}/{name}"
    status, data = gh("POST", f"/repos/{upstream}/forks", {"default_branch_only": True}, ok=(202,))
    if status != 202:
        sys.exit(f"fork of {upstream} failed: {status} {data}")
    fork = data["full_name"]
    for _ in range(60):  # forking is asynchronous
        if gh("GET", f"/repos/{fork}/branches?per_page=1", ok=(200,))[0] == 200:
            break
        time.sleep(5)
    print(f"forked {upstream} -> {fork}", flush=True)
    return fork


def ensure_branch(fork, branch, sha, dry):
    status, data = gh("GET", f"/repos/{fork}/git/ref/heads/{branch}", ok=(200,))
    if status == 200:
        if data["object"]["sha"] != sha:
            sys.exit(f"{fork} {branch} points at {data['object']['sha']}, expected {sha}")
        return
    if dry:
        print(f"would create {fork} {branch} at {sha[:10]}")
        return
    status, data = gh("POST", f"/repos/{fork}/git/refs", {"ref": f"refs/heads/{branch}", "sha": sha}, ok=(201,))
    if status != 201:
        sys.exit(f"creating {fork} {branch} at {sha} failed: {status} {data}")


def load(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=DAILY_LIMIT, help="PRs to open today, at most")
    args = ap.parse_args()

    rows = load(PAIRS)
    done = load(OUT)
    opened = {(r["repo"], r["upstream_number"]) for r in done if r["fork_pr"]}
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    budget = min(args.limit, DAILY_LIMIT - sum(r["opened_at"].startswith(today) for r in done))

    repos = list(dict.fromkeys(r["repo"] for r in rows))
    forks = {repo: ensure_fork(repo, args.dry_run) for repo in repos}
    for r in rows:  # branches for every pair up front: creating refs notifies nobody
        ensure_branch(forks[r["repo"]], f"mg/base-{r['number']}", r["base_sha"], args.dry_run)
        ensure_branch(forks[r["repo"]], f"mg/pr-{r['number']}", r["head_sha"], args.dry_run)
    print("branches ready", flush=True)

    pairs = {}
    for r in rows:
        pairs.setdefault((r["repo"], r["match_id"]), []).append(r)
    order = sorted(pairs, key=lambda k: (int(k[1].rsplit("-", 1)[1]), repos.index(k[0])))  # round-robin
    new = []
    for key in order:
        members = sorted(pairs[key], key=lambda r: r["kind"])  # agent, then human
        todo = [r for r in members if (r["repo"], r["number"]) not in opened]
        if not todo:
            continue
        if len(todo) > budget:
            break
        for r in todo:
            fork = forks[r["repo"]]
            title = f"M3 {r['repo']} pair {r['match_id']} {r['kind']}"
            if args.dry_run:
                print(f"would open {fork}: {title}")
                budget -= 1
                continue
            status, data = gh("POST", f"/repos/{fork}/pulls", {
                "title": title, "body": BODY, "head": f"mg/pr-{r['number']}",
                "base": f"mg/base-{r['number']}", "maintainer_can_modify": False}, ok=(201,))
            if status == 422 and "already exists" in json.dumps(data):
                # an earlier POST created it but its response was lost (a 5xx, then the retry): adopt it
                owner = fork.split("/")[0]
                found = gh("GET", f"/repos/{fork}/pulls?state=all&head={owner}:mg/pr-{r['number']}", ok=(200,))[1] or []
                found = [p for p in found if p["base"]["ref"] == f"mg/base-{r['number']}"]
                if found:
                    status, data = 201, found[0]
            if status != 201:
                sys.exit(f"opening {title} failed: {status} {data}")
            rec = {"match_id": r["match_id"], "repo": r["repo"], "kind": r["kind"],
                   "upstream_number": r["number"], "fork": fork, "base_branch": f"mg/base-{r['number']}",
                   "head_branch": f"mg/pr-{r['number']}", "base_sha": r["base_sha"], "head_sha": r["head_sha"],
                   "fork_pr": data["number"], "fork_pr_url": data["html_url"],
                   "opened_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
            done.append(rec)
            new.append(rec)
            budget -= 1
            with open(OUT, "w", newline="") as f:  # rewritten after every PR, so a crash loses nothing
                w = csv.DictWriter(f, COLS, delimiter="\t", lineterminator="\n")
                w.writeheader()
                w.writerows(done)
            print(f"opened {data['html_url']}  {title}", flush=True)
            time.sleep(PR_GAP)  # MergeGrade fetches each PR at once; PRs seconds apart hit its rate limit
    left = len(rows) - len(opened) - len(new)
    print(f"opened {len(new)} today; {left} PRs left ({left // 2} pairs)")


if __name__ == "__main__":
    main()
