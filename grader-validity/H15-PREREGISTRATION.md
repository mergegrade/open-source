# H15 and H16: where and how an improvement instruction works — preregistration (W4)

Status: **approved by the user 2026-12-14 14:04 KST** (W4 only; W5 is not run). Written 2026-12-14
(KST) before any candidate file was scored and before any agent run; the text below is unchanged
from the draft (3a78fe4). Plan: `H-EXPERIMENTS-PLAN.md`, package W4. Scripts (`h15-*.mjs`,
`h15_analyze.py`) are committed before the first candidate is scored.

## Questions

- **H16.** Does the product's fix prompt (the file's score, its lowest criteria with the rubric
  level to reach, and the analyzer's line findings) make an agent restructure code more often than a
  generic instruction to improve the same file?
- **H15.** Is an improvement instruction most effective on files with a middle score (50–70), less
  on very low files (the agent breaks them or cannot move them) and on high files (little to gain)?

Background: in our gate study pressure to raise scores cut task success, and DT/V2c showed the score
moves mostly for low-start files; Hagatulah, Borg and Söderberg (arXiv 2610.33343) report that metric
feedback raises Extract Method from 12% to 49% but costs 2–9 points of test passes and backfires on
very bad code.

## Files

- **Repositories:** the four of X1's main run, at X1's base commits, with X1's test and type-check
  commands (`agent-pairs/x1.mjs` `REPOS`): mergegrade-app, mergegrade-analyzer, honojs/hono,
  excalidraw/excalidraw. A repository whose suite or type check fails on its untouched base snapshot
  is dropped before any run.
- **Candidates:** files the product scores (MergeGrade's path rule; TS, TSX, JS, JSX, MJS), not
  tests, 80 to 600 non-blank lines, with at least one function. From each repository a random
  sample of at most 90 candidates (seed 20261215).
- **Scoring:** local engine (`wrangler dev`, mergegrade-app main `81171d0`, `noCache`), each file
  once; rubric version and time recorded. Production is never called.
- **Bands:** low < 50, middle 50 to < 70, high 70 to < 85. Files at 85 or more are not used.
- **Selection:** 20 files per band, 60 in all. Within a band files are taken one repository at a
  time in seeded order (round robin), so repositories are as balanced as the band allows. If any
  band has fewer than 15 candidates, the bands become the terciles of all scored candidates under
  85, and that is reported.

## Runs

- 60 files × 2 prompts = 120 runs, each in a fresh history-free snapshot (X1 harness): Claude Code
  headless, `claude-sonnet-5-5`, X1's flags and the repository's Bash allowance, 15-minute limit.
  Order shuffled with seed 20261215. A harness error (not an agent failure) is re-run at most twice;
  a timeout counts as a run that is not valid.
- **Prompt G (generic):** `Improve the code quality of the file below without changing its behaviour.`
  then the file's path, then the footer.
- **Prompt P (product):** the text `fixPrompt([file], "lowest")` of mergegrade-app `81171d0`
  returns for that file's stored score, unchanged, then the footer.
- **Footer (both):** `Keep every exported name and signature of this file. Change other files only
  as far as this file's change needs it.` then the repository's finish line from `x1.mjs`
  (which tests and type check must pass).
- The two prompts differ only in what the product adds: the score, the criteria and the line
  findings.

## Measures per run

- **valid:** the repository's suite and type check pass after the run, the target file still exists,
  and its exported names are the same as before. A run that changes nothing is valid; such runs are
  counted separately.
- **score change:** the target file's score after minus before (same local engine, once each).
- **improved:** valid and score change ≥ +1.7 (the total-score threshold N1 derived from edits that
  change no meaning).
- **structural** (`h15-structural.mjs`, from the files before and after, whatever the validity), at
  least one of:
  1. *extract function:* the number of functions in the target plus the files the run created is
     higher than before, and the target's longest function is at least 5 lines shorter;
  2. *extract module:* the run creates at least one source file that the target imports;
  3. *flatten:* the target's highest cognitive complexity drops by at least 3, or its deepest
     nesting by at least 1 (the analyzer's sonarjs and max-depth measures).
- **Audit of the structural rule:** 40 runs (20 the rule calls structural, 20 it does not, seeded;
  all of a class if it has fewer) are labelled blind from their diffs by Aside ("does this change
  restructure the code, that is extract or merge functions, move code to another module or flatten
  control flow, beyond renaming, comments, types, formatting and deleting unused code?"; the prompt
  ends "Answer from the text only; do not use tools or search."). Agreement must be ≥ 85%;
  below that H16 gets no verdict. Prompt files with code are not committed.
- Secondary: lines changed in the target and outside it, files touched, output tokens, turns,
  duration, change of analysability and cohesion, and for prompt P the share of named criteria that
  reach 3.5.

## Analysis (`h15_analyze.py`)

Bootstrap over files, 2,000 resamples, seed 20261215, percentile 95% intervals.

- **H16 (paired by file):** share of runs that are structural, P minus G.
  - **pass:** difference ≥ +10 points, lower bound > 0, and the valid share of P is no more than
    5 points below G's.
  - **no difference:** the interval lies within −10 to +10 points.
  - **opposite:** difference ≤ −10 points with the upper bound < 0.
  - **inconclusive:** otherwise. A pass on structure with validity more than 5 points lower is
    reported as **structure at a cost**, not a pass.
- **H15 (both prompts pooled, 40 runs per band):** share of runs that are improved, middle minus
  low and middle minus high.
  - **pass:** both differences ≥ +15 points and both lower bounds > 0.
  - **direction only:** both differences ≥ +15 points, an interval includes 0.
  - **not supported:** otherwise.
- Secondary, no verdict: H15 by prompt; valid share and mean score change by band; H16 among valid
  runs only and by band; the "improved" share P minus G; cost per improved file.

## Limits stated in advance

Sixty files give wide intervals: a true difference of 10 to 15 points will often come out
inconclusive or "direction only". One model and one run per file and prompt. A high file has less
room to rise than a low one, which is part of what H15 claims and cannot be separated from it here.
Passing tests and types is necessary for unchanged behaviour, not proof of it. Two of the four
repositories are our own, written with this rubric in view. The structural rule is coarse; the audit
bounds how coarse.

Engine cost is capped at US$3. Every result is reported whatever the verdict; an unfavourable
result stays in this repository and is not published outside it.

## Amendment 1 (2026-12-14, before any script, candidate score or run)

The local endpoint `/internal/score-file` does not run the analyzer, so its result carries no line
findings and `fixPrompt` would print none. Prompt P is meant to be the product's prompt, which has
them. Therefore:

- The score and the criteria come from `/internal/score-file` without analyzer counts, the research
  score used from V1 to DT, for the before and the after score alike.
- The file's analyzer findings (`issues`, and any other field that production fills from the
  analyzer and the prompt reads) come from mergegrade-analyzer `7b5ffd1` run locally on the snapshot.
- `fixPrompt([file], "lowest")` is called unchanged on that combined record.
- The same local analyzer run supplies the measures of the flatten rule.

Nothing else changes.

## Amendment 2 (2026-12-14, after candidate scoring and selection, before any of the 120 runs)

Of the 251 scored candidates only 2 are under 50 (95 are 50 to < 70, 138 are 70 to < 85, 16 are 85
or more), so the tercile rule above applied: cut points 67.4 and 76.4, bands 47.4–67.4, 67.5–76.4
and 76.8–84.3 (`h15-files.csv`). These repositories have almost no very low files.

- H15 as stated (worse results under 50 than at 50 to 70) **cannot be tested** with these files and
  gets no verdict on that part. The band comparison is still computed by the rule fixed above and is
  reported as a **tercile comparison**: it asks whether files at 67–76 gain more often than files at
  47–67 and at 77–84. A "pass" there would not confirm H15, whose own middle band is now the low
  tercile.
- Added as secondary, no verdict: the improved share against the start score as a logistic slope
  over the 60 files (standard errors clustered by file), which uses the scores without bands.
- H16, the files, the prompts, the measures and every other rule are unchanged.
