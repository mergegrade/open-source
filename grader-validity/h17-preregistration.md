# H17 step 1: how often does a merged PR add code the project already had? (preregistration)

Written 2026-12-14 KST, before the finder below has run on any sampled pull request. Part of the third
round of hypotheses (Doc "유지보수성을 높이는 방법: 3차 가설과 검증 계획", tab "실험 설계와 분업", work
package W3). The user agreed to the order on 2026-12-14 ("검증 방법과 순서 동의함") and chose to run the three
zero-cost step-1 experiments in parallel. Nothing here changes a score, a gate or a comment. Cost: US$0.

## Why

H17: telling an agent which similar functions already exist (names and signatures) reduces new duplicate
code. Step 2 (W6) would test that with a "reuse hint" arm on the MergeReady task harness, which costs
6–7 hours of the Mac mini. That arm is only worth running if real pull requests often add code that
could have reused existing code. This step measures that frequency.

## What was known when writing

- The C3 samples (`c3-sample.csv` 300, `c3-sample-r2.csv` 300, `c3-sample-r3.csv` 450 merged PRs; 350 each
  of TypeScript, JavaScript and Python repositories) and their use in C and M. M found code moved between
  files in 5.2% (rounds 1–2) and 3.6% (round 3) of PRs; nothing about copies that keep the original.
- The finder (`h17-dup.mjs`), its runner (`h17-run.mjs`) and tests (`h17.test.mjs`, 8 tests on made-up code).
- Development check on MergeGrade's own code only: the finder on mergegrade-app's last 40 first-parent
  commits of `main` flagged 2, both read by eye as real reuse opportunities (`isRecord`/`isText`/`allParsed`
  copied from `import-cycles.ts` into `moved-code.ts`; a `median` helper copied from `metrics/installs.ts`).
- No sampled PR has been through the finder.

## Definitions (fixed by the committed code)

**Tokens and windows.** As in the move detector (`move-detect.mjs`, M-PREREGISTRATION.md): blank,
comment-only and import lines give no tokens, `export` is dropped, layout is ignored. A window is 30
consecutive tokens. Windows of added code never span two hunks of `git diff -U0 -M base head`.

**Source and generated files.** `.ts .tsx .js .jsx .mjs .cjs .py`, not `.d.ts` or `.min.js`. Left out on both
sides: paths under `dist/ build/ out/ vendor/ node_modules/`, `.min/.bundle` files, and any file with a line
of 1,000 characters or more (in the added or removed lines on the PR side; anywhere in the file on the base
side). TypeScript and JavaScript form one language family, Python another; matches never cross families.

**Test files.** Paths under `test/ tests/ __tests__/ __mocks__/ spec/ specs/ testing/ e2e/ fixture(s)/`,
names ending `.test.*`, `.spec.*`, `-test.*`, `_test.py`, starting `test_` (Python), and `conftest.py`.

**Duplicate block.** In one hunk of an added (not deleted) source file F, a run of at least **60** tokens
covered by windows that each also occur in some base file G where: G ≠ F and G is not F's pre-rename
path; G is in the same family; G is not generated; the PR does not remove that window from G (so a move is
not a duplicate); and, when F is not a test file, G is not a test file either. A block in a test file
is a **test block**; otherwise a **source block**. The block's listed copy is the G covering most of its
windows.

**Limits.** PRs of a repository whose base has more than **3,000** source files (generated left out) are
skipped and reported (`repo_too_large`). PRs changing more than 300 source files are skipped as in M
(`too_large`). Errors are reported. Each PR is a blobless depth-1 fetch of its base and head.

## Measurements

- `rate` = PRs with at least one source block / PRs with status `ok` (all three rounds together; also
  reported by round and language group, and for test blocks).
- **Reading.** One source block per flagged PR (its largest; the earliest on ties), the flagged PRs in seeded
  order (mulberry32, seed **20261221**), the first **150** (all if fewer). Aside on the Mac mini reads all of
  them with `h17-prompt-head.md` (GitHub links only) and answers `call`, `extract` or `no`. The cloud thread
  reads the first **40** of the list blind, before seeing Aside's answers.
- `precision` = share of read blocks Aside marks `call` (the PR-level share, since one block is read per PR).
  `extract` is reported but does not count.
- **Agreement** on `call` vs not over the 40: at least 85% means the reading is stable. Below 85%, the
  decision uses the lowest of Aside's precision over all read blocks, Aside's over the 40, and the cloud's
  over the 40, and the result is marked unstable.

## Decision

`rate × precision ≥ 5%` → keep the reuse-hint arm in W6. Below 5% → drop it (W6 runs only the in-work
check, 30 runs). The point estimate decides; Wilson 95% intervals for `rate` and `precision` are reported.

## Known limits

The rate is a lower bound: renamed or rewritten copies, copies under 60 tokens, and the same job done in a
different way are not found. A `call` verdict says reuse was possible, not that the author knew of it.

## Run

```
node h17-run.mjs prs 6         # → h17-prs.csv, h17-blocks.csv (paths and line numbers only)
node h17-run.mjs review-list   # → h17-review-todo.csv
node h17-run.mjs prompt <project-files>/grader-validity/h17-review-aside-prompt.md
# Aside answers → h17-review.csv (n,verdict,confidence,reason); the cloud's 40 → h17-review-cloud.csv
node h17-run.mjs analyze
```
