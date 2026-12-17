"""Check C, candidate step (SLOPC-PREREGISTRATION.md): index the base, find the PR's new functions, gather
candidates. Writes locations only (no code): the pair judgement runs elsewhere and reads the code from GitHub.

  TARGETS=slopc-dev-targets.csv RUN=dev /home/user/venv-c/bin/python slopc_run.py

Outputs slopc-run-{RUN}-targets.csv (one row per PR) and slopc-run-{RUN}-pairs.csv (one row per new function and
candidate). Resumable. Env: TARGETS, RUN, ONLY (comma list of repos), LIMIT (number of targets), MAX_NEW (30).
"""
import csv
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

from slopc_functions import MAX_BYTES, checked, extract, family

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("CACHE", "/tmp/slopc-cache")
REPOS = os.environ.get("REPOS", "/tmp/slopc-repos")
MODEL = os.environ.get("EMBED_MODEL", "jinaai/jina-embeddings-v2-base-code")
SEQ = int(os.environ.get("EMBED_SEQ", "128"))
K_EMB, K_API, MIN_SHARED = 10, 3, 2
MIN_BLOCK = 5
MAX_NEW = int(os.environ.get("MAX_NEW", "30"))
TARGET_KEYS = ["key", "role", "repo", "pr", "head", "head_source", "base", "status", "index_functions", "new_functions", "new_blocks",
               "new_truncated", "ms_fetch", "ms_index", "ms_embed_new", "ms_query", "error"]
PAIR_KEYS = ["key", "role", "repo", "head", "base", "unit", "new_path", "new_name", "new_start", "new_end", "new_lines",
             "cand_path", "cand_name", "cand_start", "cand_end", "cand_callable", "cand_params_min", "cand_params_max",
             "cos", "emb_rank", "jaccard", "shared_calls", "api_rank"]


def git(cwd, *args, timeout=900):
    out = subprocess.run(["git", *args], cwd=cwd, capture_output=True, timeout=timeout)
    if out.returncode:
        lines = out.stderr.decode("utf8", "replace").strip().splitlines()
        raise RuntimeError(f"git {args[0]}: {lines[-1] if lines else 'failed'}")
    return out.stdout.decode("utf8", "replace")


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def append(path, row, keys):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, keys, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow(row)


# ---------- git ----------
def open_repo(repo):
    d = os.path.join(REPOS, repo.replace("/", "__"))
    if os.path.isdir(os.path.join(d, ".git")):
        return d
    os.makedirs(d, exist_ok=True)
    git(d, "init", "-q")
    git(d, "remote", "add", "origin", f"https://github.com/{repo}")
    sym = git(d, "ls-remote", "--symref", "origin", "HEAD")
    m = re.search(r"ref: refs/heads/(\S+)\s+HEAD", sym)
    if not m:
        raise RuntimeError("no default branch")
    git(d, "fetch", "-q", "--filter=blob:none", "--shallow-since=2024-10-01", "origin", f"refs/heads/{m.group(1)}:refs/remotes/origin/main")
    return d


def head_of(d, t):
    try:
        git(d, "fetch", "-q", "--filter=blob:none", "origin", f"refs/pull/{t['pr']}/head:refs/pr/{t['pr']}")
    except RuntimeError:
        pass
    if t.get("commit"):
        try:
            git(d, "fetch", "-q", "--filter=blob:none", "origin", t["commit"])
            return t["commit"], "commented"
        except RuntimeError:
            if t["role"] == "pos":
                return "", "unfetchable"
    return git(d, "rev-parse", f"refs/pr/{t['pr']}").strip(), "pr_head"


def is_ancestor(d, a, b):
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=d, capture_output=True).returncode == 0


def fork_point(d, head):
    """As slop1-run.mjs forkPoint: the first-parent commit of main the PR forked from."""
    chain = [c for c in git(d, "rev-list", "--first-parent", "origin/main").split("\n") if c][::-1]
    if not chain or not is_ancestor(d, head, chain[-1]):
        try:
            return git(d, "merge-base", head, "origin/main").strip()
        except RuntimeError:
            git(d, "fetch", "-q", "--filter=blob:none", "--unshallow", "origin")
            return git(d, "merge-base", head, "origin/main").strip()
    lo, hi = 0, len(chain) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if is_ancestor(d, head, chain[mid]):
            hi = mid
        else:
            lo = mid + 1
    if chain[lo] == head:
        return git(d, "rev-parse", f"{head}^1").strip()
    return git(d, "merge-base", head, f"{chain[lo]}^1").strip()


def shallow_pair(repo, base, head):
    root = tempfile.mkdtemp(prefix="slopc-")
    git(root, "init", "-q")
    url = f"https://github.com/{repo}"
    git(root, "fetch", "-q", "--depth=1", url, base)
    git(root, "fetch", "-q", "--depth=1", url, head)
    return root


def read_blobs(root, commit, paths):
    if not paths:
        return {}
    data = subprocess.run(["git", "cat-file", "--batch"], cwd=root, input=("\n".join(f"{commit}:{p}" for p in paths) + "\n").encode(),
                          capture_output=True).stdout
    out, at = {}, 0
    for p in paths:
        nl = data.index(b"\n", at)
        header = data[at:nl].decode()
        at = nl + 1
        if not re.search(r" blob \d+$", header):
            continue
        size = int(header.rsplit(" ", 1)[1])
        if size <= MAX_BYTES:
            out[p] = data[at:at + size].decode("utf8", "replace")
        at += size + 1
    return out


def added_lines(diff):
    out, path = {}, None
    for line in diff.split("\n"):
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@") and path:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            start, n = int(m.group(1)), int(m.group(2) or 1)
            out.setdefault(path, set()).update(range(start, start + n))
    return out


# ---------- functions and embeddings ----------
class Embedder:
    def __init__(self):
        import torch
        from sentence_transformers import SentenceTransformer
        torch.set_num_threads(int(os.environ.get("THREADS", "4")))
        model = SentenceTransformer(MODEL, trust_remote_code=True, device="cpu")
        # int8 weights for the linear layers: about 3x faster on CPU, cosine 0.98 against fp32
        self.model = torch.quantization.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
        self.model.max_seq_length = SEQ

    def encode(self, texts):
        if not texts:
            return np.zeros((0, 768), dtype=np.float32)
        return self.model.encode(texts, batch_size=64, normalize_embeddings=True, convert_to_numpy=True)


def fn_key(text):
    return hashlib.sha1(text.encode("utf8", "replace")).hexdigest()


class Store:
    """Per-repository cache of parsed files (by blob content) and embeddings (by function text)."""

    def __init__(self, repo, embedder):
        self.path = os.path.join(CACHE, repo.replace("/", "__") + ".npz")
        self.embedder = embedder
        self.vec = {}
        if os.path.exists(self.path):
            z = np.load(self.path)
            self.vec = dict(zip(z["keys"].tolist(), z["vecs"].astype(np.float32)))
        self.parsed = {}

    def functions(self, path, text):
        k = (path, hashlib.sha1(text.encode("utf8", "replace")).hexdigest())
        if k not in self.parsed:
            try:
                self.parsed[k] = extract(path, text)
            except Exception:  # a file the parser cannot read is left out
                self.parsed[k] = []
        return self.parsed[k]

    def embed(self, fns):
        todo = [f for f in fns if fn_key(f["text"]) not in self.vec]
        seen, uniq = set(), []
        for f in todo:
            key = fn_key(f["text"])
            if key not in seen:
                seen.add(key)
                uniq.append(f)
        vecs = self.embedder.encode([f["text"] for f in uniq])
        for f, v in zip(uniq, vecs):
            self.vec[fn_key(f["text"])] = v
        return np.stack([self.vec[fn_key(f["text"])] for f in fns]) if fns else np.zeros((0, 768), dtype=np.float32)

    def save(self):
        os.makedirs(CACHE, exist_ok=True)
        keys = list(self.vec)
        np.savez(self.path, keys=np.array(keys), vecs=np.stack([self.vec[k] for k in keys]).astype(np.float16) if keys else np.zeros((0, 768)))


# ---------- one target ----------
def candidates(new, index, vecs, new_vec):
    """Up to K_EMB nearest by embedding and K_API by shared call names, for one new function."""
    sims = vecs @ new_vec if len(index) else np.zeros(0)
    order = np.argsort(-sims)
    out = {}
    rank = 0
    for i in order:
        f = index[i]
        if f["path"] == new["path"] and f["name"] == new["name"]:
            continue
        rank += 1
        out[i] = {"cos": float(sims[i]), "emb_rank": rank}
        if rank >= K_EMB:
            break
    calls = set(new["calls"])
    scored = []
    if calls:
        for i, f in enumerate(index):
            if f["path"] == new["path"] and f["name"] == new["name"]:
                continue
            shared = len(calls & set(f["calls"]))
            if shared >= MIN_SHARED:
                scored.append((shared / len(calls | set(f["calls"])), shared, i))
    scored.sort(key=lambda s: (-s[0], -s[1], s[2]))
    for r, (jac, shared, i) in enumerate(scored[:K_API], 1):
        out.setdefault(i, {"cos": float(sims[i]) if len(sims) else 0.0, "emb_rank": ""})
        out[i].update({"jaccard": round(jac, 4), "shared_calls": shared, "api_rank": r})
    for i in out:
        if "api_rank" not in out[i]:
            f = index[i]
            shared = len(calls & set(f["calls"]))
            out[i].update({"jaccard": round(shared / len(calls | set(f["calls"])), 4) if calls | set(f["calls"]) else 0.0,
                           "shared_calls": shared, "api_rank": ""})
    return out


def check(t, store, run):
    d = open_repo(t["repo"])
    started = time.time()
    head, source = t.get("head"), t.get("head_source") or "given"
    if not head:
        head, source = head_of(d, t)
        if not head:
            return {"status": "unfetchable", "head_source": source}
    base = t.get("base") or fork_point(d, head)
    root = shallow_pair(t["repo"], base, head)
    try:
        diff = git(root, "diff", "--no-color", "-U0", "-M", base, head)
        added = {p: s for p, s in added_lines(diff).items() if checked(p)}
        fams = {family(p) for p in added} - {None}
        ms_fetch = int((time.time() - started) * 1000)
        res = {"head": head, "head_source": source, "base": base, "ms_fetch": ms_fetch}
        if not added:
            return {**res, "status": "ok", "index_functions": 0, "new_functions": 0}
        t0 = time.time()
        paths = [p for p in git(root, "ls-tree", "-r", "-z", "--name-only", base).split("\0") if p and checked(p) and family(p) in fams]
        base_files = read_blobs(root, base, paths)
        index = []
        for p, text in base_files.items():
            for f in store.functions(p, text):
                index.append({**f, "path": p})
        head_files = read_blobs(root, head, sorted(added))
        head_fns = {p: store.functions(p, text) for p, text in head_files.items()}
        # a base function the PR moved or removed is not a candidate
        gone = {(p, f["name"]) for p in head_files for f in index if f["path"] == p} - {(p, f["name"]) for p, fs in head_fns.items() for f in fs}
        # only what the new code could call: callable from another file, or in a file the PR changed
        index = [f for f in index if (f["path"], f["name"]) not in gone and (f["callable"] or f["path"] in head_files)]
        vecs = store.embed(index)
        ms_index = int((time.time() - t0) * 1000)
        base_names = {(f["path"], f["name"]) for f in index} | gone
        new = []
        for p, fs in head_fns.items():
            lines = added.get(p, set())
            for f in fs:
                touched = sum(1 for ln in range(f["start"], f["end"] + 1) if ln in lines)
                if touched and (p, f["name"]) not in base_names:
                    new.append({**f, "path": p, "touched": touched, "unit": "function"})
            # blocks: runs of MIN_BLOCK+ added lines inside a function that already existed (development option)
            for f in fs:
                if (p, f["name"]) not in base_names:
                    continue
                run_start, prev = None, None
                for ln in list(range(f["start"], f["end"] + 2)):
                    inside = ln in lines and ln <= f["end"]
                    if inside and run_start is None:
                        run_start = ln
                    if not inside and run_start is not None:
                        if prev - run_start + 1 >= MIN_BLOCK:
                            text = "\n".join(head_files[p].split("\n")[run_start - 1:prev])
                            new.append({"name": f["name"], "start": run_start, "end": prev, "calls": f["calls"], "text": text,
                                        "path": p, "touched": prev - run_start + 1, "unit": "block"})
                        run_start = None
                    prev = ln
        new.sort(key=lambda f: (f.get("unit", "function") != "function", -f["touched"]))
        truncated = max(0, len(new) - MAX_NEW)
        new = [f for f in new if f["unit"] == "function"][:MAX_NEW] + [f for f in new if f["unit"] == "block"][:MAX_NEW]
        t1 = time.time()
        new_vecs = store.embed(new)
        ms_embed_new = int((time.time() - t1) * 1000)
        t2 = time.time()
        for f, v in zip(new, new_vecs):
            same = [i for i, g in enumerate(index) if family(g["path"]) == family(f["path"])]
            sub = [index[i] for i in same]
            found = candidates(f, sub, vecs[same] if same else np.zeros((0, 768)), v)
            for i, c in found.items():
                g = sub[i]
                append(os.path.join(HERE, f"slopc-run-{run}-pairs.csv"), {
                    "key": t["key"], "role": t["role"], "repo": t["repo"], "head": head, "base": base,
                    "unit": f["unit"], "new_path": f["path"], "new_name": f["name"], "new_start": f["start"], "new_end": f["end"], "new_lines": f["touched"],
                    "cand_path": g["path"], "cand_name": g["name"], "cand_start": g["start"], "cand_end": g["end"],
                    "cand_callable": int(g["callable"]), "cand_params_min": g["params_min"],
                    "cand_params_max": "" if g["params_max"] is None else g["params_max"], **c}, PAIR_KEYS)
        ms_query = int((time.time() - t2) * 1000)
        return {**res, "status": "ok", "index_functions": len(index), "new_functions": sum(f["unit"] == "function" for f in new), "new_blocks": sum(f["unit"] == "block" for f in new), "new_truncated": truncated,
                "ms_index": ms_index, "ms_embed_new": ms_embed_new, "ms_query": ms_query}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main():
    run = os.environ.get("RUN", "dev")
    out = os.path.join(HERE, f"slopc-run-{run}-targets.csv")
    done = {r["key"] for r in rows(out)}
    todo = [t for t in rows(os.environ.get("TARGETS", "slopc-dev-targets.csv")) if t["key"] not in done]
    if os.environ.get("ONLY"):
        todo = [t for t in todo if t["repo"] in os.environ["ONLY"].split(",")]
    todo = todo[:int(os.environ.get("LIMIT", len(todo) or 1))]
    if not todo:
        print("nothing left")
        return
    embedder = Embedder()
    by_repo = {}
    for t in todo:
        by_repo.setdefault(t["repo"], []).append(t)
    for repo, ts in by_repo.items():
        store = Store(repo, embedder)
        for t in ts:
            t0 = time.time()
            try:
                res = check(t, store, run)
            except Exception as err:  # recorded per target; RETRY by deleting the row
                res = {"status": "error", "error": str(err).split("\n")[0][:200]}
            store.save()
            append(out, {**{k: t.get(k, "") for k in ("key", "role", "repo", "pr")}, **res}, TARGET_KEYS)
            print(t["key"], res.get("status"), res.get("index_functions"), res.get("new_functions"), f"{time.time() - t0:.0f}s", res.get("error", ""), flush=True)
        store.save()


if __name__ == "__main__":
    sys.exit(main())
