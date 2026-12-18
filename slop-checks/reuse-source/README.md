# Reuse task source count (2026-12-18, after REUSE-STEP1-STOP.md)

Question: across all of AIDev, how many agent PRs have a reviewer asking to use an existing function X, where the
PR's final code newly calls X and X exists at the PR's start? (No agent run; counting only.)

| step | inline review comments | PR conversation and review bodies |
|---|---|---|
| reuse wording + a function-like name, human account, TS/JS/Py/Java | 415 (321 PRs) | 4,237 (3,234 PRs) |
| final head newly calls the name (vs the state when commented) | 64 | 414 (made after the first PR commit) |
| name is a function of 3+ lines in a checked path at the PR start | 23 | 168 |
| reuse wording within 150 characters of the name | - | 68 |
| reader (Claude): a real "use existing X" request | 8 comments, 7 PRs | 17 PRs |

Total: **24 PRs in 20 repositories** (vm0-ai/vm0 4, AndyMik90/Aperant 2). Agents: Claude Code 16, Copilot 7,
Cursor 2, Devin 1. Many thread comments are AI-written reviews posted from people's accounts, not maintainers.

Approximations (counting only): calls matched by regex on added lines; for thread comments the commented state is
the last first-parent commit dated before the comment; base is the parent of the PR's first commit on the
first-parent chain. A task text that names X is not yet removed, so 24 is an upper bound.

Files: reuse2_*.py (scripts, ran from /tmp/reuse2), reuse2-candidates.csv (191 machine candidates, reader_x filled
for the 24 kept; locations and names only).
