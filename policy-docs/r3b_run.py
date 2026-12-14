"""R3 B on the Mac mini: collect, screen, select, fetch and label discussion threads.

  python3 r3b_run.py search DATA_DIR   GitHub title search → r3b-candidates.csv, DATA_DIR/snippets.jsonl
  python3 r3b_run.py screen DATA_DIR   Claude Code screens title + snippet → r3b-screen.csv
  python3 r3b_run.py select DATA_DIR   one thread per repository, at most 80 → r3b-sample.csv, DATA_DIR/threads/*.txt
  python3 r3b_run.py label DATA_DIR    both labellers, one thread per call → r3b-labels-claude.csv, r3b-labels-aside.csv

Needs `gh` (signed in), `claude` and `aside`. Thread texts and snippets stay in DATA_DIR and are not committed.
Rules: PREREGISTRATION-R3B-R4B.md. Every step can be run again; finished work is kept.
"""
import csv
import json
import random
import re
import subprocess
import sys
import time
from pathlib import Path

from r2_classify import ask

HERE = Path(__file__).resolve().parent
SEED = 20261214
SINCE = "2025-01-01"
PHRASES = ("AI slop", "AI-generated", "AI generated", "LLM-generated", "LLM generated", "AI contributions", "AI contribution",
           "AI-assisted", "AI assisted", "vibe coded", "vibe-coded", "generative AI", "AI PRs", "AI pull requests")
ALREADY_READ = {"sunpy/sunpy", "point72/csp", "bytewax/bytewax", "jorio/gitfourchette"}
MIN_STARS, MAX_THREADS, SCREEN_BATCH = 500, 80, 20
THREAD_CHARS, TAIL_CHARS = 40_000, 10_000
LABELS = ("concluded", "document", "agent_file", "automation", "ban", "manual")
CANDIDATE_FIELDS = ["id", "kind", "repo", "number", "url", "title", "created", "comments", "stars", "state", "phrase"]
DISCUSSION_QUERY = """query($q: String!, $after: String) { search(query: $q, type: DISCUSSION, first: 50, after: $after) {
  discussionCount pageInfo { hasNextPage endCursor }
  nodes { ... on Discussion { number title url createdAt body closed comments { totalCount }
    repository { nameWithOwner stargazerCount isArchived isFork isPrivate } } } } }"""
THREAD_QUERY = """query($owner: String!, $name: String!, $number: Int!) { repository(owner: $owner, name: $name) {
  discussion(number: $number) { title body closed stateReason author { login }
    comments(first: 100) { nodes { author { login } body replies(first: 30) { nodes { author { login } body } } } } } } }"""


def gh(*args):
    """One `gh api` call; a failed call is tried twice more after a pause (rate limits)."""
    for attempt in range(3):
        done = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=120, check=False)
        if done.returncode == 0:
            return json.loads(done.stdout)
        if attempt < 2 and re.search(r"rate limit|secondary|timeout|50\d", done.stderr, re.I):
            time.sleep(60)
            continue
        break
    raise RuntimeError(f"gh api {' '.join(args[:3])}: {done.stderr[:200]}")


def title_has(title, phrase):
    return phrase.lower() in title.lower()


def search_issues(phrase, totals):
    seen = 0
    for page in range(1, 11):
        found = gh("-X", "GET", "search/issues", "-f", f'q="{phrase}" in:title is:issue comments:>0 created:>={SINCE}',
                   "-f", "per_page=100", "-f", f"page={page}")
        totals[("issue", phrase)] = found.get("total_count", 0)
        time.sleep(2.2)
        for item in found.get("items", []):
            yield {"kind": "issue", "repo": item["repository_url"].split("/repos/")[1], "number": item["number"],
                   "url": item["html_url"], "title": item["title"], "created": item["created_at"][:10],
                   "comments": item["comments"], "state": item["state"], "body": item.get("body") or ""}
        # A page can hold fewer than 100 items before the end (incomplete results), so stop only
        # on an empty page or once every result the search can return (at most 1,000) is read.
        seen += len(found.get("items", []))
        if not found.get("items") or seen >= min(found.get("total_count", 0), 1000):
            return


def search_discussions(phrase, totals):
    after = None
    for _ in range(20):
        args = ["graphql", "-f", f"query={DISCUSSION_QUERY}", "-f", f'q="{phrase}" in:title created:>={SINCE}']
        found = gh(*args, *(["-f", f"after={after}"] if after else []))["data"]["search"]
        totals[("discussion", phrase)] = found.get("discussionCount", 0)
        time.sleep(2.2)
        for node in found["nodes"]:
            if not node:
                continue
            repo = node["repository"]
            yield {"kind": "discussion", "repo": repo["nameWithOwner"], "number": node["number"], "url": node["url"],
                   "title": node["title"], "created": node["createdAt"][:10], "comments": node["comments"]["totalCount"],
                   "state": "closed" if node["closed"] else "open", "body": node.get("body") or "",
                   "stars": repo["stargazerCount"], "skip": repo["isArchived"] or repo["isFork"] or repo["isPrivate"]}
        if not found["pageInfo"]["hasNextPage"]:
            return
        after = found["pageInfo"]["endCursor"]


def repo_facts(repo, cache):
    if repo not in cache:
        try:
            info = gh(f"repos/{repo}")
            cache[repo] = (info["stargazers_count"], info["archived"] or info["fork"] or info["private"])
        except RuntimeError:
            cache[repo] = (0, True)
    return cache[repo]


def search(data_dir):
    seen, rows, cache, totals, fetched = set(), [], {}, {}, {}
    snippets = (data_dir / "snippets.jsonl").open("w")
    for phrase in PHRASES:
        for item in [*search_issues(phrase, totals), *search_discussions(phrase, totals)]:
            fetched[(item["kind"], phrase)] = fetched.get((item["kind"], phrase), 0) + 1
            key = (item["kind"], item["repo"].lower(), item["number"])
            if (key in seen or not title_has(item["title"], phrase) or item["repo"].lower() in ALREADY_READ
                    or int(item["comments"]) == 0):
                continue
            seen.add(key)
            stars, skip = (item["stars"], item["skip"]) if "stars" in item else repo_facts(item["repo"], cache)
            if skip or stars < MIN_STARS:
                continue
            item_id = f"t{len(rows) + 1:04d}"
            rows.append({**{k: item[k] for k in CANDIDATE_FIELDS if k in item}, "id": item_id, "stars": stars, "phrase": phrase})
            snippets.write(json.dumps({"id": item_id, "title": item["title"], "body": item["body"][:1500]}) + "\n")
        print(phrase, len(rows), flush=True)
    snippets.close()
    write_csv("r3b-candidates.csv", CANDIDATE_FIELDS, rows)
    write_csv("r3b-search-log.csv", ["kind", "phrase", "total", "fetched"],
              [{"kind": kind, "phrase": phrase, "total": total, "fetched": fetched.get((kind, phrase), 0)}
               for (kind, phrase), total in sorted(totals.items())])


def write_csv(name, fields, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(name):
    path = HERE / name
    return list(csv.DictReader(path.open())) if path.exists() else []


def parse_screen(reply, count):
    found = {}
    for line in reply.splitlines():
        match = re.match(r"^\W*(\d+)\W+(not relevant|relevant)\b", line.strip().replace("*", "").replace("`", ""), re.I)
        if match and 1 <= int(match.group(1)) <= count and int(match.group(1)) not in found:
            found[int(match.group(1))] = "no" if match.group(2).lower().startswith("not") else "yes"
    return found


def screen(data_dir):
    snippets = [json.loads(line) for line in (data_dir / "snippets.jsonl").open()]
    done = {row["id"]: row for row in read_csv("r3b-screen.csv")}
    instructions = (HERE / "r3b-screen-prompt.md").read_text().strip()
    todo = [s for s in snippets if s["id"] not in done]
    for start in range(0, len(todo), SCREEN_BATCH):
        batch = todo[start:start + SCREEN_BATCH]
        items = "\n\n".join(f"<item number=\"{n}\">\nTitle: {s['title']}\n{' '.join(s['body'].split())}\n</item>"
                            for n, s in enumerate(batch, 1))
        try:
            reply, cost = ask(instructions + "\n\n" + items)
        except (RuntimeError, subprocess.TimeoutExpired, ValueError) as error:
            print("screen batch failed:", str(error)[:200], flush=True)
            continue
        found = parse_screen(reply, len(batch))
        for n, s in enumerate(batch, 1):
            done[s["id"]] = {"id": s["id"], "relevant": found.get(n, "unparsed"), "cost": round(cost / len(batch), 5)}
        write_csv("r3b-screen.csv", ["id", "relevant", "cost"], [done[k] for k in sorted(done)])
        print(len(done), "of", len(snippets), "screened", flush=True)


def issue_thread(repo, number):
    issue = gh(f"repos/{repo}/issues/{number}")
    comments = []
    for page in range(1, 6):
        chunk = gh("-X", "GET", f"repos/{repo}/issues/{number}/comments", "-f", "per_page=100", "-f", f"page={page}")
        comments += chunk
        if len(chunk) < 100:
            break
    references = []
    for event in gh("-X", "GET", f"repos/{repo}/issues/{number}/timeline", "-f", "per_page=100"):
        source = (event.get("source") or {}).get("issue") or {}
        if event.get("event") == "cross-referenced" and source.get("pull_request"):
            merged = "merged" if source["pull_request"].get("merged_at") else source.get("state", "")
            references.append(f"- {source.get('title', '')} ({merged})")
    posts = [((issue.get("user") or {}).get("login", ""), issue.get("body") or "")]
    posts += [((c.get("user") or {}).get("login", ""), c.get("body") or "") for c in comments]
    state = f"{issue['state']} ({issue.get('state_reason') or 'no reason given'})"
    return issue["title"], state, posts, references


def discussion_thread(repo, number):
    owner, name = repo.split("/")
    found = gh("graphql", "-f", f"query={THREAD_QUERY}", "-f", f"owner={owner}", "-f", f"name={name}",
               "-F", f"number={number}")["data"]["repository"]["discussion"]
    posts = [((found.get("author") or {}).get("login", ""), found.get("body") or "")]
    for comment in found["comments"]["nodes"]:
        posts.append(((comment.get("author") or {}).get("login", ""), comment.get("body") or ""))
        posts += [((r.get("author") or {}).get("login", ""), r.get("body") or "") for r in comment["replies"]["nodes"]]
    state = f"{'closed' if found['closed'] else 'open'} ({found.get('stateReason') or 'no reason given'})"
    return found["title"], state, posts, []


def thread_text(kind, title, state, posts, references):
    body = "\n\n".join(f"[{'first post' if n == 0 else 'comment ' + str(n)} by {login or 'unknown'}]\n{text.strip()}"
                       for n, (login, text) in enumerate(posts))
    if len(body) > THREAD_CHARS:
        body = body[:THREAD_CHARS - TAIL_CHARS] + "\n\n[... middle of the thread left out ...]\n\n" + body[-TAIL_CHARS:]
    listed = "\n".join(references) if references else "none"
    return f"Kind: {kind}\nTitle: {title}\nState: {state}\nPull requests that reference this thread:\n{listed}\n\n{body}\n"


def second_person(posts):
    author = posts[0][0]
    return any(login and login != author for login, _ in posts[1:])


def select(data_dir):
    relevant = {row["id"] for row in read_csv("r3b-screen.csv") if row["relevant"] == "yes"}
    candidates = sorted((c for c in read_csv("r3b-candidates.csv") if c["id"] in relevant),
                        key=lambda c: (c["repo"].lower(), -int(c["comments"]), c["created"], c["id"]))
    (data_dir / "threads").mkdir(exist_ok=True)
    chosen, taken = [], set()
    for candidate in candidates:
        repo = candidate["repo"].lower()
        if repo in taken or int(candidate["comments"]) == 0:
            continue
        try:
            fetch = issue_thread if candidate["kind"] == "issue" else discussion_thread
            title, state, posts, references = fetch(candidate["repo"], int(candidate["number"]))
        except (RuntimeError, KeyError, TypeError) as error:
            print("fetch failed:", candidate["url"], str(error)[:120], flush=True)
            continue
        if not second_person(posts):
            continue
        taken.add(repo)
        (data_dir / "threads" / f"{candidate['id']}.txt").write_text(thread_text(candidate["kind"], title, state, posts, references))
        chosen.append(candidate)
    eligible = len(chosen)
    if eligible > MAX_THREADS:
        chosen = sorted(random.Random(SEED).sample(sorted(chosen, key=lambda c: c["id"]), MAX_THREADS), key=lambda c: c["id"])
    write_csv("r3b-sample.csv", CANDIDATE_FIELDS, chosen)
    print(eligible, "eligible threads;", len(chosen), "in the sample")


def parse_labels(reply):
    start, end = reply.find("{"), reply.rfind("}")
    try:
        answer = json.loads(reply[start:end + 1])
    except ValueError:
        return None
    if not isinstance(answer, dict) or any(str(answer.get(k, "")).lower() not in ("yes", "no") for k in LABELS):
        return None
    return {**{k: str(answer[k]).lower() for k in LABELS}, "evidence": " ".join(str(answer.get("evidence", "")).split())[:200]}


def ask_aside(prompt, item_id):
    done = subprocess.run(["aside", "exec", "--agent", "claude-code", "--title", f"R3 B thread {item_id}", "--timeout", "30m", prompt],
                          capture_output=True, text=True, timeout=2400, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"aside exited {done.returncode}: {done.stderr[:200]}")
    return done.stdout, 0.0


def label_with(name, call, data_dir):
    fields = ["id", *LABELS, "evidence", "status"]
    done = {row["id"]: row for row in read_csv(f"r3b-labels-{name}.csv") if row["status"] == "ok"}
    instructions = (HERE / "r3b-prompt.md").read_text().strip()
    for item in read_csv("r3b-sample.csv"):
        if item["id"] in done:
            continue
        text = (data_dir / "threads" / f"{item['id']}.txt").read_text().replace("</thread>", "< /thread>")
        prompt = f"{instructions}\n\n<thread>\n{text}</thread>\n"
        parsed = None
        for _ in range(2):  # asked once more when the answer does not parse
            try:
                parsed = parse_labels(call(prompt, item["id"])[0])
            except (RuntimeError, subprocess.TimeoutExpired, ValueError) as error:
                print(name, item["id"], "failed:", str(error)[:160], flush=True)
            if parsed:
                break
        done[item["id"]] = {"id": item["id"], **(parsed or dict.fromkeys([*LABELS, "evidence"], "")), "status": "ok" if parsed else "failed"}
        write_csv(f"r3b-labels-{name}.csv", fields, [done[k] for k in sorted(done)])
        print(name, len(done), flush=True)


def label(data_dir):
    label_with("claude", lambda prompt, _: ask(prompt), data_dir)
    label_with("aside", ask_aside, data_dir)


def main():
    steps = {"search": search, "screen": screen, "select": select, "label": label}
    if len(sys.argv) != 3 or sys.argv[1] not in steps:
        raise SystemExit(__doc__)
    data_dir = Path(sys.argv[2]).expanduser()
    data_dir.mkdir(parents=True, exist_ok=True)
    steps[sys.argv[1]](data_dir)


if __name__ == "__main__":
    main()
