# V6e: does scoring every file a patch touches separate approved patches beyond size? (preregistration)

First drafted on 2026-12-12 at 09:20 KST, when the user asked for it ("우선 1번은 수정하도록 하자":
problem 1, score every file a patch touches). It stayed an uncommitted draft until the user started the
step on 2026-12-13 at 00:58 KST ("추천 순서대로 V6e 먼저 하자"). This version replaces that draft and is
committed with its scripts before any score of a file other than a run's reviewed file exists.

Known when writing:
- Results from V6, V6b, V6c, V6d, W6, jitter, E1, E2, T1, T2, C and M.
- M ran its move detector on these patches without scoring them: 192 of 1,258 patches flagged, 138
  of them moving code out of the reviewed file (`results-m.md`, exploratory).
- From the patches alone, with no scores, patches touch on average 4.1 code files (median 3, max 33).
- No file other than a run's reviewed file has been scored.

## Why

V6 scores one file per run, the task's `reviewed_file`. The GoodCodeBench author pointed out two
things:
- 78% of patches modify several files.
- Moving logic into new or sibling modules shrinks the reviewed file even when the move is
  incomplete.

V6c and V6d showed that the reviewed file's score follows its length, and that judging only the
changed code does not help. E1 showed that splitting a file raises the score by itself: +1.49 points
line-weighted. If part of the length effect is code moved to another file, scoring every touched
file counts that code where it lands, which should remove the gain.

This also tests H1: the engine judges one file in isolation, not the change. If the patch-level
score ranks no better than the single-file score, the limit is the file-by-file absolute score
itself, not which file is looked at.

## Data and label (as V6)

The same Gate1 runs as V6 (`~/Programming/goodcodebench-data`, `gate1_1269_runs.jsonl.gz`): 1,269
runs, 1,258 of them with a patch.

`resolved` = all three judges `passed`, and `votes` = the number of judges that passed it. Both are
as in V6 and its Amendment 1.

Informative task = a task with at least one resolved run and at least one unresolved run among the
analysed runs.

## Engine (fixed now)

The production engine, run locally with `wrangler dev`:
- mergegrade-app `main` at commit `1f7ecba`.
- Ordinary mode: no `changes`.
- `/internal/score-file` with `noCache: true`.
- Full ten-criterion score.

Production is not called. The only remote binding is Workers AI.

**The scoring path has not changed since V6.** `git diff --stat 7e9b032 1f7ecba` over the files
behind `/internal/score-file` (`src/internal.ts`, `src/scoring/`, `src/crypto.ts`) is empty.
`src/env.ts` changed only in the analyzer RPC types (`importCycles`, `movedCode`, `baseSha`), which
`score-file` does not use.

**Engine check, run before any other request.** Score 30 V6 reviewed after files, drawn with
`seeded(…, 20261212)` from V6's scored after files. This is the same draw as V6d's check. Each file
must reproduce its V6 score within 0.1 points. If 3 or more files are off, stop.

The engine is deterministic: in the jitter check, 100 of 100 files scored the same over three
repeats. So:
- A file whose path and content match a reviewed file's before or after version in V6 reuses V6's
  score.
- Identical contents at the same path are scored once. The key is the path plus the SHA-256 of the
  text, because the path is part of the request.

## Files (fixed now)

For each run with a patch, take every file section in the patch (`diff --git` headers).

- **Source file:** a section whose new path (old path for a deletion) has a code extension: rs, go,
  cs, java, kt, scala, swift, rb, php, py, c, h, cc, cpp, cxx, hh, hpp, ts, tsx, js, jsx, mjs, cjs.
  `.d.ts` and `.min.js` files are not source files.
- **Language route, as V6:**
  - ts/tsx/js/jsx/mjs/cjs go through the product path, with no `languageName`.
  - Other languages get `languageName` by extension: rs Rust, go Go, cs C#, java Java, kt Kotlin,
    scala Scala, swift Swift, rb Ruby, php PHP, py Python, c C, and C++ for every other C/C++
    extension.
- **Left out and counted:**
  - deleted files;
  - generated or vendored files. A file counts as generated if its path has a `dist/`, `build/`,
    `out/`, `vendor/`, `third_party/`, `node_modules/` or `generated/` directory, or its name
    matches `*.min.*`, `*.bundle.*`, `*.pb.go`, `*.pb.h`, `*.pb.cc`, `*_pb2.py`, `*.g.cs`,
    `*.Designer.cs` or `*.generated.*`, or any of its changed lines is 1,000 characters or longer
    (M Amendment 1's rule, extended to these names).
- **before** = the file at the task's `start_sha`, fetched from raw.githubusercontent.com. For a
  rename, the old path is fetched. Added files have no before.
- **after** = before with that file's section of the run's patch applied (`git apply`). For an
  added file, after = the section applied to nothing, i.e. the patch content.
- **Not scored, and counted:** a file whose fetch or apply fails, or which the engine returns as too
  long (over its 180,000-character limit, or `too_large`/`truncated`).
- **Test files** are included, because the judges reviewed whole patches. A path counts as a test
  if it has a `test`, `tests`, `spec` or `__tests__` directory, or its name contains `_test`,
  `.test`, `Test`, `_spec` or `.spec`.

**Run coverage.** A run's changed source lines = the + and − lines of its kept source files (not
deleted, not generated). If the files that were scored hold less than 80% of those lines, the run is
left out. Left-out runs are counted by resolved and unresolved.

**Analysis set.** Runs that pass coverage and whose reviewed file V6 scored. V6e and V6 are both
computed on this one set of runs.

## Scores (fixed now)

| id | definition | role |
|---|---|---|
| **patch** | line-weighted mean of the after scores of the run's scored source files (weight = after lines, at least 1) | **primary** |
| patch_mean | unweighted mean of the same scores | secondary |
| patch_min | lowest of the same scores | secondary |
| patch_change | over modified existing files only (not added): line-weighted mean of after − before, weighted by after lines; runs with none are missing | secondary |
| patch_nontest | patch over non-test files only; runs with none are missing | secondary |
| patch_group | patch, with split-outs scored as one group file (below); TS/JS runs only | secondary, exploratory |
| file | V6's after score of the reviewed file | reference |

Size covariates for patch and its variants:
- `log(touched_after_lines)`: the total after lines of the scored files.
- `log1p(changed_lines_total)`: the total + and − lines of the run's kept source files.

**Group scoring (patch_group).** The M detector (`move-detect.mjs`, Amendment 1 rules) was
validated only on TypeScript, JavaScript and Python. GoodCodeBench has no Python run.

So for TS/JS runs only:
- A split-out is a move whose source A still exists after the patch and whose target is a new file
  holding at least half of its tokens from A.
- A and its split-out files are joined with `move-group.mjs` (`groupFile`) and scored once at A's
  path. The group replaces its members in the line-weighted mean, weighted by the group file's line
  count.
- The number of TS/JS runs and the number of runs with a group are reported.
- Other languages are not grouped.

## Analyses

These use the same code and rules as V6, V6b and V6d: the concordance and size-matched rules, a
bootstrap of 2,000 resamples over tasks with seed 20261215, and the V6b subsets.

1. **Primary:** conditional logit by task,
   `resolved ~ patch/10 + log(touched_after_lines) + log1p(changed_lines_total)`, over the
   informative tasks of the analysis set.
2. **Key secondary:** the paired difference in all-pairs concordance, patch − file, on the same pairs
   of the analysis set (V6's single-file reference is 61.2% on all its runs). It is also computed in
   the V6b subsets:
   - 1: unanimous rejects;
   - 2a: not a substantive improvement;
   - 2b: no behaviour or regression flag;
   - 3: single-file patches. This one is a check: there, patch and file should nearly coincide.
3. For each score:
   - all-pairs concordance;
   - size-matched concordance (V6b rule, on touched after lines and changed lines);
   - within-task Spearman ρ with log(touched_after_lines);
   - the conditional logit, with that score in place of patch.
4. **Descriptive:**
   - coverage: files and runs left out, and why;
   - the distribution of scored files per run;
   - runs in which every source file was scored.

## Readings (fixed now)

- **Pass (patch):** OR per 10 points ≥ 1.25, with the 95% CI lower bound > 1, on ≥ 50 informative
  tasks.
- **No effect:** the CI lies within 0.90–1.11.
- **Inconclusive:** anything else.
- **Better than the single file:** the patch − file concordance difference has a CI lower bound > 0.
- **Not worse:** that difference has a CI lower bound > −0.03.
- **Less tied to length:** within-task |ρ| below 0.10. For reference, the full single-file score had
  −0.24 in V6c. This one is descriptive.

**Decision.**
- **If Pass and Not worse hold:** propose patch-level scoring for the product. That means a
  pull-request score over all changed files, shown first as a mock-up, then built as a separate
  engine change.
- **If Better holds without Pass:** prefer patch-level scoring for what the product shows, not for
  a gate.
- **If neither Pass nor Better holds:** record that looking at more files does not fix the length
  problem. That points to the file-by-file absolute score itself (H1/H2). Keep the single-file
  score.

The secondary scores can support a reading of patch but cannot replace it. patch_group is
exploratory. Every score and subset is reported, whatever it shows. There is no multiplicity
correction.

## Cost and run

- **Requests:** the exact count of unique (path, text) pairs is printed by `v6e_prepare.py` before
  scoring. The first estimate was about 4,600.
- **Price:** the Workers AI list price for `@cf/cloudflare/clef` used in V6, $0.240 per million input
  tokens, with no charge for output.
- **Cap: US$10 in all, including the engine check.** The script stops when the running cost would
  pass it. Requests run in this order:
  1. after files;
  2. before files of modified files;
  3. group files.

  If the cap stops the run before every after file is scored, nothing is read. The result is
  reported and the user decides.
- **Machine:** the Mac mini, one request at a time.

**Code.**
- `v6e_prepare.py` → `v6e-files.csv`: ids, paths, status, outcome, line counts and hashes, with no
  source.
- `v6e-score.mjs` → `v6e-scores.jsonl`: scores only.
- `v6e_analyze.py` → `results-v6e.json` and `results-v6e.md`.
- Tests: `test_v6e.py` and `v6e-score.test.mjs`.

Sources and patches stay in the data folder, outside the repository.

**This step's scope.** The engine check runs first. Full scoring waits for an explicit go after the
preregistration and scripts are reviewed.

## Limits

- The standard is three LLM judges, not people.
- All languages other than TS/JS go through the research path (`languageName`), not the product
  path.
- Grouping is validated only for TS/JS and Python, and GoodCodeBench has no Python.
- The engine sees each file alone. No cross-file relation is judged, only more files.
