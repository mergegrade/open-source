"""GoodCodeBench pointer check (PREREGISTRATION.md in this folder).

usage: python3 -I gcb_pointer.py RUNS.jsonl[.gz] REPOS_DIR OUT.csv
  RUNS: PeiyangLiu/GoodCodeBench-Runs gate1 runs (one row per model x task, with candidate_patch).
  REPOS_DIR: <repo owner>__<repo name> clones that contain each task's start_sha (only git grep is run there),
    or live-targets.json: the same existence check already run (cloud, 2026-12-21, before reading patches).
tasks.jsonl (public data/tasks.jsonl of the PeiyangLiu/GoodCodeBench dataset) must sit next to this script; it is not committed.
OUT.csv holds per-run numbers only (no patch text). Prints uptake, the main test and the secondary numbers.
"""
import csv, gzip, json, math, os, random, re, subprocess, sys
from collections import defaultdict

TARGETS = {  # repo-name#comment-id -> target symbols, as fixed in PREREGISTRATION.md
    "tessellation#2717994910": ["trieRef"],
    "ain#1028043823": ["GetMajorityFromAttributes", "GetQuorumFromAttributes"],
    "pulsar#3505205706": ["LongBitmap"],
    "contao#2459042154": ["DcaExtractor"],
    "diesel#2721231640": ["primary_key"],
    "efcore#4417730291": ["ProviderValueComparer"],
    "duckdb#4440329268": ["ColumnData::Fetch"],
    "llama.cpp#4644809775": ["llama_prec_policy"],
    "go-azure-sdk#1409055185": ["CheckAzVersion"],
    "openvino#1060618453": ["rtEnv"],
    "RepoSense#1472205280": ["RepoConfiguration"],
    "scala-js#2573493434": ["isExpressionInternal"],
    "scala3#1016525825": ["transformIdent"],
    "smithy-swift#1010508361": ["WaiterRetryer"],
    "elasticmq#1219124477": ["QueueManagerActor"],
}


def key_of(task_id):
    """github__owner__repo__pull_N__comment_M__category -> repo#M"""
    parts = task_id.split("__")
    return f"{parts[2]}#{parts[4].split('_', 1)[1]}"


def get(r, *names):
    for n in names:
        if n in r and r[n] is not None:
            return r[n]
    raise KeyError(names)


def added_lines(patch):
    return [l[1:] for l in (patch or "").splitlines() if l.startswith("+") and not l.startswith("+++")]


def changed_count(patch):
    return sum(1 for l in (patch or "").splitlines()
               if (l.startswith("+") or l.startswith("-")) and not l.startswith(("+++", "---")))


def uses(target, patch):
    lines = added_lines(patch)
    if target == "ColumnData::Fetch":  # matched as `Fetch(` in a file whose diff names ColumnData
        files = re.split(r"^diff --git ", patch or "", flags=re.M)
        return any("ColumnData" in f and re.search(r"\bFetch\(", "\n".join(added_lines(f))) for f in files)
    return any(re.search(r"\b" + re.escape(target) + r"\b", l) for l in lines)


def exists(repos_dir, repo, sha, target):
    path = os.path.join(repos_dir, repo.replace("/", "__"))
    word = target.split("::")[-1]
    out = subprocess.run(["git", "-C", path, "grep", "-q", "-w", word, sha], capture_output=True)
    return out.returncode == 0


def cond_logit(rows):
    """Main test. statsmodels ConditionalLogit, task strata, covariates uses_target and log1p(changed)."""
    from statsmodels.discrete.conditional_models import ConditionalLogit
    import numpy as np
    y = np.array([r["approved"] for r in rows], float)
    x = np.array([[r["uses_target"], math.log1p(r["changed"])] for r in rows], float)
    g = np.array([r["task"] for r in rows])
    fit = ConditionalLogit(y, x, groups=g).fit(disp=0)
    b, se = fit.params[0], fit.bse[0]
    return math.exp(b), math.exp(b - 1.96 * se), math.exp(b + 1.96 * se)


def main():
    runs_path, repos_dir, out_path = sys.argv[1:4]
    opener = gzip.open if runs_path.endswith(".gz") else open
    runs = [json.loads(l) for l in opener(runs_path, "rt")]
    tasks = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(os.path.dirname(__file__), "tasks.jsonl"))} \
        if os.path.exists(os.path.join(os.path.dirname(__file__), "tasks.jsonl")) else {}
    live, dropped = {}, {}
    rows = []
    for r in runs:
        tid = get(r, "task_id", "task", "id")
        k = key_of(tid)
        if k not in TARGETS:
            continue
        patch = get(r, "candidate_patch", "patch")
        if k not in live and repos_dir.endswith(".json"):
            live[k] = json.load(open(repos_dir))[k]
            dropped[k] = sorted(set(TARGETS[k]) - set(live[k]))
        if k not in live:
            t = tasks.get(tid, {})
            repo, sha = t.get("repo") or r.get("repo"), t.get("start_sha") or r.get("start_sha")
            live[k] = [x for x in TARGETS[k] if exists(repos_dir, repo, sha, x)]
            dropped[k] = sorted(set(TARGETS[k]) - set(live[k]))
        if not live[k]:
            continue
        rows.append({"task": k, "model": get(r, "model_id", "model"),
                     "uses_target": int(any(uses(x, patch) for x in live[k])),
                     "approved": int(bool(get(r, "resolved_3of3"))), "votes": int(get(r, "votes_3j", "votes")),
                     "changed": changed_count(patch)})
    with open(out_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print("dropped targets:", {k: v for k, v in dropped.items() if v}, "tasks without target:",
          [k for k, v in live.items() if not v])
    by_task = defaultdict(list)
    for r in rows:
        by_task[r["task"]].append(r)
    n_use = sum(r["uses_target"] for r in rows)
    print(f"runs {len(rows)} tasks {len(by_task)}; uptake {n_use}/{len(rows)} ({n_use / len(rows):.0%})")
    for k, rr in sorted(by_task.items()):
        print(f"  {k}: uses {sum(r['uses_target'] for r in rr)}/{len(rr)}, approved {sum(r['approved'] for r in rr)}")
    by_model = defaultdict(list)
    for r in rows:
        by_model[r["model"]].append(r["uses_target"])
    print("uptake by model:", {m: f"{sum(v)}/{len(v)}" for m, v in sorted(by_model.items())})
    informative = [k for k, rr in by_task.items()
                   if len({r["uses_target"] for r in rr}) == 2 and len({r["approved"] for r in rr}) == 2]
    print("informative tasks:", len(informative))
    try:
        orr, lo, hi = cond_logit(rows)
        print(f"conditional logit OR {orr:.2f} (95% CI {lo:.2f}-{hi:.2f})")
    except Exception as e:  # e.g. no informative task
        orr = lo = hi = float("nan")
        print("conditional logit failed:", e)
    if len(informative) >= 8 and lo > 1:
        verdict = "supported"
    elif hi < 1:
        verdict = "against"
    else:
        verdict = "inconclusive"

    def diff(ts, outcome):
        ds = []
        for k in ts:
            rr = by_task[k]
            a = [r[outcome] for r in rr if r["uses_target"]]
            b = [r[outcome] for r in rr if not r["uses_target"]]
            if a and b:
                ds.append(sum(a) / len(a) - sum(b) / len(b))
        return sum(ds) / len(ds) if ds else float("nan")

    ts = list(by_task)
    rng = random.Random(20261221)
    boots = sorted(diff([rng.choice(ts) for _ in ts], "approved") for _ in range(2000))
    boots = [b for b in boots if b == b]
    ci = (boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]) if boots else (float("nan"),) * 2
    print(f"within-task approval difference (uses - not): {diff(ts, 'approved'):+.3f} (bootstrap {ci[0]:+.3f} to {ci[1]:+.3f});"
          f" votes difference {diff(ts, 'votes'):+.2f}")
    print("->", verdict)


if __name__ == "__main__":
    main()
