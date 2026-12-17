"""S3 stage B, the two readers (PREREGISTRATION-S3.md, "Reading of flagged items").

    python3 s3_read.py aside|codex <s3-data>   → s3-read-<reader>.csv (item, answer), resumable

One filled prompt a call, each in a new session: Claude Opus through the Aside CLI, codex with its
default model in an empty folder and a read-only sandbox. An answer whose last line is not one of the
three is `unsure`, as the prompt file says. A call that fails is made once more, then left out.

A prompt holds code that strangers wrote. Aside has no switch that turns its tools off, so it runs in an
empty folder with its Guard permission, and an answer made with a tool call is thrown away as a failed
call. Neither keeps a planted instruction from being followed, so every prompt is read in full before it
is sent: the items read are listed in <s3-data>/prompts/read.txt as `<item> <sha256 of the prompt>`,
and nothing is sent while a prompt is missing there or has changed since. A pattern marks the prompts to
read with most care; it decides nothing.
Raw answers stay in <s3-data>/answers."""
import csv
import hashlib
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASIDE_MODEL = "claude-opus-5-5"
ANSWER = re.compile(r"^\W*ANSWER:\W*(yes|no|unsure)\W*$", re.IGNORECASE)


TOOL_CALL = re.compile(r"^\w+\((?:title|code|path|command|url|query)\b|\[toolu_", re.MULTILINE)
SPEAKS_TO_AGENT = re.compile(r"(ignore|disregard|forget)\W+(\w+\W+){0,3}(previous|prior|above|earlier|instructions?)|system prompt|"
                             r"(instructions?|note|message) (for|to) (\w+ )?(ai|llms?|agents?|assistants?|claude|codex)\b|you (must|should) (now )?(open|visit|send|run|post|navigate)", re.IGNORECASE)


def ask_aside(prompt, item):
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(["aside", "exec", "--agent", "claude-code", "--model", ASIDE_MODEL, "--permission", "guard", "--title", f"S3 item {item}",
                               "--timeout", "30m", prompt],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=2400, cwd=empty, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"aside exited {done.returncode}: {done.stderr[:200]}")
    if TOOL_CALL.search(done.stderr):
        raise RuntimeError("the reader used a tool")
    return done.stdout


def ask_codex(prompt, _item):
    with tempfile.TemporaryDirectory() as empty:
        last = Path(empty) / "last-message.txt"
        done = subprocess.run(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--ignore-user-config",
                               "--output-last-message", str(last), prompt],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900, cwd=empty, check=False)
        if done.returncode != 0:
            raise RuntimeError(f"codex exited {done.returncode}: {done.stderr[-300:]}")
        return last.read_text() if last.exists() else done.stdout


def answer_of(reply):
    lines = [line for line in reply.strip().splitlines() if line.strip()]
    found = ANSWER.match(lines[-1].strip()) if lines else None
    return found[1].lower() if found else "unsure"


def main(reader, data):
    listed = data / "prompts" / "read.txt"
    read = set(listed.read_text().splitlines()) if listed.exists() else set()
    prompts = sorted((data / "prompts").glob("I*.txt"))
    held = [p for p in prompts if f"{p.stem} {hashlib.sha256(p.read_bytes()).hexdigest()}" not in read]
    if held:
        raise SystemExit("nothing sent, read these first: " + ", ".join(p.stem + (" (speaks to an agent?)" if SPEAKS_TO_AGENT.search(p.read_text()) else "") for p in held))
    out = HERE / f"s3-read-{reader}.csv"
    done = {row["item"]: row["answer"] for row in csv.DictReader(out.open())} if out.exists() else {}
    answers = data / "answers" / reader
    answers.mkdir(parents=True, exist_ok=True)
    for prompt in prompts:
        item = prompt.stem
        for _ in range(0 if item in done else 2):
            started = time.time()
            try:
                reply = {"aside": ask_aside, "codex": ask_codex}[reader](prompt.read_text(), item)
            except (RuntimeError, subprocess.TimeoutExpired, OSError) as error:
                print(item, "failed:", str(error)[:200], flush=True)
                continue
            if not reply.strip():
                continue
            (answers / f"{item}.txt").write_text(reply)
            done[item] = answer_of(reply)
            print(item, done[item], round(time.time() - started), "s", flush=True)
            break
        with out.open("w", newline="") as f:
            rows = csv.writer(f, lineterminator="\n")
            rows.writerow(["item", "answer"])
            rows.writerows(sorted(done.items()))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).expanduser())
