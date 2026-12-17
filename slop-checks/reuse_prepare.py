"""Reuse list experiment, step 1 (REUSE-PREREGISTRATION.md): per function comment, the names the merged PR newly calls
that exist at base (F), the agreed name, and the names of functions the PR added (for scrubbing the task text).

  /home/user/venv-c/bin/python reuse_prepare.py

Writes reuse-f.csv (locations and names only). Keeps one shallow repository per GitHub repository in REUSE_REPOS for
step 2. Resumable: a comment already in reuse-f.csv is skipped.
"""
import csv
csv.field_size_limit(10**9)
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from reuse_lib import calls_on_lines  # noqa: E402
from slopc_functions import SOURCE, checked, extract, family  # noqa: E402
from slopc_run import added_lines, read_blobs  # noqa: E402

REPOS = os.environ.get("REUSE_REPOS", "/tmp/reuse-repos")
OUT = os.path.join(HERE, "reuse-f.csv")
KEYS = ["comment_id", "split", "repo", "pr", "family", "base", "commented", "merged", "named", "named_in_f", "f", "f_defs",
        "f_sites", "new_names", "status", "error", "seconds"]


def git(cwd, *args, timeout=1800, input=None):
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, timeout=timeout, input=input)
    if out.returncode:
        lines = out.stderr.decode("utf8", "replace").strip().splitlines()
        raise RuntimeError(f"git {args[0]}: {lines[-1] if lines else 'failed'}")
    return out.stdout.decode("utf8", "replace")


def repo_dir(repo):
    d = os.path.join(REPOS, repo.replace("/", "__"))
    if not os.path.isdir(os.path.join(d, ".git")):
        os.makedirs(d, exist_ok=True)
        git(d, "init", "-q")
        git(d, "remote", "add", "origin", f"https://github.com/{repo}")
    return d


def have(d, sha):
    return subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=d, capture_output=True).returncode == 0


def fetch(d, ref, local=None):
    if local is None and have(d, ref):
        return ref
    spec = f"{ref}:{local}" if local else ref
    git(d, "fetch", "-q", "--depth=1", "origin", spec)
    return git(d, "rev-parse", local or ref).strip()


def targets():
    """Base and commented commit per function comment, from check C's target files."""
    by_key = {}
    for r in csv.DictReader(open(os.path.join(HERE, "slopc-run-dev-targets.csv"))):
        by_key[r["key"]] = (r["head"], r["base"])
    for r in csv.DictReader(open(os.path.join(HERE, "slopc-eval-targets.csv"))):
        by_key[r["key"]] = (r["head"], r["base"])
    # check C never ran this target (too large in 1c); base = the parent of the PR's first commit ("Initial plan"),
    # the tip of the feature branch the PR targets, found from AIDev pr_commits
    by_key.setdefault("Azure/azure-sdk-for-java#46646@3fa74b0d97e7",
                      ("3fa74b0d97e718fe766be75d8333a841b88858a7", "df03a7efa830dbcc37be918c22e5004336efb01f"))
    named = {r["comment_id"]: r["named"] for r in csv.DictReader(open(os.path.join(HERE, "slopc2-shape-agreed.csv")))}
    out = []
    for c in csv.DictReader(open(os.path.join(HERE, "slopc-kinds-agreed.csv"))):
        if c["kind"] != "function":
            continue
        key = f"{c['repo']}#{c['pr']}@{c['original_commit_id'][:12]}"
        head, base = by_key.get(key, ("", ""))
        out.append({**c, "key": key, "commented": head, "base": base, "named": named.get(c["comment_id"], "")})
    return out


def added_source(d, a, b):
    """Added lines per source file, tests included: a call of X from a test counts as reuse (X itself must be defined
    in a checked path)."""
    return {p: s for p, s in added_lines(git(d, "diff", "--no-color", "-U0", "-M", a, b)).items() if SOURCE.search(p)}


def calls_added(d, commit, added):
    files = read_blobs(d, commit, sorted(added))
    found = {}
    for p, text in files.items():
        for n in calls_on_lines(p, text, added[p]):
            found.setdefault(n, []).append(p)
    return found, files


def site_lines(path, text, lines, name):
    out = []
    for ln in sorted(lines):
        line = text.split("\n")[ln - 1] if ln - 1 < len(text.split("\n")) else ""
        if re.search(rf"(?<![\w$]){re.escape(name)}\s*[(<]", line):
            out.append(f"{path}:{ln}")
    return out


def prepare(t):
    if not t["commented"]:
        raise RuntimeError("commented commit not fetchable (check C)")
    d = repo_dir(t["repo"])
    base = fetch(d, t["base"])
    commented = fetch(d, t["commented"])
    merged = fetch(d, f"refs/pull/{t['pr']}/head", f"refs/pr/{t['pr']}")
    fam = family(t["path"])
    add_m = added_source(d, base, merged)
    add_c = added_source(d, base, commented)
    if fam is None:
        fams = {family(p) for p in add_c if checked(p)} - {None}
        fam = sorted(fams)[0] if len(fams) == 1 else None
    calls_m, files_m = calls_added(d, merged, add_m)
    calls_c, files_c = calls_added(d, commented, add_c)
    paths = [p for p in git(d, "ls-tree", "-r", "-z", "--name-only", base).split("\0") if p and checked(p) and family(p) == fam]
    base_files = read_blobs(d, base, paths)
    defs = {}
    for p, text in base_files.items():
        try:
            fns = extract(p, text)
        except Exception:  # a file the parser cannot read is left out
            fns = []
        for f in fns:
            defs.setdefault(f["name"], []).append(f"{p}:{f['start']}")
    f_names = sorted(n for n in set(calls_m) - set(calls_c) if n in defs)
    new_names = set()
    for p, text in files_c.items():
        if family(p) != fam:
            continue
        base_here = {n for n, locs in defs.items() for loc in locs if loc.rsplit(":", 1)[0] == p}
        for f in extract(p, text):
            if f["name"] not in base_here and any(ln in add_c[p] for ln in range(f["start"], f["end"] + 1)):
                new_names.add(f["name"])
    named = t["named"].split(".")[-1] if t["named"] else ""
    sites = {n: [s for p in calls_m[n] for s in site_lines(p, files_m[p], add_m[p], n)][:3] for n in f_names}
    return {"family": fam or "", "base": base, "commented": commented, "merged": merged,
            "named": t["named"], "named_in_f": int(bool(named) and named in f_names), "f": ";".join(f_names),
            "f_defs": ";".join(f"{n}={len(defs[n])}@{defs[n][0]}" for n in f_names),
            "f_sites": ";".join(f"{n}@{','.join(sites[n])}" for n in f_names),
            "new_names": ";".join(sorted(new_names)), "status": "ok"}


def main():
    done = set()
    if os.path.exists(OUT):
        done = {r["comment_id"] for r in csv.DictReader(open(OUT))}
    todo = [t for t in targets() if t["comment_id"] not in done]
    if os.environ.get("LIMIT"):
        todo = todo[:int(os.environ["LIMIT"])]
    for t in todo:
        t0 = time.time()
        try:
            res = prepare(t)
        except Exception as err:  # recorded per comment; retry by deleting the row
            res = {"status": "error", "error": str(err).split("\n")[0][:200], "named": t["named"]}
        row = {"comment_id": t["comment_id"], "split": t["split"], "repo": t["repo"], "pr": t["pr"], **res,
               "seconds": int(time.time() - t0)}
        new = not os.path.exists(OUT)
        with open(OUT, "a", newline="") as f:
            w = csv.DictWriter(f, KEYS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow(row)
        print(t["comment_id"], t["repo"], row["status"], row.get("named"), "|", row.get("f", "")[:150], row.get("error", ""),
              f"{row['seconds']}s", flush=True)


if __name__ == "__main__":
    main()
