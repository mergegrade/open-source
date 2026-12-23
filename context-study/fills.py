#!/usr/bin/env python3
"""Lists the files a filler conversation may read, in a seeded order, as batches (one batch per question).

usage: fills.py <mergegrade-app checkout> <small|A|B> > plan.json
Files that name any helper the graders look for are left out, so the filler never shows an answer.
"""
import json, os, random, re, subprocess, sys

HELPERS = """scoreChip ago sparkline thin table esc getFileAtRef countLines installationToken paginate GitHubError
parseFeed weightedScore letterMix nextGrade weekOf inWeek percent measureSize isTooBig median percentile
readCookie clearCookie redirect safeNext postChatNote monthlyCents usd planName
stored parseStoredJson mainLanguage LANGUAGE_NAMES""".split()
# Prose uses "ago", "table", "percent", "median", "redirect", "stored" and "thin" as words: those count only as calls.
WORDS = {"ago", "table", "percent", "median", "percentile", "redirect", "stored", "thin", "usd", "esc", "paginate"}
SEEDS = {"A": 20261223, "B": 20261224}
BATCH_CHARS = 60_000  # about 20k tokens a question
MAX_FILE_CHARS = 60_000  # the Read tool returns at most 25k tokens of a file


def names_a_helper(text: str) -> bool:
    return any(re.search(rf"\b{h}\(" if h in WORDS else rf"\b{h}\b", text) for h in HELPERS)


def eligible(root: str) -> list[tuple[str, int]]:
    out = []
    for path in subprocess.check_output(["git", "-C", root, "ls-files"], text=True).splitlines():
        if not re.search(r"\.(ts|mjs|md|sql)$", path) or path in ("CLAUDE.md", "AGENTS.md") or "ai-rules" in path:
            continue
        text = open(os.path.join(root, path), encoding="utf-8", errors="ignore").read()
        if 200 < len(text) <= MAX_FILE_CHARS and not names_a_helper(text):
            out.append((path, len(text)))
    return out


def main() -> None:
    root, kind = sys.argv[1:3]
    files = eligible(root)
    if kind == "small":
        tiny = sorted(f for f in files if 1_000 < f[1] < 2_500 and f[0].startswith("src/"))
        picks = random.Random(20261223).sample(tiny, 2)
        batches = [[p[0]] for p in picks]
    else:
        random.Random(SEEDS[kind]).shuffle(files)
        batches, size = [[]], 0
        for path, chars in files:
            if batches[-1] and size + chars > BATCH_CHARS:
                batches.append([])
                size = 0
            batches[-1].append(path)
            size += chars
    print(json.dumps({"kind": kind, "chars": sum(c for _, c in files), "batches": batches}, indent=1))


main()
