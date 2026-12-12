# C: does the import-cycle check find the cycles a PR creates, and only those? (preregistration)

Written 2026-12-12 KST, before the check has run on any sample below. The user chose this on
2026-12-12 11:42 KST (decision card "추천안대로 1~2단계 진행" on the design doc "PR이 만든 순환
import 검사: 설계안"). Nothing here changes a score or a gate. If C1, C2, C3 and C5 pass, the app may
show the check's result (design option A: a "Look here first" line and fix-prompt evidence), after
a mockup the user approves.

Known when writing:
- Why the check exists: E1's mechanical split raised the line-weighted score by +1.5
  (`results-e1.md`); in T2 the Grok judge preferred the cleanup in 20/20 pairs and gave the split's
  new circular import as the reason in 15 (`results-t2.md`, `t2-grok-reasons.txt`).
- The implementation: mergegrade-analyzer branch `claude/project-thread-slp3yq`, commit `b20c2dc`
  (`src/cycles.mjs` and the modules it imports; `includeOld` exists for C2 only). Its unit tests on
  small made-up repositories, and C2's two other tools tried on a made-up five-file folder.
- A development sanity run on 8 recent commits of vitejs/vite: no new cycles, 3.2–3.7 s each; with
  the base ignored it listed 20 existing cycles in vite's `packages/vite/src/node`. vite is therefore
  excluded from every sample below.
- No E1 variant, no sampled PR, and no other tool's output has been run through the check.

## What the check reports (as implemented in b20c2dc)

For a PR's head and base commits and its changed paths: the import cycles of at most 8 files that
use at least one import edge the base did not have. Edges: TypeScript/JavaScript relative
specifiers (static `import`, `export … from`, `import x = require()`, `require()` outside function
bodies; type-only imports and exports and dynamic `import()` left out); Python imports that run when
the module loads (module level, including `if`/`try`/`with`/class bodies; function bodies and
`if TYPE_CHECKING:` left out), resolved from the package or the run root. The search follows
imports outward from the changed files up to 8 hops and 300 files; past 300 the result says
`incomplete`. Bare packages and path aliases are not followed (v1). The analyzer must be given the
PR's **merge base** as `baseSha`.

## C1: does it find the cycle a split makes? (E1 variants, offline)

Sample: E1's files (`e1-files.csv`, data in `~/Programming/e1-data`). For each of the 47 files whose
S1 split succeeded, a local git repository with two commits: the base holds the original at its
repository path; the head holds S1-main at the same path and S1-part at its part path. Negative
controls: the same with N1 (reformat, 60) and N2 (reorder, 49) in place of the split, and the
original against itself (60).

Ground truth, **labelled before the check runs** (`c1-labels.csv`, committed first): for each S1
pair, whether the two files import each other at load time under the definition above (a person or
agent reads the import statements of both files; type-only, function-level and `TYPE_CHECKING`
imports do not count). For every negative control the truth is "no new cycle".

Pass when all hold:
- recall: the check reports the pair's cycle for at least 95% of the pairs labelled "mutual";
- no false alarm on the controls: 0 new cycles over the N1, N2 and identity runs;
- on pairs labelled "not mutual" it reports no cycle between the two files (reported as a count;
  more than 1 such report fails C1).

## C2: does it agree with established tools? (real repositories, offline)

Sample: the first 40 PRs per language group of the C3 sample (below), in the sample's order, whose
repository is at most 500 MB (GitHub `size`); a larger one is skipped and the next taken.

For each PR, a full depth-1 checkout of the head. For every changed file that the check would start
from, two verdicts on "this file is in an import cycle of at most 8 files at the head" (old cycles
included):
- ours: `importCycles` with the base ignored and no cycle cap (`c-run.mjs --all`);
- theirs: TypeScript/JavaScript, ESLint 9.39.5 with `eslint-plugin-import-x` 4.20.0 rule `import-x/no-cycle`
  (`maxDepth: 8`, `ignoreExternal: true`, `commonjs: true`, dynamic imports allowed,
  `eslint-import-resolver-typescript` 4.4.6, the TS/JS extensions; `c2-eslint.mjs`); Python,
  `grimp` 3.21 (`exclude_type_checking_imports=True`) on the file's top-level package, cycle = a
  module it imports directly that has a chain back of at most 7 hops (`c2_grimp.py`). A file the
  other tool cannot place (parse error, not in a Python package) is counted under (e) and left out
  of agreement.

Every disagreement is read and put in one category: (a) a function-level or lazy import, (b) an
import we do not follow by design (bare package, workspace package, path alias, Python parent
`__init__`), (c) type-only nuance, (d) depth or file limit, (e) the other tool failed or could not
resolve, (f) unexplained: a fault of ours.

Pass when overall file agreement is at least 90% and category (f) is at most 2% of compared files.
Agreement, Cohen's kappa and the category counts are reported per language group.

## C3: how often does it fire on ordinary PRs, and is it right when it does?

Sample (built by `c-sample.mjs`, committed as `c3-sample.csv` before any run):
- Per language group (TypeScript, JavaScript, Python): GitHub repository search
  `language:<L> stars:>=1000 pushed:>=2026-11-01 archived:false fork:false`, sorted by stars, the
  first 100; shuffled with seed 20261217; repositories owned by mergegrade and vitejs/vite left out.
- From each repository in that order, its 4 most recently merged PRs before 2026-12-12T00:00Z that
  are not by a bot, change at most 300 files and change at least one file the check starts from,
  until the group has 100 PRs. 300 PRs in all.
- Per PR: head SHA, merge base of base and head (GitHub compare), and the changed paths.

Run: the analyzer's real path, a sparse blobless checkout of the head (`checkout.mjs`) and
`importCycles` with the merge base, one PR at a time on the Mac mini.

Every reported cycle is read against the code at both commits and marked true (the cycle runs at
the head and at least one of its edges did not exist at the merge base) or false.

Pass when all hold:
- flag rate (PRs with at least one new cycle) at most 5%;
- false cycles at most 5% of reported cycles (with fewer than 20 reported, at most 1);
- errors (checkout or check failed) at most 5% of PRs; `incomplete` is reported, not judged.

## C4: exploratory only

On V4's pull requests (`results-v4.md`), whether files in a new cycle coincide with reviewer
maintainability comments. Reported with no pass mark; nothing is decided on it.

## C5: speed

From the C3 runs: `importCycles` time (checkout excluded), median at most 5 s and maximum at most
30 s on the Mac mini's network. The checkout time is reported beside it.

## Decision

- C1, C2, C3 and C5 all pass: build stage 3 (app passes the merge base and stores the result; PR
  comment mockup first, shown to the user before code).
- Any fails: record which and why, fix nothing in the sample, and ask the user before changing the
  check. A changed check gets a new amendment and a fresh sample for whatever it changes.

## Run order (Mac mini, one heavy process at a time, no production calls, $0)

Analyzer at b20c2dc in its own folder (`npm ci`); C2 tools in `~/Programming/c-tools` (versions in
`c2-eslint.mjs` and `c2_grimp.py`).
1. `node c-run.mjs c1-imports ~/Programming/e1-data` → label `c1-labels.csv`; commit it.
2. `node c-run.mjs c1 ~/Programming/e1-data <analyzer>`.
3. `node c-sample.mjs <analyzer>` → commit `c3-sample.csv` and `c3-paths.jsonl` before step 4.
4. `node c-run.mjs c3 <analyzer>`, then `node c-run.mjs c2 <analyzer> ~/Programming/c-tools`.
5. Review every C3 cycle (`c3-review.csv`) and every C2 disagreement (`c2-review.csv`), reading the
   code at the commits named; then `python3 c_analyze.py` and `results-c.md`.

The reviews are done by the agent that runs the steps, reading the code; it is the same kind of
reader that wrote the check, which is a limit stated in the results.

## Data and files

Committed: this file, the scripts, `c1-labels.csv`, `c3-sample.csv` (repository, PR, SHAs, path
counts), per-run result rows (`c-results.jsonl`: paths, line numbers, verdicts, timings) and
`results-c.md`. Not committed: any source file of E1 or of the sampled repositories.

## Amendment 1 (2026-12-12, after the first C2 run, before any C2 review)

Script fix only; the check, the samples and the pass marks are unchanged.

- **Bug:** `c-run.mjs c2` made its checkout in `os.tmpdir()`. On macOS that path is
  `/var/folders/...`, and `/var` is a symlink to `/private/var`. The TypeScript resolver returns
  real paths, so `import-x/no-cycle` saw every resolved file as outside the linted tree. With
  `ignoreExternal`, it then reported no cycle for any file.
- **How it was found:** the one C3 cycle (Fission-AI/OpenSpec#2394, checked by hand against both
  commits) got "no cycle" from ESLint in the C2 run. The same files in a checkout at a real path
  got "cycle". Moving that checkout behind a symlink gave "no cycle" again.
- **Fix:** the checkout directory goes through `realpathSync`.
- **Rerun:** C2 was rerun for all 120 PRs. The first run's rows are kept in
  `c2-run1-symlink-bug.jsonl`, are not analysed, and are reported only as this note. grimp's
  answers did not depend on the path.

## Amendment 2 (2026-12-12, during the C2 rerun, before C2 review)

No script or check change. One retry is recorded here.

- **What failed:** in the rerun, the grimp step for Textualize/rich#4253 exited with an error, so
  the whole PR row was an error.
- **Cause:** `c2_grimp.py`'s `verdict()` calls grimp's `find_shortest_chain`. grimp raises
  "Modules overlap" when the module it is given is a parent or child of the target, for example
  `rich` and `rich.pretty`. The module set is iterated in hash order, which differs from run to
  run. So the crash appears only when such a pair comes up before a chain is found.
- **Retry:** the failed row was removed and the PR rerun once; it completed. A completed row is a
  valid grimp answer, because the error cannot turn a "cycle" into "no cycle".
- **Review:** the C2 review's recheck script skips such a pair instead of stopping.

## Amendment 3 (2026-12-12, after results-c.md; the user chose "속도 고치고 새 표본으로 재검증")

The check changed, so this round re-validates it on new PRs. The pass marks are unchanged.

- **Change** (mergegrade-analyzer `7176e9f` on top of the grade-loop round `d38fbe7`, which changed
  no behaviour):
  1. The base commit is fetched explicitly at depth 1 in a partial clone, and git is never asked
     about it first. Before, `cat-file -t <base>` made git lazily fetch the base with its whole
     history. That took 12–110 s on cpython and openclaw and caused the C5 failure. A clone that is
     not partial (the C1 and C2 clones) fetches nothing, as before.
  2. A 25 s budget (`CYCLE_LIMITS.maxMs`). Once it is spent, no further level of the graph is
     loaded and the result says `incomplete`.
  3. A relative specifier's `?query` or `#fragment` is dropped before resolving. This was the one
     category (f) C2 disagreement, odysseus `./theme.js?v=…`.
- **Known before writing:** the round-1 results. Also one timing each, in the cloud session with
  the change, on the two slowest round-1 PRs: python/cpython#163453 28 s → 0.9 s and
  openclaw/openclaw#218672 112 s → 3.7 s. No round-2 sample exists yet.
- **Round 2** (`C_ROUND=r2`; files `c3-sample-r2.csv`, `c3-paths-r2.jsonl`, `c-results-r2.jsonl`,
  `c3-review-r2.csv`, `c2-review-r2.csv`, `results-c-r2.json` and `results-c-r2.md`):
  - C1: rerun as before with the new analyzer, against the same labels (`c1-labels.csv`).
  - C3 and C5: a new sample built by the same procedure, with seed 20261218 and every repository
    of round 1's sample left out. It is committed before any run.
  - C2: the first 40 PRs per group of the new sample, by the same rule.
  - Reviews and verdicts follow the same rules as round 1.
- **Decision:** if C1, C2, C3 and C5 all pass in round 2, stage 3 may start. The comment mockup
  comes first.
