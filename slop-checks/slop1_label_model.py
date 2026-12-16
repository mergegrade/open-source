"""Second labeller for SLOP1-PREREGISTRATION.md: one model call per item of slop1-excerpts.jsonl.

  python3 -I slop1_label_model.py openai <excerpts.jsonl> <out.csv>   # api.openai.com, gpt-6.2-sol
  python3 -I slop1_label_model.py codex  <excerpts.jsonl> <out.csv>   # codex CLI (Amendment 2), MODEL env

Resumable: items already in <out.csv> are skipped. The model sees only the two public code excerpts.
"""
import csv
import json
import os
import re
import subprocess
import sys
import tempfile

QUESTION = (
    "You are reviewing a pull request in the public GitHub repository {repo}. A duplicate-code detector flagged that "
    "lines the pull request added in `{path}` (lines {l0}-{l1}) repeat code in `{other_path}` (lines {o0}-{o1}). "
    "{kind_note}\n\n"
    "Would a careful reviewer of this repository ask the author to change this, by calling the existing code "
    "(`call`), or by extracting one shared function or constant (`extract`)? Or is the repetition fine (`no`)?\n\n"
    "Added code (with 3 lines of context each side; line numbers at left):\n```\n{added}\n```\n\n"
    "The other code:\n```\n{other}\n```\n\n"
    'Answer with JSON only: {{"label": "call" | "extract" | "no", "reason": "<one sentence>"}}'
)
KIND_NOTE = {
    "existing": "The other code already existed before the pull request.",
    "within_pr": "The other code was also added by the same pull request.",
}
LABELS = {"call", "extract", "no"}
FIELDS = ["n", "label", "reason", "model"]


def prompt(item):
    return QUESTION.format(
        repo=item["repo"], path=item["path"], l0=item["lines"][0], l1=item["lines"][1],
        other_path=item["other_path"], o0=item["other_lines"][0], o1=item["other_lines"][1],
        kind_note=KIND_NOTE.get(item["clone_kind"], ""), added=item["added"], other=item["other"],
    )


def parse(text):
    m = re.search(r"\{[^{}]*\"label\"[^{}]*\}", text, re.S)
    if not m:
        return None, text.strip()[:300]
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None, m.group(0)[:300]
    label = str(obj.get("label", "")).strip().lower()
    return (label if label in LABELS else None), str(obj.get("reason", ""))[:300]


def ask_openai(text):
    import requests  # only this backend needs it

    model = os.environ.get("MODEL", "gpt-6.2-sol")
    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "sk-placeholder")},
        json={"model": model, "messages": [{"role": "user", "content": text}], "response_format": {"type": "json_object"}},
        timeout=300,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"], model


def ask_codex(text):
    model = os.environ.get("MODEL", "gpt-5.6-terra")
    with tempfile.TemporaryDirectory() as empty:
        out = subprocess.run(
            ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--ignore-user-config",
             "-m", model, "-c", "model_reasoning_effort=medium", text],
            cwd=empty, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=600,
        )
    if out.returncode:
        raise RuntimeError(out.stderr.strip().splitlines()[-1] if out.stderr.strip() else f"exit {out.returncode}")
    return out.stdout, model


def main(backend, src, dst):
    ask = {"openai": ask_openai, "codex": ask_codex}[backend]
    done = set()
    if os.path.exists(dst):
        with open(dst, newline="") as f:
            done = {row["n"] for row in csv.DictReader(f) if row["label"] in LABELS}
    new = not os.path.exists(dst)
    with open(src) as f, open(dst, "a", newline="") as out:
        w = csv.DictWriter(out, FIELDS)
        if new:
            w.writeheader()
        for line in f:
            item = json.loads(line)
            if str(item["n"]) in done:
                continue
            label, reason, model = None, "", ""
            for _ in range(2):
                try:
                    reply, model = ask(prompt(item))
                    label, reason = parse(reply)
                except Exception as err:  # reported in the CSV; the item is retried on the next run
                    reason = f"error: {err}"[:300]
                if label:
                    break
            w.writerow({"n": item["n"], "label": label or "", "reason": reason, "model": model})
            out.flush()
            print(item["n"], label or "-", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
