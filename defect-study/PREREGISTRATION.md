# Defect study: preregistration (2026-12-07)

Written and committed **before** any ground truth was collected or any method was run. Thresholds
below are not changed after results are seen; a change gets a dated note here saying why.

Design doc (Korean): "루브릭으로 결함 잡기: 아이디어와 실험 설계".

## Why

The MergeGrade file score does not predict later bug fixes once file size and prior activity are
controlled (validity study M2/M2b, H1–H6, M2c). This study tests **new** criteria that judge what a
pull request's changed lines can break, not how a whole file looks.

## Ground truth

- **Pool:** the merged, non-bot pull requests of M2c (`../validity-study/prs.csv`): 25 public
  repositories, merged in the 90 days after 2026-06-01. Every one has had at least 90 days for a fix.
- **G1, real bug-inducing pull requests:** SZZ by line content (`szz.mjs`). A later commit on the
  same file whose subject matches `fix|bug|revert|hotfix` (not typo/docs/lint/format) and that
  removes a significant line (≥8 characters, not an import, comment or punctuation) the pull
  request added is a *candidate*. Each candidate is judged (`labels.csv`: `bug` or `not`) from the
  fix message and patch: `bug` only when the fix corrects wrong behaviour that the matched lines
  caused. Claude judges every candidate with a one-line reason; the owner re-judges 10 at random.
- **Label quality gate:** of 40 random `bug` verdicts, at least 85% must hold up on a second,
  independent reading. Below that, only fixes linked to an issue labelled bug are kept.
- **Clean pull request:** no candidate at all (no fix commit touched its lines up to the run date).
  A pull request whose only candidates were judged `not` is left out of G1.
- **G2 (injected pairs) and G3 (before/after-fix pairs)** are built later for E1; their rules will
  be added here before E1 runs.
- **Split:** 8 repositories (chosen at random with seed 20261207 once G1 exists) for prompt
  development, the other 17 for the single test run.

## E3: behaviour change without a test change (idea D4, rule only)

- **Flag:** the pull request changes at least one significant line in a non-test source file and
  changes no test file (`untested.mjs`).
- **Units:** labelled pull requests (bug or clean) that change logic in at least one source file.
- **Primary test:** logistic regression of bug on flag, log(1 + changed lines), log(1 + changed
  files), insider author and repository indicators (repositories with both outcomes).
- **Reading:** OR ≥ 1.5 and p < 0.05 → supported, to be confirmed on 25 new repositories; OR < 1.2
  → stop; otherwise inconclusive. All repositories are used (E3 has no prompt to tune).

## E1/E2/E5 (later, same ground truth)

Primary metrics on the 17 test repositories: precision (a finding matches the ground-truth file,
±5 lines and cause), recall, share of clean pull requests with any finding, cost per pull request.
Every method must beat, at the same number of flagged pull requests, (a) "flag the largest diffs"
and (b) a logistic model of size and prior activity (McNemar, p < 0.05).

- **E1 pass:** paired accuracy on G2 ≥ 70%; on G1 precision ≥ 0.60 and recall ≥ 0.30; beats both
  baselines. **Stop:** G2 paired accuracy < 55% after three prompt versions, or G1 recall < 0.15.
- **E2 pass:** precision +15 points or more, recall loss ≤ 10 points, clean-PR flag rate halved.
- **E5 pass:** recall +10 points or more at ≤ 5 points precision loss. Repository bug memory is
  built only from fixes before 2026-06-01.

Results are recorded whatever they show.

## E7: does splitting a long file reduce defect fixes? (added 2026-12-07, before any E7 data)

The validity study's 5.8× fix risk for low scores came mostly from file length. E7 asks whether
length itself causes defects, using splits as a natural experiment: the code stays, the file
length changes. Code: `e7.mjs`, `did.mjs`, `e7-report.mjs`, `7-splits.mjs`, `8-e7-analyze.mjs`.

- **Repositories:** the 30 of `../validity-study/repos.txt`, cloned bare and shallow since
  2022-06-01. More (M3's 10, then new ones) only if fewer than 60 splits are found.
- **Split:** one commit, dated 2023-06-01 to 2026-05-10 (so 210 days after it have passed), in
  which a non-test source file of ≥ 400 lines loses ≥ 40% of them net, and files added in the same
  commit receive ≥ 50% of its removed significant lines (same `significant` rule as SZZ). The
  family is the file (if it remains) plus each new file that received ≥ 10 lines; it must have ≥ 2
  files (a move to one file is a rename, not a split). One split per source path. Twenty splits
  are checked at random to be behaviour-preserving refactors; the gate is 85%, and splits judged
  otherwise are listed in `e7-judged.csv` with `kept` = 0.
- **Controls:** at the split's parent, 40 random non-test source files of the same repository
  with ½–2× the file's size in bytes, ≥ 400 lines, not split or part of a split family within 210
  days, still present when the after window ends; the 3 nearest on log lines, log(1 + fixes) and
  log(1 + commits) in the 180 days before.
- **Outcome:** defect-fix commits (`isDefectFix`) touching the unit, each commit counted once
  across the family. Exposure is lines × days (lines before for the before windows, the family's
  lines just after the split for the after windows).
- **Windows:** before = 180 days before; after = days 31–210; first 30 days reported apart;
  pre-trend = days 361–181 before against the 180 before.
- **Estimate:** conditional Poisson (unit fixed effects) as a binomial model of "after" with the
  log exposure ratio as offset; exp(split coefficient) is the difference-in-differences rate
  ratio. 95% interval and p from 2,000 resamples of whole events (seed 20261207).
- **Reading:** ratio ≤ 0.75 with the interval below 1 and pre-trend p > 0.05 → supported. Interval
  including 1 with upper end < 1.1 → null (length itself not shown to cause defects). Fewer than
  30 splits, or pre-trend p < 0.05 → no conclusion. Anything else → inconclusive.
- **Secondary (reported, not used for the reading):** the same ratio for all commits (does split
  code get less attention?) and for the first 30 days.

### E7 amendment 1 and 2 (2026-12-07, after run 1, before run 2)

**Run 1 failed the preregistered split-validity gate.** Of 25 splits drawn at random (seed
20261207) from run 1's 1,524, only 2 (8%) were behaviour-preserving splits; the rest were folder
renames, package moves and mass reorganizations (`e7-run1-sample.csv`). By the preregistered rule
run 1 is not read as a result. Its files are kept as `e7-run1/`, `e7-run1-*.csv` and
`results-e7-run1.md` (ratio 0.55, pre-trend 1.28, p 0.002, so it would also have stopped on the
pre-trend check).

These changes were made after seeing run 1's estimate, which is why they are listed here:

1. **Detection (fixes the gate failure):** the source file must remain at its path after the commit
   (a source that disappears was moved); a receiving file must take at least 50% of its own
   significant added lines from the source; the family has at most 10 files; commits that add more
   than 15 files are skipped as reorganizations; generated, vendored, docs, examples and fixtures
   paths and `.d.ts` files are not source. A new random 20 of run 2's splits are judged with the
   same 85% gate.
2. **Controls (addresses the pre-trend failure):** controls are also matched on defect fixes in
   days 361–181 before, so they follow the same trajectory into the split. The pre-trend check
   and every threshold stay as preregistered.

Run 2's reading is final for E7 on these repositories; no further amendment will be read as a
confirmation. If run 2 also fails the pre-trend check, E7 stops with no conclusion.

### E7 run 2 reading (2026-12-07)

Run 2 found 110 splits (104 with controls). Its estimate: 1.16 (0.77–1.58), pre-trend 1.20 (0.70–2.28,
p 0.69, passed), first 30 days 1.91 (1.41–2.74). **The validity gate failed again: 10 of 20 random
splits (50%) were behaviour-preserving** (`e7-run2-sample.csv`); the others were package moves with
shims, versioned copies and feature changes. As preregistered, E7 ends with no confirmatory
conclusion.

Exploratory only (not a test of the hypothesis): every one of the 110 was judged by its subject
and family (`e7-judged-exploratory.csv`, 52 kept). On the 48 kept splits with controls the ratio
is 1.21 (0.69–1.91), pre-trend 1.33 (p 0.72), first 30 days 1.72 (1.15–2.63)
(`results-e7-judged-exploratory.md`). Neither set shows fewer defect fixes after a split; both show
more fixes in the first month after it.

## E8: does splitting a long file cause fewer defects? (added 2026-12-07, before any E8 data)

E7 could not answer this: half of the detected splits were not real splits, about 50 real splits
give an interval from 0.77 to 1.58, and developers choose when to split. E8 therefore has two
parts. **8A** randomly assigns the file layout and is the confirmatory test. **8B** repeats E7 on
more repositories with the fixes E7 showed were needed. It is supporting evidence only and is never
read as a confirmation on its own.

### 8A: same task, long file vs split file, assigned at random

- **Hypothesis:** an AI coding agent that changes behaviour in a long file introduces defects at
  a different rate when the same code is split into smaller files with identical behaviour.
- **Files:** 24 source files (TS/JS or Python), 400–1,500 lines, from the 17 test repositories or
  other permissively licensed repositories whose suite runs in under 3 minutes on the Mac. Four of
  them are pilot files and are not analysed. Each file gets one base commit B.
- **Split version:** made at B by a separate agent (fixed prompt in `e8/split-prompt.md`): move code into 2–5
  modules by responsibility and keep the original path as the entry that re-exports the public
  API. Valid only if the full suite passes, the public exports are unchanged (export list diff),
  and a person confirms "behaviour-preserving split, no logic change". Where E7 found a real human
  split of a file that meets the rules, the human split is used instead and reported separately.
  If fewer than 16 analysed files have a valid split, 8A stops.
- **Tasks:** 5 per file, 100 in total. A task comes from a later real commit F that touches the file and adds or changes tests
  whose new assertions fail at B in both versions and pass at F (hidden tests). Task text is the
  commit message plus its linked issue, with file paths removed. If a file has fewer than 5 such
  commits, the rest are mutation tasks: one G2-style defect injected at the same logical spot in
  both versions, described as an issue, with its detecting test hidden.
- **Runs:** every task is run on both versions (paired), 2 repetitions each, in random order (seed
  20261207). Agent: `claude-sonnet-5-5`, the same system prompt, tools (read, search, edit, run tests)
  and a 40-step limit; a fresh worktree per run; the hidden tests are absent while the agent works.
  Stage 1 = 100 tasks × 2 versions × 2 reps = 400 runs.
- **Primary outcome (per run):** a *defective change* = any test that passed at B now fails
  (regression) **or** a hidden test fails. Scoring is automatic, so it is blind to the version.
- **Secondary:** regression and hidden-test failure separately; tokens and cost; steps; lines
  read; diff size; the same outcome by number of modules (dose) and by human vs agent split.
- **Analysis:** risk ratio split/long with a cluster bootstrap over files (2,000 draws, seed
  20261207), pairs kept together. Two looks (after stage 1 and after stage 2), Pocock boundary:
  every interval at each look is 97.1% (two-sided α 0.029 per look).
- **Readings at each look:**
  - *Splitting helps:* RR ≤ 0.80 and the upper end < 1.
  - *Splitting harms:* the lower end > 1.
  - *No meaningful effect (equivalence):* the whole interval is inside 0.80–1.25.
  - *Otherwise inconclusive:* after stage 1, run stage 2 (2 more reps on all
    100 tasks = 400 runs, if the budget cap allows); after stage 2, report as inconclusive.
- **Calibration and stops:** the 4 pilot files (24 runs) fix the task wording and measure cost per run.
  If the long-version defect rate in the pilot is below 10% or above 85%, tasks are recalibrated
  (more mutation tasks or easier tasks) before stage 1, with the change dated here. If the pilot
  cost per run makes 800 runs exceed the cap, the repetitions drop to fit, dated here before
  stage 1.
- **Budget:** LLM spend for 8A is capped at US$130, separate from the E1–E6 cap. It stops at the cap
  and reports what it has.
- **Limits stated in advance:** agents are not people; splits made by an agent may be better or
  worse than human ones (hence the human-split subgroup); a task set from later real commits
  favours files that keep changing.

### 8B: E7 on more repositories (supporting evidence)

- **Repositories:** the 28 E7 repositories plus about 120 more active repositories (TS/JS, Python,
  Go, Java), picked by stars and commit activity before any outcome is counted. Splits between
  2019-01-01 and 2024-12-31 so that two years after every split are observed.
- **Real splits only:** every candidate (E7 run 2 rules) is judged by an LLM from the commit
  subject, message and family diff with a fixed prompt (`e8/judge-prompt.md`); a random 40 of those it keeps are judged by a
  person, and 85% must be real behaviour-preserving splits before anything is read. Target about
  300 kept splits; below 150, 8B reports only descriptively.
- **Outcome:** defect fixes linked to an issue labelled bug, or fixes whose SZZ-blamed lines are in
  the family, counted per family commit; history is followed across renames (`--follow`).
  Windows: pre2 (−360 to −181), pre (−180 to −1), early (0–30), year 1 (31–365), year 2 (366–730).
- **Controls:** E7 run 2 matching plus whether the split commit also changed tests, and whether
  the file's main author changed within 90 days.
- **Checks:** placebo dates (the same files, a date 365 days before the split) and pure moves
  (renames with no content change) must both give a ratio whose interval contains 1; dose
  (share of the source removed) is reported; pre-trend as in E7.
- **Readings:** the same thresholds as 8A (helps / harms / equivalence 0.80–1.25 / inconclusive),
  95% intervals, year 1 is primary, year 2 secondary.
- **Pre-filter (added before any 8B data):** before LLM judging, candidates of the kinds that failed
  E7 run 2 are dropped automatically: a source left as a compatibility shim (re-exports only), versioned
  copies (`v1`/`v2`, `legacy`, `old` paths), moves into another package or top-level directory, and
  commits whose family diff deletes more significant lines than it moves.
- **Intervals:** the bootstrap resamples repositories, not splits (repositories differ in language and size).
- **Power, stated in advance:** at about 300 kept splits 8B can detect a change of roughly 30% or more;
  detecting 20% needs about 550 and showing equivalence within 0.80–1.25 about 600. With fewer than
  600, a result inside the margin is reported as "no large effect", not as equivalence.
- **Cost:** LLM judging capped at US$15. Mac disk about 20–50 GB more.

### How E8 is concluded

8A decides. 8B either agrees with 8A or is reported as a disagreement with likely reasons; it
cannot reverse 8A. MergeGrade's file-length criterion stays a maintainability reason unless 8A
reads *splitting helps*.
