#!/usr/bin/env python3
"""M3 step 1: matched pairs of merged agent PRs and human PRs per repository.

For each repository, draws merged PRs opened by the repository's agent bot and merged human PRs
(2026-06-01..2026-11-30), keeps those that change 1-25 files MergeGrade scores (JS/TS/Python, tests and build output excluded),
drops human PRs that carry an AI co-author trailer or an AI-tool marker, and matches each agent
PR to the human PR with the closest number of changed code files (then closest changed lines).

    GITHUB_TOKEN=... python3 m3/scripts/pairs.py            # writes m3/pairs.tsv
    GITHUB_TOKEN=... python3 m3/scripts/pairs.py --fresh    # ignore the response cache

Resume: every GitHub response is cached under m3/.cache (not committed), so a run stopped by a
rate limit or an error picks up where it stopped when started again. Read-only: GET requests only.
"""
import argparse, hashlib, json, os, random, re, sys, time, urllib.error, urllib.parse, urllib.request

REPOS = {  # repository -> its agent bot (from candidates.tsv)
    "BerriAI/litellm": "devin-ai-integration",
    "PrefectHQ/prefect": "devin-ai-integration",
    "opensanctions/opensanctions": "claude",
    "mlflow/mlflow": "copilot-swe-agent",
    "mozilla-ai/otari": "claude",
    "kody-hq/kody": "devin-ai-integration",
    "hashintel/hash": "claude",
    "supabase/supabase": "claude",
    "microsoft/vscode": "copilot-swe-agent",
    "epam/ketcher": "copilot-swe-agent",
}
AGENT_BOTS = ["copilot-swe-agent", "devin-ai-integration", "claude"]
OTHER_BOTS = ["dependabot", "renovate", "github-actions", "pre-commit-ci", "mergify", "renovate-bot"]
SLICES = [("2026-06-01", "2026-06-30"), ("2026-07-01", "2026-07-31"), ("2026-08-01", "2026-08-31"),
          ("2026-09-01", "2026-09-30"), ("2026-10-01", "2026-10-31"), ("2026-11-01", "2026-11-30")]
PER_KIND = 10
MAX_CODE_FILES = 25
HUMAN_POOL = 200    # human PRs examined per repository, at most
AGENT_POOL = 100    # agent PRs examined per repository, at most
SEED = 20261206
# MergeGrade's isScoredPath (mergegrade-app src/scoring/language.ts): the files it grades.
CODE = re.compile(r"\.(ts|tsx|js|jsx|mjs|cjs|py)$")
EXCLUDED = re.compile(r"(^|/)(__tests__|tests?|e2e|dist|build|out|coverage|node_modules|vendor|migrations?|venv|site-packages|__pycache__)/|(^|/)\.[^/]+/|\.(test|spec|stories)\.[^/]+$|\.d\.ts$|\.min\.js$|(^|/)(test_[^/]*|[^/]*_test|conftest)\.py$")


def scored(path):
    return bool(CODE.search(path)) and not EXCLUDED.search(path)
AI_TRAILER = re.compile(r"^co-authored-by:.*(claude|anthropic|copilot|cursor|devin|codex|openai|chatgpt|gemini|aider|windsurf|codeium|\[bot\])", re.I | re.M)
AI_MARKER = re.compile(r"generated with \[?claude code|generated with cursor|devin run|codex task|copilot coding agent", re.I)
AI_BRANCH = re.compile(r"^(devin|copilot|claude|codex|cursor)[/-]", re.I)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # m3/
CACHE = os.path.join(HERE, ".cache")


def get(path, fresh=False, search=False):
    os.makedirs(CACHE, exist_ok=True)
    key = os.path.join(CACHE, hashlib.sha1(path.encode()).hexdigest() + ".json")
    if not fresh and os.path.exists(key):
        return json.load(open(key))
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "Accept": "application/vnd.github+json", "User-Agent": "mergegrade-m3"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                data = json.load(res)
                remaining = int(res.headers.get("x-ratelimit-remaining", "1"))
                reset = int(res.headers.get("x-ratelimit-reset", "0"))
            break
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                wait = max(int(e.headers.get("x-ratelimit-reset", "0")) - int(time.time()), 0) + 5
                wait = min(wait, 3700) if e.headers.get("x-ratelimit-remaining") == "0" else 60
                print(f"rate limited on {path[:80]}; waiting {wait}s", file=sys.stderr, flush=True)
                time.sleep(wait)
                continue
            if e.code >= 500:
                print(f"HTTP {e.code} on {path[:80]}; retrying", file=sys.stderr, flush=True)
                time.sleep(10 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            print(f"{e} on {path[:80]}; retrying", file=sys.stderr, flush=True)
            time.sleep(10 * (attempt + 1))
            continue
    else:
        raise RuntimeError(f"gave up on {path}")
    json.dump(data, open(key, "w"))
    if search:
        time.sleep(2.2)  # search: 30 requests a minute
    elif remaining < 50:
        time.sleep(max(reset - int(time.time()), 0) + 5)
    return data


def search(q, fresh):
    items = []
    for a, b in SLICES:
        qs = urllib.parse.urlencode({"q": f"{q} merged:{a}..{b}", "sort": "created", "order": "asc", "per_page": 100})
        items += get("/search/issues?" + qs, fresh, search=True)["items"]
    return items


def details(repo, number, fresh, with_commits):
    pr = get(f"/repos/{repo}/pulls/{number}", fresh)
    try:  # GitHub refuses the file list of some very large PRs (422, or 5xx until it gives up)
        files = [] if pr["changed_files"] > 300 else get(f"/repos/{repo}/pulls/{number}/files?per_page=100", fresh)
    except (urllib.error.HTTPError, RuntimeError) as e:
        print(f"{repo}#{number}: file list unavailable ({e}); treated as ineligible", file=sys.stderr, flush=True)
        files = []
    code = [f for f in files if scored(f["filename"])]
    row = {
        "repo": repo, "number": number, "author": pr["user"]["login"], "author_type": pr["user"]["type"],
        "merged_at": pr["merged_at"], "base_sha": pr["base"]["sha"], "head_sha": pr["head"]["sha"],
        "merge_sha": pr["merge_commit_sha"], "head_ref": pr["head"]["ref"], "files_changed": pr["changed_files"],
        "code_files": len(code), "additions": pr["additions"], "deletions": pr["deletions"],
        "url": pr["html_url"], "ai_marked": "",
    }
    if with_commits:
        reasons = []
        if AI_BRANCH.search(pr["head"]["ref"] or ""):
            reasons.append("branch")
        if AI_MARKER.search(pr.get("body") or ""):
            reasons.append("body")
        commits = get(f"/repos/{repo}/pulls/{number}/commits?per_page=100", fresh)
        if any(AI_TRAILER.search(c["commit"]["message"]) or AI_MARKER.search(c["commit"]["message"]) for c in commits):
            reasons.append("commit")
        row["ai_marked"] = ",".join(reasons)
    return row


def safe_details(repo, number, fresh, with_commits):
    """details(), or None for a PR GitHub will not serve (422 on some very large PRs, or 5xx
    until get() gives up); such a PR is skipped and counted as unavailable."""
    try:
        return details(repo, number, fresh, with_commits)
    except (urllib.error.HTTPError, RuntimeError) as e:
        print(f"{repo}#{number}: unavailable ({e}); skipped", file=sys.stderr, flush=True)
        return None


def eligible(row):
    return row["merged_at"] and 1 <= row["code_files"] <= MAX_CODE_FILES and row["files_changed"] <= 300


def match(agents, humans):
    """Each agent PR, fewest code files first, takes the unmatched human PR closest in code files,
    then in changed lines."""
    pairs, free = [], list(humans)
    for a in sorted(agents, key=lambda r: (r["code_files"], r["number"])):
        if not free:
            break
        size = a["additions"] + a["deletions"]
        h = min(free, key=lambda r: (abs(r["code_files"] - a["code_files"]), abs(r["additions"] + r["deletions"] - size), r["number"]))
        free.remove(h)
        pairs.append((a, h))
    return pairs


def run(fresh):
    rng = random.Random(SEED)
    out, counts = [], []
    for repo, bot in REPOS.items():
        pool = search(f"repo:{repo} is:pr is:merged author:app/{bot}", fresh)
        rng.shuffle(pool)
        agents = []
        for it in pool[:AGENT_POOL]:
            r = safe_details(repo, it["number"], fresh, with_commits=False)
            if r and eligible(r):
                agents.append(r)
            if len(agents) == PER_KIND:
                break
        excl = " ".join(f"-author:app/{b}" for b in AGENT_BOTS + OTHER_BOTS)
        pool = [it for it in search(f"repo:{repo} is:pr is:merged {excl}", fresh) if it["user"]["type"] == "User"]
        rng.shuffle(pool)
        humans, dropped = [], 0
        for it in pool[:HUMAN_POOL]:
            r = safe_details(repo, it["number"], fresh, with_commits=True)
            if r is None:
                continue
            if r["ai_marked"]:
                dropped += 1
                continue
            if eligible(r):
                humans.append(r)
            if len(humans) == 3 * PER_KIND:  # a wider pool than needed, to match on size
                break
        pairs = match(agents, humans)
        for i, (a, h) in enumerate(pairs, 1):
            mid = f"{repo.split('/')[1]}-{i:02d}"
            out.append({**a, "kind": "agent", "match_id": mid})
            out.append({**h, "kind": "human", "match_id": mid})
        counts.append((repo, bot, len(agents), len(humans), dropped, len(pairs)))
        print(f"{repo}: {len(agents)} agent, {len(humans)} human candidates ({dropped} AI-marked dropped), {len(pairs)} pairs", file=sys.stderr, flush=True)
    cols = ["match_id", "repo", "kind", "number", "author", "merged_at", "base_sha", "head_sha", "merge_sha",
            "files_changed", "code_files", "additions", "deletions", "url"]
    with open(os.path.join(HERE, "pairs.tsv"), "w") as f:
        f.write("\t".join(cols) + "\n")
        for r in out:
            f.write("\t".join(str(r[c]) for c in cols) + "\n")
    return counts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="ignore cached GitHub responses")
    args = ap.parse_args()
    for c in run(args.fresh):
        print("\t".join(map(str, c)))
