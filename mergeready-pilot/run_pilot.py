"""Run the pilot's agent attempts with Harbor, one at a time, in run-order.csv order. Resumable:
an attempt whose trial directory has result.json is skipped. After the last attempt of a task its
images are removed (disk, Amendment 1). The LLM judges run afterwards (judge step, separate).

Usage (Mac mini, from this folder, with the score proxy running for arm B):
  CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.claude-pilot-oauth-token)" \
    python3 run_pilot.py --tasks ~/Programming/mergeready-pilot/mergeready-bench [--only ID] [--dry-run]
"""
import argparse, csv, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARBOR = os.environ.get("HARBOR", "harbor")
MODEL = "claude-opus-5-5"
MODEL_HOST = "api.anthropic.com"
PROXY_HOST = "host.docker.internal"
PROXY_URL = f"http://{PROXY_HOST}:8787/check"
APPEND_B = ("MergeGrade grades the code quality of the source files this change touches. Follow the "
            "mergegrade-check skill while you work, and run its check before you finish.")


def task_dir(root: Path, task: str) -> Path:
    """The task folder whose task.toml origin is e.g. 'Kludex/starlette#3671' or
    'https://github.com/Kludex/starlette/pull/3671' for 'starlette-3671'.
    Folder names carry a description, not the PR number."""
    repo, number = task.rsplit("-", 1)
    hits = []
    for toml in root.rglob("task.toml"):
        for line in toml.read_text().splitlines():
            key, _, value = line.partition("=")
            origin = value.strip().strip('"').lower()
            same_pr = origin.endswith(f"#{number}") or origin.endswith(f"/pull/{number}")
            same_repo = f"/{repo}#" in origin or f"/{repo}/pull/" in origin or toml.parent.name.startswith(f"{repo}--")
            if key.strip() == "origin" and same_pr and same_repo:  # vue's origin is vuejs/core#15857
                hits.append(toml.parent)
    if len(hits) != 1:
        sys.exit(f"{task}: expected one task with origin .../{repo}#{number} under {root}, found {[str(h) for h in hits]}")
    return hits[0]


def command(row: dict, task_path: Path, trials: Path) -> list[str]:
    cmd = [HARBOR, "trial", "start", "-p", str(task_path), "-a", "claude-code", "-m", MODEL,
           "--trials-dir", str(trials), "--trial-name", row["id"], "--allow-agent-host", MODEL_HOST]
    if row["arm"] == "B":
        cmd += ["--allow-agent-host", PROXY_HOST, "--skill", str(HERE / "skill"),
                "--agent-kwarg", f"append_system_prompt={APPEND_B}", "--ae", f"MG_PROXY_URL={PROXY_URL}"]
    return cmd


def done(trials: Path, row: dict) -> bool:
    return (trials / row["id"] / "result.json").exists()


def remove_images(task_path: Path) -> None:
    """Drop the task's prebuilt image (named in task.toml) and dangling layers."""
    text = (task_path / "task.toml").read_text()
    for line in text.splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "docker_image":
            subprocess.run(["docker", "image", "rm", "-f", value.strip().strip('"')], check=False)
    subprocess.run(["docker", "image", "prune", "-f"], check=False)


LIMIT = re.compile(r"usage limit|hit your limit|limit reached|rate_limit_error|\b429\b", re.I)
AUTH = re.compile(r"authentication_error|invalid (?:api key|bearer token|x-api-key)|oauth token (?:has )?expired|\b401\b", re.I)
HOST = re.compile(r"overloaded_error|\b529\b|docker|daemon|no space left|connection (?:refused|reset)|"
                  r"network|timed out pulling|image pull|environment", re.I)
RETRIES = 2


def harness_error(trial: Path) -> tuple[str, int | None] | None:
    """Why this trial failed for a reason outside the agent's own work ("usage-limit", "auth", "host"), with the
    usage limit's reset time (epoch seconds) when the message gives one; None for a real result. Harbor's own
    exception counts unless it is the agent's timeout, which is a result."""
    result_file = trial / "result.json"
    if not result_file.exists():
        return ("host", None)
    result = json.loads(result_file.read_text())
    exception = result.get("exception_info") or {}
    log = trial / "agent" / "claude-code.txt"
    final = ""
    if log.exists():
        for line in log.read_text(errors="replace").splitlines()[::-1]:
            if '"type":"result"' in line.replace(" ", ""):
                final = line
                break
    agent_failed = '"is_error":true' in final.replace(" ", "") or (final == "" and not (trial / "verifier" / "diff.patch").exists())
    text = final + " " + exception.get("exception_message", "")
    if agent_failed or exception:
        if LIMIT.search(text):
            reset = re.search(r"\|(\d{10})\b", text)
            return ("usage-limit", int(reset.group(1)) if reset else None)
        if AUTH.search(text):
            return ("auth", None)
        if exception and "AgentTimeout" not in exception.get("exception_type", "") and (HOST.search(text) or not final):
            return ("host", None)
        if agent_failed and HOST.search(text):
            return ("host", None)
    return None


def set_aside(trial: Path, kind: str) -> Path:
    """Move a failed trial to trials-failed/<id>--<kind>--<time> so the attempt runs again."""
    target = HERE / "trials-failed" / f"{trial.name}--{kind}--{time.strftime('%Y%m%dT%H%M%S')}"
    target.parent.mkdir(exist_ok=True)
    shutil.move(str(trial), target)
    return target


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", type=Path, required=True)
    ap.add_argument("--trials", type=Path, default=HERE / "trials")
    ap.add_argument("--only")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.dry_run and not os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("set CLAUDE_CODE_OAUTH_TOKEN (claude setup-token) or ANTHROPIC_API_KEY")
    rows = list(csv.DictReader(open(HERE / "run-order.csv")))
    if args.only:
        rows = [r for r in rows if r["id"] == args.only]
    log = None if args.dry_run else open(HERE / "run-log.jsonl", "a")
    for i, row in enumerate(rows):
        path = task_dir(args.tasks, row["task"])
        cmd = command(row, path, args.trials)
        if args.dry_run:
            print(" ".join(cmd))
            continue
        if done(args.trials, row):
            continue
        for attempt in range(RETRIES + 1):
            started = time.time()
            proc = subprocess.run(cmd)
            entry = {"id": row["id"], "exit": proc.returncode, "seconds": round(time.time() - started),
                     "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "try": attempt + 1}
            error = harness_error(args.trials / row["id"])
            if error and (args.trials / row["id"]).exists():
                entry.update(harness_error=error[0], moved_to=str(set_aside(args.trials / row["id"], error[0])))
            elif error:
                entry.update(harness_error=error[0])
            log.write(json.dumps(entry) + "\n")
            log.flush()
            if not error:
                break
            if attempt < RETRIES:
                wait = 1800 if error[0] == "usage-limit" else 300
                if error[1]:
                    wait = max(60, error[1] - time.time() + 60)
                print(f"{row['id']}: harness error ({error[0]}), retrying in {round(wait / 60)} min", flush=True)
                time.sleep(wait)
        last_of_task = i + 1 == len(rows) or rows[i + 1]["task"] != row["task"]
        if last_of_task and not args.only:
            remove_images(path)


if __name__ == "__main__":
    main()
