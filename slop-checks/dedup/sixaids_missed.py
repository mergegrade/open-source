"""Aid D: bug fixes that missed a copy (dedup/SIXAIDS-PREREGISTRATION.md, "D"). A check, not an agent condition.

  python -E -s dedup/sixaids_missed.py scan   RUN_STATE_DIR WORK OUT_DIR       # candidates in the 50 M repositories
  python -E -s dedup/sixaids_missed.py sample OUT_DIR WORK                     # 60 for two readers, later-change check

scan: per repository, a bare clone with history from 2025-06-01; commits from 2025-07-01 to 2026-12-15 (no merges)
whose message matches `\\b(fix|fixes|fixed|bug)\\b` or `#\\d+`; each hunk with at least 3 changed lines in a non-test
source file; a candidate is a block of at least 6 lines in another file of the parent tree, untouched by the commit,
whose normalised token 5-gram Jaccard with the hunk's pre-fix window (its old-side lines) is at least 0.6. A coarse
index (identifiers and literals folded) only picks which files to score; the score itself is the normalised one.
Repositories are done one at a time and deleted after; 30 minutes per repository (recorded as timed out).
OUT_DIR/d-candidates.csv holds locations only. sample writes d-sample.csv (locations, for git) and, on the Mac,
d-readers/<n>.txt with the fix hunk and the copy for the readers.
"""
import csv
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import time
from collections import defaultdict

import sixaids_lib as L

ts, m2 = L.ts, L.m2
SINCE, UNTIL, CLONE_SINCE = "2025-07-01", "2026-12-15", "2025-06-01"
MSG = re.compile(r"\b(fix|fixes|fixed|bug)\b|#\d+", re.I)  # case-insensitive: see the report to the coordinator
MIN_CHANGED, MIN_BLOCK, JACC, N = 3, 6, 0.6, 5
SAMPLE, PER_REPO = 60, 3
REPO_SECONDS = 30 * 60
_LEX = re.compile(r"[A-Za-z_$][\w$]*|\d[\w.]*|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|`[^`]*`|\S")
KEYWORDS = set("if else for while return def class function const let var new await async try except catch finally "
               "raise throw import from export in of not and or is None null true false True False this self".split())


def coarse(line):
    out = []
    for t in _LEX.findall(line):
        if t[0] in "\"'`" or t[0].isdigit():
            out.append("L")
        elif re.match(r"[A-Za-z_$]", t):
            out.append(t if t in KEYWORDS else "I")
        else:
            out.append(t)
    return out


def git(d, *args, check=False):
    r = L.hgit(d, *args)
    if check and r.returncode:
        raise RuntimeError(r.stderr[-300:])
    return r.stdout


class Blobs:
    """Coarse 5-gram postings over every blob seen, and normalised tokens per line window, cached by blob."""

    def __init__(self, d):
        self.d = d
        self.post = defaultdict(set)
        self.seen = set()
        self.text = {}

    def add(self, blob, path):
        if blob in self.seen:
            return
        self.seen.add(blob)
        text = git(self.d, "cat-file", "blob", blob)
        if len(text) > 512 * 1024:
            return
        self.text[blob] = text
        toks = []
        for line in text.split("\n"):
            toks += coarse(line)
        for g in L.ngrams(toks, N):
            self.post[hash(g)].add(blob)


def tree_files(d, sha):
    out = {}
    for line in git(d, "ls-tree", "-r", sha).split("\n"):
        m = re.match(r"\d+ blob ([0-9a-f]+)\t(.+)$", line)
        if m and ts.source_file(m.group(2)) and not m2.FIXTURE.search(m.group(2)):
            out[m.group(2)] = m.group(1)
    return out


def hunks(diff):
    """[(path, old_start, old_lines, changed)] for hunks of the parent side."""
    out, path = [], None
    cur = None
    for l in diff.split("\n"):
        if l.startswith("--- "):
            path = l[6:] if l.startswith("--- a/") else None
            continue
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@", l)
        if m:
            if cur:
                out.append(cur)
            cur = [path, int(m.group(1)), int(m.group(2) or 1), 0] if path else None
            continue
        if cur and (l.startswith("+") or l.startswith("-")) and not l.startswith(("+++", "---")):
            cur[3] += 1
    if cur:
        out.append(cur)
    return [h for h in out if h[0] and ts.source_file(h[0]) and h[3] >= MIN_CHANGED and h[2] > 0]


def enclosing(path, text, line):
    best = None
    for f in L.extract(path, text):
        if f["start"] <= line <= f["end"] and (best is None or f["start"] >= best["start"]):
            best = f
    return best["name"] if best else ""


MAX_STARTS = 400


def score_copy(path, text, n_lines, target, coarse_target):
    """Best (jaccard, start) over line windows of `n_lines` lines (at least MIN_BLOCK) in a file. Only windows that
    contain a line sharing a coarse 5-gram with the hunk are scored."""
    lines = text.split("\n")
    w = max(n_lines, MIN_BLOCK)
    best = (0.0, None)
    if len(lines) < w:
        return best
    parser = L._parser(path)
    if parser is None:
        return best
    src = text.encode("utf8", "replace")
    root = parser.parse(src).root_node
    toks, owner = [], []
    for k, l in enumerate(lines):
        c = coarse(l)
        toks += c
        owner += [k] * len(c)
    hit = sorted({owner[i] for i in range(len(toks) - N + 1) if tuple(toks[i:i + N]) in coarse_target})
    starts = sorted({s for h in hit for s in range(max(0, h - w + 1), min(h, len(lines) - w) + 1)})[:MAX_STARTS]
    for s in starts:
        window = set(range(s + 1, s + w + 1))
        local = L.parts_norm.declared(root, src, window)
        toks = L.parts_norm.tokens(root, src, set(), local, window)
        j = L.jaccard(L.ngrams(toks, N), target)
        if j > best[0]:
            best = (j, s + 1)
    return best


class Timeout(Exception):
    pass


def scan_repo(full, work, out_rows, log):
    d = os.path.join(work, "d-" + full.replace("/", "__"))
    shutil.rmtree(d, ignore_errors=True)
    r = subprocess.run(["git", "clone", "-q", "--bare", f"--shallow-since={CLONE_SINCE}", "--no-tags",
                        f"https://github.com/{full}.git", d], capture_output=True, text=True, timeout=1800)
    if r.returncode:
        return {"repo": full, "status": "clone_failed"}
    try:
        log_out = git(d, "log", "--no-merges", f"--since={SINCE}", f"--until={UNTIL}", "--format=%H%x00%P%x00%cI%x00%B%x01")
        commits = []
        for rec in log_out.split("\x01"):
            parts = rec.strip("\n").split("\x00")
            if len(parts) == 4 and parts[1] and MSG.search(parts[3]):
                commits.append((parts[0], parts[1].split()[0], parts[2]))
        blobs = Blobs(d)
        n_hunks = n_cand = 0
        for sha, parent, date in commits:
            files = tree_files(d, parent)
            if not files:
                continue  # parent outside the shallow history
            diff = git(d, "diff", "--no-ext-diff", "--no-color", "-U3", parent, sha)
            touched = set(re.findall(r"^diff --git a/(\S+) b/", diff, re.M)) | set(re.findall(r"^diff --git a/\S+ b/(\S+)", diff, re.M))
            for p, b in files.items():
                if p not in touched:
                    blobs.add(b, p)
            live = {b: p for p, b in files.items() if p not in touched and b in blobs.text}
            for path, start, n, _ch in hunks(diff):
                old = git(d, "show", f"{parent}:{path}")
                if not old:
                    continue
                n_hunks += 1
                window = set(range(start, start + n))
                fam_root = L._parser(path)
                if fam_root is None:
                    continue
                src = old.encode("utf8", "replace")
                root = fam_root.parse(src).root_node
                toks = L.parts_norm.tokens(root, src, set(), L.parts_norm.declared(root, src, window), window)
                target = L.ngrams(toks, N)
                if len(target) < 3:
                    continue
                ctoks = []
                for line in old.split("\n")[start - 1:start - 1 + n]:
                    ctoks += coarse(line)
                cgr = L.ngrams(ctoks, N)
                hits = defaultdict(int)
                for g in cgr:
                    for b in blobs.post.get(hash(g), ()):
                        if b in live:
                            hits[b] += 1
                best = None
                for b, h in hits.items():
                    if h < 0.5 * len(cgr):
                        continue
                    p = live[b]
                    j, at = score_copy(p, blobs.text[b], n, target, cgr)
                    if j >= JACC and (best is None or j > best[0]):
                        best = (j, p, at)
                if best:
                    n_cand += 1
                    out_rows.append({"repo": full, "commit": sha, "parent": parent, "date": date, "fix_path": path,
                                     "fix_start": start, "fix_lines": n, "fix_function": enclosing(path, old, start + n // 2),
                                     "copy_path": best[1], "copy_start": best[2], "copy_lines": max(n, MIN_BLOCK),
                                     "copy_function": enclosing(best[1], blobs.text[next(k for k, v in live.items() if v == best[1])],
                                                                best[2]), "jaccard": round(best[0], 3)})
        return {"repo": full, "status": "ok", "fix_commits": len(commits), "hunks": n_hunks, "candidates": n_cand}
    finally:
        shutil.rmtree(d, ignore_errors=True)


class _Sink(list):
    """Candidates written as they are found, so a killed repository keeps what it found."""

    def __init__(self, path):
        super().__init__()
        self.path = path
        open(path, "w").close()

    def append(self, row):
        super().append(row)
        with open(self.path, "a") as fh:
            fh.write(json.dumps(row) + "\n")


def scan_one(full, work, part):
    try:
        s = scan_repo(full, work, _Sink(part), print)
    except SystemExit as e:
        print(f"stopped: {e}", flush=True)
        sys.exit(3)
    with open(part + ".status", "w") as fh:
        json.dump(s, fh)


def scan(run_state, work, out_dir):
    """One child process per repository, killed at 30 minutes (its candidates so far are kept, status timed_out)."""
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    repos = [r["repo"] for r in json.load(open(os.path.join(run_state, "repos.json"))) if r["m"]]
    state_path = os.path.join(out_dir, "d-repos.jsonl")
    done = {json.loads(l)["repo"] for l in open(state_path)} if os.path.exists(state_path) else set()
    keys = ["repo", "commit", "parent", "date", "fix_path", "fix_start", "fix_lines", "fix_function", "copy_path",
            "copy_start", "copy_lines", "copy_function", "jaccard"]
    for full in repos:
        if full in done:
            continue
        if L.ts.free_gb(work) < L.ts.MIN_FREE_GB:
            print(f"stop: disk guard {L.ts.free_gb(work):.1f} GB", flush=True)
            break
        part, t0 = os.path.join(out_dir, "part.jsonl"), time.time()
        for f in (part, part + ".status"):
            if os.path.exists(f):
                os.remove(f)
        p = subprocess.Popen([sys.executable, "-E", "-s", "-u", os.path.abspath(__file__), "scan-one", full, work, part],
                             start_new_session=True)
        try:
            code = p.wait(timeout=REPO_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            code = None
        shutil.rmtree(os.path.join(work, "d-" + full.replace("/", "__")), ignore_errors=True)
        if code == 3:
            print("stop: disk guard in a repository", flush=True)
            break
        rows = [json.loads(l) for l in open(part)] if os.path.exists(part) else []
        if code == 0 and os.path.exists(part + ".status"):
            s = json.load(open(part + ".status"))
        else:
            s = {"repo": full, "status": "timed_out" if code is None else f"exit_{code}", "candidates": len(rows)}
        s["minutes"] = round((time.time() - t0) / 60, 1)
        cands = os.path.join(out_dir, "d-candidates.csv")
        new = not os.path.exists(cands)
        with open(cands, "a", newline="") as fh:
            w = csv.DictWriter(fh, keys)
            if new:
                w.writeheader()
            w.writerows(rows)
        with open(state_path, "a") as fh:
            fh.write(json.dumps(s) + "\n")
        print(json.dumps(s), flush=True)


def sample(out_dir, work):
    """60 candidates, seed 20261221, at most 3 per repository; reader packets; whether a later commit within 365 days
    changed the copy's lines (git blame --reverse from the fix commit to the clone's head)."""
    rows = list(csv.DictReader(open(os.path.join(out_dir, "d-candidates.csv"))))
    for k, r in enumerate(rows):
        r["cand"] = f"d{k:05d}"
    rng = random.Random(L.SEED)
    rng.shuffle(rows)
    picked, per = [], defaultdict(int)
    for r in rows:
        if per[r["repo"]] < PER_REPO:
            picked.append(r)
            per[r["repo"]] += 1
        if len(picked) >= SAMPLE:
            break
    rd = os.path.join(out_dir, "d-readers")
    os.makedirs(rd, exist_ok=True)
    for full in sorted({r["repo"] for r in picked}):
        d = os.path.join(work, "d-" + full.replace("/", "__"))
        shutil.rmtree(d, ignore_errors=True)
        subprocess.run(["git", "clone", "-q", "--bare", f"--shallow-since={CLONE_SINCE}", "--no-tags",
                        f"https://github.com/{full}.git", d], capture_output=True, timeout=1800)
        try:
            for r in [x for x in picked if x["repo"] == full]:
                fix = git(d, "show", "--no-color", "-U3", r["commit"], "--", r["fix_path"])
                copy = git(d, "show", f"{r['parent']}:{r['copy_path']}").split("\n")
                a, n = int(r["copy_start"]), int(r["copy_lines"])
                with open(os.path.join(rd, f"{r['cand']}.txt"), "w") as fh:
                    fh.write(f"# {full} {r['commit']} ({r['date'][:10]})\n\n## The fix ({r['fix_path']})\n{fix}\n\n"
                             f"## The possible copy ({r['copy_path']}, lines {a}-{a + n - 1} at the fix's parent)\n"
                             + "\n".join(copy[a - 1:a - 1 + n]) + "\n")
                br = git(d, "blame", "--reverse", "--porcelain", f"-L{a},{a + n - 1}", f"{r['commit']}..HEAD", "--",
                         r["copy_path"])
                last = set(re.findall(r"^([0-9a-f]{40}) \d+ \d+", br, re.M))
                head = git(d, "rev-parse", "HEAD").strip()
                r["copy_changed_later"] = "" if not br else int(any(c != head for c in last))
        finally:
            shutil.rmtree(d, ignore_errors=True)
    keys = ["cand", "repo", "commit", "date", "fix_path", "fix_start", "fix_lines", "fix_function", "copy_path",
            "copy_start", "copy_lines", "copy_function", "jaccard", "copy_changed_later"]
    with open(os.path.join(out_dir, "d-sample.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(picked)
    with open(os.path.join(out_dir, "d-labels-template.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cand", "reader1", "reader2"])
        for r in picked:
            w.writerow([r["cand"], "", ""])
    print(json.dumps({"candidates": len(rows), "sampled": len(picked), "repos": len(per)}))


def main():
    if sys.argv[1] == "scan-one":
        scan_one(*sys.argv[2:5])
    elif sys.argv[1] == "scan":
        scan(*sys.argv[2:5])
    elif sys.argv[1] == "sample":
        sample(*sys.argv[2:4])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
