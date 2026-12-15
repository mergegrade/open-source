# H25 Amendment 1: a check of the readers

Written 2026-12-15, after the H25 result (`results-h25.md`, commit efa1e17) and before any
of the readings below exist. Approved by the project owner the same day ("판독자 확인 먼저":
a negative control and an OpenAI-model reader on a sample, public-repository code only).

## Why

H25's preregistered rule gave "after better" in every group, and that verdict stays as it
is. Three things keep it from being read as support:

1. **The reading sat at its ceiling.** Of 210 items none had both labellers on "before";
   Aside never picked "before" at all. The generic instruction was picked as often as the
   product's fix prompt. A reading that cannot come out the other way says nothing.
2. **One model family.** The changes were written by a Claude model, graded by an engine
   that asks a Claude model, and read by two labellers that are both Claude models.
3. **What "Aside" was.** `aside exec --agent claude-code` does not name a model. By Aside's
   own log, the labeller called "Aside" in the H15 audit, the H16 amendment, R2, R3 B, R5, R6
   and H25 was most likely claude-opus-5-5, and its sessions do not start empty (a one-word
   prompt used about 24,000 tokens; Aside keeps notes about its owner and this project).
   Whether a reading call sees those notes is not known. "Two independent labellers" in
   those studies therefore means two Claude models, one of them with unknown extra context.
   This is recorded here and in the results; no earlier verdict is changed.

This amendment asks two questions: can each reader turn down a version that is worse by
construction, and do H25's and R6's verdicts hold with a reader from another model family?
It is a post hoc addition and is reported as one, beside the original verdicts, never in
place of them.

## What is known at the time of writing

H25's and R6's results (above and `results-r6.md`). V1's rule-made variants already exist
on the Mac mini from an earlier study (`../grader-validity/manifest.csv`, hashes committed
then); no labeller has read them as pairs. No outside-model answer exists yet beyond a
one-line test that the command runs.

## Items

`h25_check.py draw` writes `h25-check-items.csv` (seed 20261221), committed with this file:
314 items in one shuffled order.

- **control, 112 items.** V1's variants of JS/TS files from 16 public repositories, the
  original against the variant as versions A and B, with H25's file prompt unchanged.
  Up to 20 files per kind:
  - worse by construction (52): D1 locals and parameters renamed to v1, v2, … (20), D5 one
    small function cloned and half its call sites moved to the clone (12, all there are),
    D6 value annotations turned into `any` (20);
  - neutral (40): I2 a run of top-level functions put in reverse order (20), I3 the leading
    imports sorted (20);
  - D3 comments removed (20): descriptive only, because the file prompt says fewer comments
    alone is not worse.
- **file, 82 items.** H25's W4 items from the two public repositories (hono, excalidraw):
  41 after the fix prompt, 41 after the generic instruction. The 38 items from our private
  repositories are left out: their code is not sent to an outside service.
- **change, 90 items.** H25's R6 second turns (F, RF, S; six public repositories), the same
  diff as is or reversed, with H25's change prompt unchanged.
- **pair, 30 items.** R6's F-against-R pairs with `r6-pair-prompt.md` unchanged.

## Readers

- **Claude Code** (`claude -p --model claude-sonnet-5-5`, tools off, empty folder), as before:
  control only.
- **Aside** (`aside exec --agent claude-code`), control only, seeing the opposite side of
  Claude Code. The model is named this time (`--model`, the one its log shows for the earlier
  readings; the exact spelling is set by `H25_ASIDE_MODEL` after it is checked on the Mac).
  If Aside refuses a named model, it runs as it did before and the call log says "default".
- **Outside reader**: an OpenAI model through the `codex` CLI (`gpt-5.6-terra`, reasoning
  effort medium), one call per item from an empty folder, read-only sandbox, no session kept,
  user configuration ignored. It reads all four parts and sees the side Claude Code sees
  (sides were drawn at random per item). It runs on a subscription with a usage limit, so it
  reads in this order: control, W4 fix-prompt files, R6 pairs, W4 generic files, R6 turns.
  If the limit stops it, the reading resumes later; a part left unfinished is reported with
  the items it has. If the command needs a different flag spelling on the installed version,
  only that spelling changes and the change is committed before the reading.

Every reader gets one more try when a reply is not the asked JSON; two failures leave the
item unread. Prompts carry "Answer from the text only; do not use tools or search."

## Reading rules (`h25_check_analyze.py`, in this order)

**Control, per reader.** With fewer than 40 worse-made items or fewer than 30 neutral items
read: none. Otherwise the reader **passes** when both hold, and **fails** otherwise:

- it picks the original in at least 80% of the worse-made items (D1, D5, D6; "same" counts
  against it);
- it picks the variant in at most 20% of the neutral items (I2, I3). Picking the original or
  saying "same" there is not counted against it: reversed function order can fairly be read
  as slightly worse.

Reported beside it: the counts per kind, D3, and how often the reader chose version A.

What a control result means for the first reading: if Claude Code and Aside both pass, the
ceiling in H25 is not an inability to prefer the unedited version, and H25's reading stands
as a reading by one model family. If either fails, H25's "after better" is marked "not
supported by a working reading" in the results; the original verdict text is kept.

**Outside reader on H25 (the verdict of this amendment): W4 fix-prompt files, 41 items.**

1. The outside reader did not pass the control: none.
2. Fewer than 30 items read: none.
3. "same" on half or more of the items read: "no practical difference".
4. Fewer than 25 answers that are not "same": none.
5. "after" in at least 60% of the answers that are not "same", the lower end of a percentile
   bootstrap over items (2,000 rounds, seed 20261221) above 50%, and above 50% with either
   repository left out: **"H25 holds with an outside reader"**.
6. The mirror of 5 for "before": "H25 reversed with an outside reader".
7. Otherwise: "not confirmed".

**Secondary, same rule.** W4 generic files (30 read, 25 not "same"), R6 turns by arm (20
read, 15 not "same"), the fix prompt's share minus the generic instruction's with its
interval, and how often the outside reader's answer equals each first-reading labeller's.

**Outside reader on R6's F-against-R pairs (secondary to R6, which keeps "R better").**
Steps 1 to 4 with 20 read and 15 not "same"; R in at least 60% of the answers that are not
"same", lower bound above 50%, above 50% with any one repository left out: "R6's verdict
holds with an outside reader"; the mirror: "reversed"; otherwise "not confirmed".

## Limits known beforehand

- The outside verdict on H25 rests on 41 files from two repositories.
- The control shows whether a reader can turn down crude, rule-made damage. Passing it does
  not show the reader can judge a subtle cleanup; failing it does show the reading cannot be
  used.
- The outside reader is one model at one effort setting. Its training data may include the
  public files it reads.
- No person reads anything here.

## Files

Committed: this file, `h25_check.py`, `h25_check_analyze.py`, `test_h25_check.py`,
`h25-check-items.csv`; after the reading `h25-check-<reader>.csv` (item, answer, raw answer,
a reason of at most 160 characters, clipped flag, status), `h25-check-calls-<reader>.csv`
(model, seconds, reported cost) and `results-h25-check.md`/`.json`. Prompts with code, raw
replies and the files themselves stay on the Mac mini.

Expected: about 540 calls, one to two hours, about US$5 at list price for the two Claude
readers; the outside reader runs on a subscription with no per-call price.
