"""S3 stage 1, the sample and the screen (PREREGISTRATION-S3.md, "The sample" and "The screen").

  python3 s3_sample.py <slop1-agent-candidates.csv> <folder with slop1-sample.csv, slop2-sample.csv> <work folder>

Writes s3-screen.csv (every PR screened, with the first rule it failed or `kept`) and s3-sample.csv
(the 600 PRs with their role). Resumable: every screened PR is journalled in the work folder, outside
the repository. Nothing of a PR but its ids and the rule is kept. GitHub is only read.

Where the text leaves a choice: each group's shuffle has its own random.Random(20261217); the key
of a repository's two shuffles ends in 1 (merged) or 0 (closed); a repository's merged PRs are
screened first, and its closed ones are not looked at when the merged ones do not reach 2. A
removed file is not a file the analyzer scores.
"""
import csv
import hashlib
import json
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261217
LIST_SHA = "74d66bec1b2d458f"
REPOS = {"js": 90, "py": 60}
NEED, TRIES = 2, 6
MAX_FILES, MAX_COMMITS = 25, 250
QUICK_SECONDS = 3600
ORGS = {"mergegrade", "anthropics"}
DUPLICATE = re.compile(r"duplicate|supersed|replaced by|in favou?r of|closing in favou?r", re.I)
API = "https://api.github.com"
PATHS = HERE.parents[1] / "analyzer-deploy" / "src" / "paths.mjs"
SCREEN = ["repo", "group", "pr", "merged", "agent", "order", "result"]
SAMPLE = ["repo", "group", "pr", "merged", "agent", "role"]
GONE = (404, 410, 451)


class Missing(Exception):
    pass


class GitHub:
    def __init__(self):
        self.token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
        self.calls = 0

    def get(self, path):
        request = urllib.request.Request(path if path.startswith(API) else API + path, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json", "User-Agent": "s3-sample"})
        for attempt in range(8):
            self.calls += 1
            try:
                with urllib.request.urlopen(request, timeout=60) as res:
                    return json.load(res), res.headers.get("Link") or ""
            except urllib.error.HTTPError as err:
                body = err.read().decode("utf8", "replace")
                if err.code in GONE:
                    raise Missing(err.code)
                if err.code in (403, 429):
                    if "rate limit" in body.lower() or err.headers.get("X-RateLimit-Remaining") == "0" or err.headers.get("Retry-After"):
                        wait = int(err.headers.get("Retry-After") or 0) or max(60, int(err.headers.get("X-RateLimit-Reset") or 0) - time.time() + 5)
                        print(f"waiting {wait:.0f} s for GitHub's limit", flush=True)
                        time.sleep(wait)
                        continue
                    raise Missing(err.code)
                if err.code < 500:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError):
                pass
            time.sleep(5 * 2 ** min(attempt, 5))
        raise RuntimeError("GitHub did not answer")

    def pages(self, path):
        path += ("&" if "?" in path else "?") + "per_page=100"
        out = []
        while path:
            page, link = self.get(path)
            out += page
            following = re.search(r'<([^>]+)>; rel="next"', link)
            path = following.group(1) if following else None
        return out


def scored(names):
    """The names the pinned analyzer measures (its own path rule)."""
    code = f"import {{ isSource }} from {json.dumps(PATHS.as_uri())}; import {{ readFileSync }} from 'node:fs'; console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).filter(isSource)));"
    return json.loads(subprocess.run(["node", "--input-type=module", "-e", code], input=json.dumps(names), capture_output=True, text=True, check=True).stdout)


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def is_bot(user):
    return bool(user) and (user.get("type") == "Bot" or user.get("login", "").endswith("[bot]"))


def closed_rule(gh, repo, number, pull):
    """Rules 2 to 5, for a closed-unmerged PR."""
    if (when(pull["closed_at"]) - when(pull["created_at"])).total_seconds() < QUICK_SECONDS:
        return "quick_close"
    issue = gh.get(f"/repos/{repo}/issues/{number}")[0]
    if is_bot(issue.get("closed_by")):
        return "bot_close"
    texts = [pull["title"], pull["body"]]
    if not any(DUPLICATE.search(t or "") for t in texts):
        texts = [c["body"] for c in gh.pages(f"/repos/{repo}/issues/{number}/comments")]
    if any(DUPLICATE.search(t or "") for t in texts):
        return "duplicate"
    branch = urllib.parse.quote(pull["base"]["repo"]["default_branch"], safe="")
    try:
        compared = gh.get(f"/repos/{repo}/compare/{branch}...{pull['head']['sha']}?per_page=1&page=2")[0]
        if compared["status"] in ("behind", "identical"):
            return "landed"
    except Missing:
        pass  # the commit has no common history with the default branch: it is not in it
    return None


def screen(gh, repo, number, merged):
    try:
        pull = gh.get(f"/repos/{repo}/pulls/{number}")[0]
        if pull["state"] != "closed" or bool(pull["merged_at"]) != (merged == "1"):
            return "gone"
        if merged == "0":
            rule = closed_rule(gh, repo, number, pull)
            if rule:
                return rule
        if pull["commits"] > MAX_COMMITS:
            return "files"
        names = [f["filename"] for f in gh.pages(f"/repos/{repo}/pulls/{number}/files") if f["status"] != "removed"]
        return "kept" if 1 <= len(scored(names)) <= MAX_FILES else "files"
    except Missing:
        return "gone"


def candidates(listing, slop):
    data = Path(listing).read_bytes()
    if not hashlib.sha256(data).hexdigest().startswith(LIST_SHA):
        raise SystemExit("the candidate list is not the preregistered one")
    seen = {row["repo"] for name in ("slop1-sample.csv", "slop2-sample.csv") for row in csv.DictReader((Path(slop) / name).open())}
    repos = {}
    for row in csv.DictReader(data.decode().splitlines()):
        entry = repos.setdefault(row["repo"], {"group": row["group"], "1": {}, "0": {}})
        entry[row["merged"]][int(row["pr"])] = row["agent"]
    return {repo: e for repo, e in repos.items() if repo not in seen and repo.split("/")[0].lower() not in ORGS and min(len(e["1"]), len(e["0"])) >= NEED}


def shuffled(items, seed):
    items = sorted(items)
    random.Random(seed).shuffle(items)
    return items


def walk(gh, pool, group, journal, log):
    """The repositories that qualify, in order, as {repo: [(pr, merged), ...]}."""
    found = {}
    for repo in shuffled([r for r in pool if pool[r]["group"] == group], SEED):
        if len(found) == REPOS[group]:
            break
        kept = []
        for merged in ("1", "0"):
            good = 0
            for order, number in enumerate(shuffled(pool[repo][merged], f"{SEED}:{repo}:{merged}")[:TRIES], 1):
                key = f"{repo}#{number}"
                if key not in journal:
                    result = screen(gh, repo, number, merged)
                    journal[key] = {"repo": repo, "group": group, "pr": number, "merged": merged, "agent": pool[repo][merged][number], "order": order, "result": result}
                    log.write(json.dumps(journal[key]) + "\n")
                    log.flush()
                if journal[key]["result"] == "kept":
                    good += 1
                    kept.append((number, merged))
                if good == NEED:
                    break
            if good < NEED:
                break
        else:
            found[repo] = kept
            print(group, len(found), repo, f"({gh.calls} calls)", flush=True)
    return found


def write(name, columns, rows):
    with (HERE / name).open("w", newline="") as f:
        out = csv.DictWriter(f, columns, lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main():
    listing, slop, work = sys.argv[1:4]
    path = Path(work) / "s3-screen.jsonl"
    journal = {f"{r['repo']}#{r['pr']}": r for r in map(json.loads, path.read_text().splitlines())} if path.exists() else {}
    pool, gh, sample = candidates(listing, slop), GitHub(), []
    print({g: sum(e["group"] == g for e in pool.values()) for g in REPOS}, "repositories can be drawn", flush=True)
    with path.open("a") as log:
        for group in REPOS:
            found = walk(gh, pool, group, journal, log)
            for index, (repo, kept) in enumerate(found.items()):
                role = "dev" if index < REPOS[group] // 3 else "test"
                sample += [{"repo": repo, "group": group, "pr": n, "merged": m, "agent": pool[repo][m][n], "role": role} for n, m in kept]
    write("s3-screen.csv", SCREEN, journal.values())
    write("s3-sample.csv", SAMPLE, sample)
    print("done", len(sample), "PRs", flush=True)


if __name__ == "__main__":
    main()
