"""Count new reuse-task sources (dedup/TASKSOURCE-PLAN.md): R, review comments pointing to an existing function, and
M, merged PRs newly calling a short existing function. No model calls.

  python -E -s tasksource.py STATE_DIR WORK_DIR OUT_PREFIX [--hours H]

GitHub REST API with the gh CLI's token (sent only to api.github.com), paced under the core rate limit. Base commits
are fetched at depth 1 into WORK_DIR only for PRs that pass the API-side checks, and deleted after each repository.
State (per repository, resumable) and comment-level working data stay in STATE_DIR outside git; OUT_PREFIX-*.csv get
only repository, PR number, comment id, X's name, file paths and counts.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from slopc_functions import extract, family  # noqa: E402

SINCE, UNTIL = "2025-07-01", "2026-12-15T23:59:59Z"
N_REPOS = 300
M_EVERY = 6
M_PRS = 40
M_MIN, M_MAX = 10, 400
M_BODY = 20
MIN_FREE_GB = 4.0
API = "https://api.github.com"

FILTER = re.compile(
    r"already (have|exists?|exist|implemented)|use (the )?existing|there('s| is) (a|an) (existing )?(helper|util|function|method)"
    r"|reuse|duplicate(s|d)? (of|the|existing)|we have .{0,40}(helper|util|function|method)|instead of (re)?implementing", re.I)
TEST = re.compile(r"(^|/)(__tests__|tests?|e2e|spec|__mocks__|fixtures?)/|\.(test|spec|stories)\.[^/]+$|(^|/)(test_[^/]*|[^/]*_test|conftest)\.py$", re.I)
IDENT = r"[A-Za-z_$][\w$]*"
_CALL = re.compile(rf"(?<![\w$])({IDENT})\s*\(")
_TICK = re.compile(r"`([^`\n]{1,80})`")
_NOT_CALLS = set("if for while switch catch function return typeof super elif and or not in print assert with except lambda "
                 "yield await new def class sizeof constructor async".split())


def is_bot(user):
    login = (user or {}).get("login", "")
    return (user or {}).get("type") == "Bot" or login.endswith("[bot]") or login.endswith("-bot")


class GH:
    def __init__(self, log):
        self.token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()
        self.calls = 0
        self.log = log

    def get(self, path, accept="application/vnd.github+json"):
        url = path if path.startswith("http") else f"{API}/{path}"
        if not url.startswith(API + "/"):
            raise ValueError("non-GitHub URL")
        for attempt in range(8):
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.token}", "Accept": accept,
                                                      "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "slop-checks"})
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    self.calls += 1
                    remaining = int(resp.headers.get("X-RateLimit-Remaining", "1000"))
                    reset = int(resp.headers.get("X-RateLimit-Reset", "0"))
                    body = json.loads(resp.read().decode("utf8"))
                    if remaining < (5 if resp.headers.get("X-RateLimit-Resource") == "search" else 50):
                        wait = max(reset - time.time(), 0) + 5
                        self.log(f"rate limit: {remaining} left, pausing {int(wait)}s")
                        time.sleep(wait)
                    return body
            except urllib.error.HTTPError as e:
                self.calls += 1
                if e.code in (403, 429):
                    reset = int(e.headers.get("X-RateLimit-Reset", "0") or 0)
                    retry = int(e.headers.get("Retry-After", "0") or 0)
                    wait = max(retry, reset - time.time(), 60) + 5
                    self.log(f"HTTP {e.code} on {path[:80]}, pausing {int(wait)}s")
                    time.sleep(min(wait, 3700))
                    continue
                if e.code in (404, 410, 422, 451):
                    return None
                time.sleep(5 * (attempt + 1))
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(5 * (attempt + 1))
        raise RuntimeError(f"GET failed: {path[:100]}")

    def search_repos(self, q, pages):
        out = []
        for page in range(1, pages + 1):
            got = self.get(f"search/repositories?q={urllib.parse.quote(q)}&sort=stars&order=desc&per_page=100&page={page}")
            items = (got or {}).get("items", [])
            out += items
            time.sleep(2.5)  # search API: 30 a minute
            if len(items) < 100:
                break
        return out


# ---------------------------------------------------------------- git (base commits only)

def git(d, *args, check=True):
    return subprocess.run(["git", *args], cwd=d, capture_output=True, check=check).stdout.decode("utf8", "replace")


def free_gb(path):
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize / 1e9


class Repo:
    def __init__(self, work, full):
        self.full = full
        self.d = os.path.join(work, full.replace("/", "__"))
        self.have = set()
        self.ready = False

    def fetch(self, sha):
        if sha in self.have:
            return True
        if free_gb(os.path.dirname(self.d)) < MIN_FREE_GB:
            raise SystemExit(f"disk guard: {free_gb(os.path.dirname(self.d)):.1f} GB free")
        if not self.ready:
            shutil.rmtree(self.d, ignore_errors=True)
            os.makedirs(self.d)
            git(self.d, "init", "-q")
            git(self.d, "remote", "add", "origin", f"https://github.com/{self.full}.git")
            self.ready = True
        r = subprocess.run(["git", "fetch", "-q", "--depth", "1", "--no-tags", "origin", sha], cwd=self.d, capture_output=True,
                           timeout=1800)
        if r.returncode:
            return False
        self.have.add(sha)
        return True

    def show(self, sha, path):
        r = subprocess.run(["git", "show", f"{sha}:{path}"], cwd=self.d, capture_output=True)
        return r.stdout.decode("utf8", "replace") if r.returncode == 0 else None

    def definitions(self, sha, name, exclude):
        """Functions or methods called `name` at `sha`, in source files not in `exclude`: [(path, body_lines)]."""
        r = subprocess.run(["git", "grep", "-l", "-w", "-F", "-e", name, sha, "--"], cwd=self.d, capture_output=True)
        out = []
        for line in r.stdout.decode("utf8", "replace").split("\n"):
            if not line:
                continue
            path = line.split(":", 1)[1]
            if path in exclude or family(path) is None:
                continue
            text = self.show(sha, path)
            if text is None or len(text) > 512 * 1024:
                continue
            try:
                fns = extract(path, text)
            except Exception:  # unparsable file: no definitions from it
                continue
            out += [(path, f["end"] - f["start"]) for f in fns if f["name"] == name]
        return out

    def close(self):
        shutil.rmtree(self.d, ignore_errors=True)
        self.have, self.ready = set(), False


# ---------------------------------------------------------------- PR helpers

def added_lines(patch):
    return [l[1:] for l in (patch or "").split("\n") if l.startswith("+") and not l.startswith("+++")]


def pr_files(gh, full, n):
    files = []
    for page in range(1, 31):
        got = gh.get(f"repos/{full}/pulls/{n}/files?per_page=100&page={page}") or []
        files += got
        if len(got) < 100:
            break
    return files


def call_lines(lines, name):
    pat = re.compile(rf"(?<![\w$]){re.escape(name)}\s*\(")
    deff = re.compile(rf"\b(def|function|class)\s+{re.escape(name)}\b|^\s*(async\s+)?{re.escape(name)}\s*\([^)]*\)\s*[:{{]")
    return [l for l in lines if pat.search(l) and not deff.search(l)]


def names_in(body):
    out = []
    for t in _TICK.findall(body or ""):
        t = t.strip().rstrip(";")
        t = re.sub(r"\(.*\)$", "", t)
        if re.fullmatch(rf"{IDENT}(\.{IDENT})*", t):
            out.append(t.split(".")[-1])
    out += [n for n in _CALL.findall(body or "") if n not in _NOT_CALLS]
    seen = []
    for n in out:
        if n not in seen and len(n) > 1:
            seen.append(n)
    return seen


# ---------------------------------------------------------------- source R

R_MAX_COMMENTS = 2000  # Amendment 1: newest 2,000 review comments per repository
R_NEAR = 30
R_MIN_NAME = 5
GENERIC = set("get set add send copy text count counts entries toString realpath run call apply update render init main "
              "parse load save open close read write value values keys items push pop map filter find join split format "
              "print log".split())
NOT_SOURCE = re.compile(r"(^|/)(docs?|documentation|dist|build|out|generated|__generated__|vendor|node_modules)/"
                        r"|\.(min\.js|d\.ts)$|(^|/)\.[^/]+/", re.I)
R_RULES = ["no_identifier", "not_merged", "comment_file_not_source", "generic_or_short_name", "file_not_in_pr",
           "no_call_within_30_lines", "no_source_definition_at_base", "pr_already_confirmed"]


def source_file(path):
    return bool(path) and family(path) is not None and not TEST.search(path) and not NOT_SOURCE.search(path)


def added_with_numbers(patch):
    """(new line number, text) of added lines in a unified diff."""
    out, new = [], None
    for l in (patch or "").split("\n"):
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", l)
        if m:
            new = int(m.group(1))
            continue
        if new is None:
            continue
        if l.startswith("+") and not l.startswith("+++"):
            out.append((new, l[1:]))
            new += 1
        elif l.startswith("-"):
            continue
        else:
            new += 1
    return out


def source_r(gh, full, repo, state, log):
    comments = matches = 0
    confirmed = []
    excluded = {k: 0 for k in R_RULES}
    done_prs = set()
    pr_cache = {}
    for page in range(1, R_MAX_COMMENTS // 100 + 2):
        got = gh.get(f"repos/{full}/pulls/comments?sort=created&direction=desc&per_page=100&page={page}")
        if not got:
            break
        stop = False
        for c in got:
            created = c.get("created_at", "")
            if created > UNTIL:
                continue
            if created < SINCE or comments >= R_MAX_COMMENTS:
                stop = True
                break
            comments += 1
            if is_bot(c.get("user")) or not FILTER.search(c.get("body") or ""):
                continue
            matches += 1
            m = re.search(r"/pulls/(\d+)$", c.get("pull_request_url", ""))
            if not m:
                continue
            n = int(m.group(1))
            state["r_matches"].append({"pr": n, "id": c["id"], "path": c.get("path")})

            def drop(rule):
                excluded[rule] += 1

            if n in done_prs:
                drop("pr_already_confirmed")
                continue
            names = names_in(c.get("body"))
            if not names:
                drop("no_identifier")
                continue
            if n not in pr_cache:
                pr = gh.get(f"repos/{full}/pulls/{n}")
                pr_cache[n] = (pr["base"]["sha"], pr.get("merge_commit_sha"), pr_files(gh, full, n)) \
                    if pr and pr.get("merged_at") else None
            info = pr_cache[n]
            if info is None:
                drop("not_merged")
                continue
            path = c.get("path")
            if not source_file(path):
                drop("comment_file_not_source")
                continue
            names = [x for x in names if len(x) >= R_MIN_NAME and x not in GENERIC]
            if not names:
                drop("generic_or_short_name")
                continue
            base, merge, files = info
            changed = {f["filename"] for f in files} | {f.get("previous_filename") for f in files if f.get("previous_filename")}
            f = next((f for f in files if f["filename"] == path), None)
            if f is None:
                drop("file_not_in_pr")
                continue
            lines = added_with_numbers(f.get("patch"))
            if not f.get("patch") and merge and repo.fetch(base) and repo.fetch(merge):
                lines = added_with_numbers(git(repo.d, "diff", "--no-color", "-U0", base, merge, "--", path, check=False))
            at = c.get("line") or c.get("original_line")
            near = [t for no, t in lines if at is None or abs(no - at) <= R_NEAR]
            hit = None
            for name in names:
                if call_lines(near, name):
                    hit = name if hit is None else hit
                    if not repo.fetch(base):
                        break
                    defs = [(p, b) for p, b in repo.definitions(base, name, changed) if source_file(p)]
                    if defs:
                        p, b = min(defs, key=lambda x: x[1])
                        confirmed.append({"repo": full, "pr": n, "comment_id": c["id"], "x": name, "path": path,
                                          "x_def_path": p, "x_body_lines": b})
                        done_prs.add(n)
                        log(f"  R confirmed {full}#{n} {name}")
                        break
            else:
                drop("no_call_within_30_lines" if hit is None else "no_source_definition_at_base")
        if stop or len(got) < 100:
            break
    return comments, matches, confirmed, excluded


# ---------------------------------------------------------------- source M

def source_m(gh, full, repo, log):
    """Amendment 1: merged PRs from the search API, at most 3 result pages or 40 checked PRs per repository."""
    checked, candidates = 0, []
    for page in range(1, 4):
        q = urllib.parse.quote(f"repo:{full} is:pr is:merged merged:>=2026-01-01")
        got = gh.get(f"search/issues?q={q}&sort=created&order=desc&per_page=100&page={page}") or {}
        time.sleep(2.2)  # search API: 30 a minute
        items = got.get("items", [])
        for it in items:
            if checked >= M_PRS:
                break
            if is_bot(it.get("user")):
                continue
            pr = gh.get(f"repos/{full}/pulls/{it['number']}")
            if not pr or not (pr.get("merged_at") or "").startswith("2026"):
                continue
            files = pr_files(gh, full, pr["number"])
            code = [f for f in files if family(f["filename"]) and not TEST.search(f["filename"])]
            added = sum(len(added_lines(f.get("patch"))) for f in code)
            if not (M_MIN <= added <= M_MAX) or any(f.get("patch") is None and f.get("additions") for f in code):
                continue
            checked += 1
            changed = {f["filename"] for f in files} | {f.get("previous_filename") for f in files if f.get("previous_filename")}
            defined_here = set()
            calls = []  # (name, file, member)
            for f in code:
                lines = added_lines(f.get("patch"))
                for l in lines:
                    defined_here |= set(re.findall(rf"\b(?:def|function|class)\s+({IDENT})", l))
                    for mm in _CALL.finditer(l):
                        nm = mm.group(1)
                        if nm in _NOT_CALLS or len(nm) < 2:
                            continue
                        member = mm.start() > 0 and l[:mm.start()].rstrip().endswith(".")
                        calls.append((nm, f["filename"], f.get("status"), member))
            base = pr["base"]["sha"]
            best = None
            seen = set()
            for nm, fpath, status, member in calls:
                if nm in defined_here or (nm, fpath) in seen:
                    continue
                seen.add((nm, fpath))
                if not repo.fetch(base):
                    break
                defs = [(p, b) for p, b in repo.definitions(base, nm, changed) if b <= M_BODY]
                if not defs:
                    continue
                if status != "added":
                    old = repo.show(base, fpath)
                    if old and re.search(rf"(?<![\w$]){re.escape(nm)}\s*\(", old):
                        continue
                p, b = min(defs, key=lambda x: x[1])
                if best is None or b < best["x_body_lines"]:
                    best = {"repo": full, "pr": pr["number"], "x": nm, "path": fpath, "x_def_path": p, "x_body_lines": b,
                            "member_call": int(member)}
            if best:
                candidates.append(best)
        if checked >= M_PRS or len(items) < 100:
            break
    return checked, candidates


# ---------------------------------------------------------------- main

def pick_repos(gh, exclude, state_dir):
    path = os.path.join(state_dir, "repos.json")
    if os.path.exists(path):
        return json.load(open(path))
    seen = {}
    for lang in ("Python", "TypeScript", "JavaScript"):
        for r in gh.search_repos(f"language:{lang} stars:>=1000 pushed:>=2026-01-01 archived:false fork:false", 4):
            if not r.get("fork") and not r.get("archived") and r["full_name"] not in exclude:
                seen[r["full_name"]] = {"repo": r["full_name"], "stars": r["stargazers_count"], "language": r.get("language")}
    repos = sorted(seen.values(), key=lambda r: (-r["stars"], r["repo"]))[:N_REPOS]
    for k, r in enumerate(repos, 1):
        r["rank"] = k
        r["m"] = (k - 1) % M_EVERY == 0
    json.dump(repos, open(path, "w"))
    return repos


def main():
    state_dir, work, prefix = sys.argv[1:4]
    hours = float(sys.argv[sys.argv.index("--hours") + 1]) if "--hours" in sys.argv else 6.0
    os.makedirs(state_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    logf = open(os.path.join(state_dir, "run.log"), "a")

    def log(msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    exclude = {r["repo"] for r in csv.DictReader(open(os.path.join(HERE, "dedup/commit-tasks.csv")))}
    gh = GH(log)
    t0 = time.time()
    repos = pick_repos(gh, exclude, state_dir)
    log(f"{len(repos)} repositories; {sum(r['m'] for r in repos)} for M")
    for r in repos:
        sp = os.path.join(state_dir, r["repo"].replace("/", "__") + ".json")
        if os.path.exists(sp):
            continue
        if time.time() - t0 > hours * 3600:
            log("time limit reached; stopping with a partial count")
            break
        repo = Repo(work, r["repo"])
        st = {"r_matches": []}
        try:
            c0 = gh.calls
            comments, matches, conf, excl = source_r(gh, r["repo"], repo, st, log)
            m_checked, m_cands = source_m(gh, r["repo"], repo, log) if r["m"] else (0, [])
            st.update(repo=r["repo"], rank=r["rank"], comments=comments, matches=matches, r_confirmed=conf, r_excluded=excl,
                      m=r["m"], m_checked=m_checked, m_candidates=m_cands, calls=gh.calls - c0, status="ok")
        except SystemExit:
            raise
        except Exception as err:  # recorded per repository
            st.update(repo=r["repo"], rank=r["rank"], status="error", error=str(err)[:200])
        finally:
            repo.close()
        json.dump(st, open(sp, "w"))
        log(f"#{r['rank']} {r['repo']}: comments {st.get('comments')} matches {st.get('matches')} "
            f"R {len(st.get('r_confirmed', []))} M {len(st.get('m_candidates', []))}/{st.get('m_checked')} "
            f"calls {st.get('calls')} total {gh.calls} {st.get('status')} {st.get('error', '')}")
    write(state_dir, repos, prefix)
    log(f"done: {gh.calls} API calls this run, {(time.time() - t0) / 3600:.2f} h")


def write(state_dir, repos, prefix):
    rows, r_rows, m_rows = [], [], []
    for r in repos:
        sp = os.path.join(state_dir, r["repo"].replace("/", "__") + ".json")
        if not os.path.exists(sp):
            continue
        st = json.load(open(sp))
        rows.append({"rank": r["rank"], "repo": r["repo"], "stars": r["stars"], "language": r["language"], "status": st["status"],
                     "comments_read": st.get("comments", ""), "filter_matches": st.get("matches", ""),
                     "r_confirmed": len(st.get("r_confirmed", [])), "m_repo": int(r["m"]),
                     "m_prs_checked": st.get("m_checked", ""), "m_candidates": len(st.get("m_candidates", [])),
                     "api_calls": st.get("calls", ""),
                     **{f"r_excl_{k}": st.get("r_excluded", {}).get(k, "") for k in R_RULES}})
        r_rows += st.get("r_confirmed", [])
        m_rows += st.get("m_candidates", [])
    for name, data, keys in (("repos", rows, list(rows[0]) if rows else []),
                             ("r", r_rows, ["repo", "pr", "comment_id", "x", "path", "x_def_path", "x_body_lines"]),
                             ("m", m_rows, ["repo", "pr", "x", "path", "x_def_path", "x_body_lines", "member_call"])):
        with open(f"{prefix}-{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, keys, extrasaction="ignore")
            w.writeheader()
            w.writerows(data)


if __name__ == "__main__":
    import urllib.parse  # noqa: F401  (search query quoting)
    main()
