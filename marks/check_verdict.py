"""The verdict of CHECK.md from the two readers' answers and the key.

    python3 check_verdict.py [--retry]   prints the counts and the verdict
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
READERS = ("aside", "codex")
CONTROLS_NEEDED = 8
PASS_SHARE = 0.85
MIN_REAL = 30


def table(name: str) -> dict[str, str]:
    with open(HERE / name, newline="") as handle:
        rows = list(csv.reader(handle))[1:]
    return {(f"I{int(row[0]):02d}" if row[0].isdigit() else row[0]): row[1] for row in rows}


def verdict(key: dict[str, str], answers: dict[str, dict[str, str]]) -> dict:
    """Counts and the verdict; a missing answer counts as not confirmed (real) or not rejected (control)."""
    real = [item for item, kind in key.items() if not kind.startswith("control")]
    controls = [item for item in key if item not in real]
    rejected = {reader: sum(1 for item in controls if answers[reader].get(item) == "wrong") for reader in READERS}
    confirmed = [item for item in real if all(answers[reader].get(item) == "right" for reader in READERS)]
    by_kind = {kind: [sum(1 for i in confirmed if key[i] == kind), sum(1 for i in real if key[i] == kind)] for kind in sorted({key[i] for i in real})}
    agree = sum(1 for item in key if answers["aside"].get(item) == answers["codex"].get(item))
    usable = all(count >= min(CONTROLS_NEEDED, len(controls)) for count in rejected.values()) and len(controls) > 0
    if not usable or len(real) < MIN_REAL:
        result = "not readable"
    else:
        result = "pass" if len(confirmed) >= PASS_SHARE * len(real) - 1e-9 else "fail"
    return {"real": len(real), "confirmed": len(confirmed), "by_kind": by_kind, "controls": len(controls), "rejected": rejected, "agree": agree, "items": len(key), "verdict": result}


def main(argv: list[str]) -> None:
    suffix = "-retry" if "--retry" in argv else ""
    key = table(f"check-key{suffix}.csv")
    answers = {reader: table(f"check-read-{reader}{suffix}.csv") for reader in READERS}
    for name, value in verdict(key, answers).items():
        print(name, value)


if __name__ == "__main__":
    main(sys.argv[1:])
