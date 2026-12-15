# H25 Amendment 1: what the reader check found (2026-12-15)

Rules: `H25-AMENDMENT-1.md` (d1d3d34, before any reading). Readings: 79a458d. Numbers:
`results-h25-check.md`, written by `h25_check_analyze.py` unchanged. This is a post hoc
addition to H25 and R6; their original verdicts stand as they were.

## Verdicts by the amendment's rules

| Question | Result |
| --- | --- |
| Can each reader turn down a worse-made version? | Claude Code passes (51 of 52), Aside passes (52 of 52), the outside reader passes (52 of 52) |
| Does each reader avoid crediting a neutral edit? | Variant picked in 3, 0 and 2 of 40 (bar: at most 8) |
| Outside reader on H25 (41 public W4 files after the fix prompt) | **H25 holds with an outside reader**: after 35, before 3, same 3 (92.1%, 83.8 to 100) |
| Outside reader on R6's F-against-R pairs (30) | **R6's verdict holds with an outside reader**: R 24, F 6 (80.0%, 66.7 to 93.3) |

Secondary, outside reader: generic-instruction files after 39, before 0, same 2; R6 turns
read on their own after 29 of 30 (F), 30 of 30 (RF), 26 of 30 (S). Fix prompt minus generic
instruction: −7.9 points (−17.1 to 0.0).

## How to read it

1. **The ceiling in H25 was not a broken reading.** All three readers picked the original
   over a renamed-locals, duplicated-function or `any`-typed variant almost every time, and
   mostly said "same" for reordered functions and sorted imports. They can prefer an unedited
   file; in H25 they did not.
2. **A model from another family agrees on both earlier results.** A cleanup read on its own
   leaves a file the reader picks (H25), and the same kind of cleanup mixed into a small task
   loses to the focused change (R6: 24 to 6; 22 of the 24 reasons name scope, focus or
   unrelated refactoring). The two results fit together: the cleanup is fine, mixing it into
   a task is what readers turn down.
3. **The product's fix prompt is not picked more often than "improve this file".** The
   outside reader picked the generic instruction's result in 39 of 41 files and the fix
   prompt's in 35 of 41, with the only three "before" answers on fix-prompt files. This
   matches the first reading (difference 0.0). What blind readers reward is a separate
   cleanup, not this prompt's wording. W4 still stands on what it measured: the fix prompt
   changed more lines and raised the score more (+6.1 against +1.6).
4. **A hint about comments (descriptive, six items).** Five of the six fix-prompt files the
   outside reader did not call better were explained by comments: added comments that
   "restate obvious code" or make no real difference. The rubric rewards explained decisions,
   so the fix prompt asks for comments; an outside reader does not always count them as an
   improvement. All three readers also picked the commented original in 20 of 20
   comments-removed controls, although the prompt says fewer comments alone is not worse.
   So comments move readers in both directions, and which comments help is not settled here.

## Agreement with the first reading

The outside reader gave the same answer as Claude Code on 86.6% of files, 92.2% of turns and
90.0% of pairs; as Aside on 90.2%, 94.4% and 70.0%. Of the 19 pairs the first reading decided
for R it picked R in 17; of the 3 decided for F it picked F in all 3; of the 8 splits it
picked R in 7.

## Corrections and things found while running

- The amendment says the control files come from 16 public repositories; the drawn files
  come from 15 (the sixteenth repository's file was not drawn).
- Aside refused the model spelling in the amendment and ran as `claude-code/claude-opus-5-5`
  (set by `H25_ASIDE_MODEL`, no code change). Its log shows that model on all 112 calls.
- The outside reader's context was not empty in spite of `--ignore-user-config`: codex
  loaded a list of the user's skills (a one-line test used about 18,800 tokens) and tried to
  sign in to one MCP server. The script does not keep stderr, so what each reading call
  loaded, and whether it used a tool, is not recorded.
- Clipped for the outside reader: 14 of 30 pairs at R6's 30,000 characters (13 of them
  picked R, against 11 of 16 unclipped) and 9 of 90 turns. No control or file item.
- All 538 calls parsed on the first try. Claude Code US$5.97 at list price, 5 minutes;
  Aside 5 minutes; the outside reader 37 minutes on a subscription with no per-call price.

## Limits

- The outside verdict on H25 rests on 41 files from two repositories (hono, excalidraw).
- The control is crude damage. Passing it shows a reader can say "the edited one is worse";
  it does not show the reader can judge a subtle cleanup.
- One outside model at one effort setting, which may have seen these public files in
  training, with an unrecorded context. No person read anything.
- Every cleanup here was written by a Claude model. "Readers prefer the cleaned file" is
  still a statement about readers that are language models.
- Nothing here measures goal (나), whether later work on the cleaned code goes better.
