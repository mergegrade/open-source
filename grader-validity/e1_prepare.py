#!/usr/bin/env python3
"""E1 steps 1-2 (E1-PREREGISTRATION.md): draw the 60 files and build their form-only variants.

Candidates are the V4 pull-request files in the product's languages (.ts .tsx .js .jsx .mjs .cjs .py, no
.d.ts) that V4 scored, at the commit V4 scored them at. They are shuffled with seed 20261212 and taken in
that order: a file is kept if it parses, has 120-450 non-blank lines and at least 4 top-level functions,
until 60 are kept. Each kept file goes through e1-transform.mjs (JS/TS) or e1_transform.py (Python).

Sources and variants stay in the data folder outside the repository; only e1-files.csv (repo, PR, path,
commit, sha256, line counts, function count) and e1-transforms.csv (status of each transform) are written
here.
    uv run --python 3.12 python3 e1_prepare.py ~/Programming/e1-data
"""
import csv
import hashlib
import json
import random
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, N = 20261212, 60
EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py")
TRANSFORMS = ["N1", "N2", "S1", "P1"]


def fetch(repo: str, ref: str, path: str) -> str | None:
    url = f"https://raw.githubusercontent.com/{repo}/{ref}/{path}"
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(url, timeout=60) as res:
                return res.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            if err.code == 404:
                return None
            if attempt == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
        time.sleep(3 * attempt)
    return None


def tool(path: str, *args: str) -> dict:
    cmd = (["node", str(HERE / "e1-transform.mjs")] if not path.endswith(".py") else [sys.executable, str(HERE / "e1_transform.py")])
    proc = subprocess.run([*cmd, *args], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return {"error": proc.stderr.strip().split("\n")[-1][:200]}
    return json.loads(proc.stdout.strip().split("\n")[-1])


def main() -> None:
    data = Path(sys.argv[1]).expanduser()
    scores = [json.loads(l) for l in open(HERE / "v4-scores.jsonl") if l.strip()]
    cands = []
    for r in scores:
        repo_pr, path = r["key"].split(":", 1)
        repo, pr = repo_pr.split("#")
        if r.get("status") == "scored" and path.endswith(EXT) and not path.endswith(".d.ts"):
            cands.append({"repo": repo, "pr": pr, "path": path, "ref": r["ref"], "v4_lines": r.get("lines")})
    cands.sort(key=lambda c: (c["repo"], int(c["pr"]), c["path"]))
    random.Random(SEED).shuffle(cands)
    kept, looked = [], 0
    for c in cands:
        if len(kept) == N:
            break
        # Cheap pre-check on V4's total line count (non-blank lines are fewer than total lines).
        if c["v4_lines"] is not None and c["v4_lines"] < 120:
            continue
        looked += 1
        src = fetch(c["repo"], c["ref"], c["path"])
        if src is None:
            continue
        nonblank = sum(1 for l in src.split("\n") if l.strip())
        if not 120 <= nonblank <= 450:
            continue
        fid = f"f{len(kept) + 1:02d}"
        target = data / "src" / fid / c["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(src, encoding="utf-8")
        info = tool(c["path"], str(target), "--count", c["path"])
        if info.get("error") or info.get("syntax") or info.get("functions", 0) < 4:
            target.unlink()
            continue
        kept.append({**c, "id": fid, "language": "Python" if c["path"].endswith(".py") else "TypeScript/JavaScript",
                     "sha256": hashlib.sha256(src.encode()).hexdigest(), "lines": len(src.split("\n")),
                     "nonblank_lines": nonblank, "functions": info["functions"]})
        print(f"{fid} {c['repo']} {c['path']} {nonblank} lines, {info['functions']} functions", flush=True)
    print(f"kept {len(kept)} after looking at {looked} candidates")
    with open(HERE / "e1-files.csv", "w", newline="") as f:
        fields = ["id", "repo", "pr", "path", "ref", "language", "sha256", "lines", "nonblank_lines", "functions"]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(kept)
    rows = []
    for k in kept:
        src = data / "src" / k["id"] / k["path"]
        rep = tool(k["path"], str(src), str(data / "variants" / k["id"]), k["path"])
        for t in TRANSFORMS:
            r = rep.get(t, {"status": "failed", "reason": rep.get("error", "no report")})
            rows.append({"id": k["id"], "transform": t, "status": r["status"], "reason": r.get("reason", ""),
                         "detail": json.dumps({x: r[x] for x in r if x not in ("status", "reason")})})
    with open(HERE / "e1-transforms.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "transform", "status", "reason", "detail"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for t in TRANSFORMS:
        st: dict[str, int] = {}
        for r in rows:
            if r["transform"] == t:
                st[r["status"]] = st.get(r["status"], 0) + 1
        print(t, st)


if __name__ == "__main__":
    main()
