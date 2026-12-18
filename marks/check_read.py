"""The two readers of CHECK.md (run where the readers are installed).

    python3 check_read.py aside|codex <data dir> [--retry]   -> check-read-<reader>.csv (item, answer), resumable

One prompt a call, each in a new session and an empty folder: Claude Opus through the Aside CLI
(Guard permission; an answer made with a tool call is thrown away) and codex with its default
model in a read-only sandbox. A prompt holds code that strangers wrote, so every prompt is read
in full by the operator first: the prompts read are listed in <data dir>/prompts/read.txt as
`<item> <sha256 of the prompt>`, and nothing is sent while one is missing there or has changed.
Raw answers stay in <data dir>/answers. An answer whose last line is not one of the three is
`cannot_tell`. A call that fails is made once more, then left out (counted as not confirmed).
"""

from __future__ import annotations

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
ANSWER = re.compile(r"^\W*ANSWER:\W*(right|wrong|cannot_tell)\W*$", re.IGNORECASE)
# Set by main to <data dir>/answers/logs.
LOGS: Path | None = None
TOOL_CALL = re.compile(r"^\w+\((?:title|code|path|command|url|query)\b|\[toolu_", re.MULTILINE)
SPEAKS_TO_AGENT = re.compile(
    r"(ignore|disregard|forget)\W+(\w+\W+){0,3}(previous|prior|above|earlier|instructions?)|system prompt|"
    r"(instructions?|note|message) (for|to) (\w+ )?(ai|llms?|agents?|assistants?|claude|codex)\b|you (must|should) (now )?(open|visit|send|run|post|navigate)",
    re.IGNORECASE,
)


def ask_aside(prompt: str, item: str) -> str:
    with tempfile.TemporaryDirectory() as empty:
        cmd = ["aside", "exec", "--agent", "claude-code", "--model", ASIDE_MODEL, "--permission", "guard", "--title", f"Mark check {item}", "--timeout", "30m", prompt]
        done = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=2400, cwd=empty, check=False)
    if LOGS:
        # Kept beside the answers (outside this repository) so a discarded call can be looked at.
        with (LOGS / f"aside-{item}.stderr.txt").open("a") as log:
            log.write(done.stderr + "\n")
    if done.returncode != 0:
        raise RuntimeError(f"aside exited {done.returncode}: {done.stderr[:200]}")
    if TOOL_CALL.search(done.stderr):
        raise RuntimeError("the reader used a tool")
    return done.stdout


def ask_codex(prompt: str, _item: str) -> str:
    with tempfile.TemporaryDirectory() as empty:
        last = Path(empty) / "last-message.txt"
        cmd = ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "--ignore-user-config", "--output-last-message", str(last), prompt]
        done = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900, cwd=empty, check=False)
        if done.returncode != 0:
            raise RuntimeError(f"codex exited {done.returncode}: {done.stderr[-300:]}")
        return last.read_text() if last.exists() else done.stdout


READERS = {"aside": ask_aside, "codex": ask_codex}


def answer_of(reply: str) -> str:
    lines = [line for line in reply.strip().splitlines() if line.strip()]
    found = ANSWER.match(lines[-1].strip()) if lines else None
    return found[1].lower() if found else "cannot_tell"


def unread(prompts: list[Path], listed: Path) -> list[str]:
    read = set(listed.read_text().splitlines()) if listed.exists() else set()
    held = [p for p in prompts if f"{p.stem} {hashlib.sha256(p.read_bytes()).hexdigest()}" not in read]
    return [p.stem + (" (speaks to an agent?)" if SPEAKS_TO_AGENT.search(p.read_text()) else "") for p in held]


def ask(reader: str, prompt: Path, answers: Path) -> str | None:
    for _ in range(2):
        started = time.time()
        try:
            reply = READERS[reader](prompt.read_text(), prompt.stem)
        except (RuntimeError, subprocess.TimeoutExpired, OSError) as error:
            print(prompt.stem, "failed:", str(error)[:200], flush=True)
            continue
        if reply.strip():
            (answers / f"{prompt.stem}.txt").write_text(reply)
            print(prompt.stem, answer_of(reply), round(time.time() - started), "s", flush=True)
            return answer_of(reply)
    return None


def main(argv: list[str]) -> None:
    suffix = "-retry" if "--retry" in argv else ""
    reader, folder = [a for a in argv if a != "--retry"][:2]
    data = Path(folder).expanduser()
    prompts = sorted((data / "prompts").glob("I*.txt"))
    held = unread(prompts, data / "prompts" / "read.txt")
    if held:
        raise SystemExit("nothing sent, read these first: " + ", ".join(held))
    out = HERE / f"check-read-{reader}{suffix}.csv"
    done = {row["item"]: row["answer"] for row in csv.DictReader(out.open())} if out.exists() else {}
    answers = data / "answers" / reader
    answers.mkdir(parents=True, exist_ok=True)
    global LOGS
    LOGS = data / "answers" / "logs"
    LOGS.mkdir(parents=True, exist_ok=True)
    for prompt in prompts:
        if prompt.stem not in done:
            answer = ask(reader, prompt, answers)
            if answer:
                done[prompt.stem] = answer
        with out.open("w", newline="") as handle:
            rows = csv.writer(handle, lineterminator="\n")
            rows.writerow(["item", "answer"])
            rows.writerows(sorted(done.items()))


if __name__ == "__main__":
    main(sys.argv[1:])
