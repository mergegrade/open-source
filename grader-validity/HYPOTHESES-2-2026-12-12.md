# Round 2 hypotheses: what practitioners claim fixes AI-code maintainability, and how to test it

Written 2026-12-12 KST, after E1 (results-e1.md) and the E2 dev phase (prompt v1 and v2 both under
the 60% order-consistency line; the user chose to stop, results-e2.md). Source: the
user's collection of X posts, 2026-11-28 to 12-12, on how teams say they fixed AI-code
maintainability. These posts are claims, mostly without numbers. Papers read for this note:
Gandhi et al., "Evaluating Code Slop in Long-Horizon Coding Agents" (arXiv 2612.01914; 42 SWE-EVO
tasks, 2,268 runs: a single final cleanup pass barely reduces slop, a monitor-triggered in-trajectory
cleanup reduces it most at about 25% less cost than the strongest periodic schedule; the "about 4x"
in the X post is not in the abstract), Gloaguen et al., "Evaluating AGENTS.md" (arXiv 2602.11988;
context files do not generally raise task success and add over 20% inference cost), and Jiang et al.
on over-compliant refactoring (arXiv 2610.36346; agents never stop refactoring, up to 31x rewrites).
Hypotheses only; nothing below has been run. Claude Doc: "AI 코드 유지보수 해법 검증: 새 가설과 계획"
(https://claude.ai/artifact/4EZaqvSeMvjYW491yenzp4).

## What the collection says, set against our results

| practitioners' claim | what our results add |
|---|---|
| Move rules out of prose (AGENTS.md) into deterministic checks: lint, types, tests, CI. | Our LLM whole-file score separates approved from rejected patches no better than chance once size is controlled (V6c). Generic static metrics (Lizard complexity, line counts) were weaker still (49–55%, V6). Nobody has compared *targeted* deterministic checks with an LLM grader on the same patches. |
| Cleanup passes (deslop, mid-task cleanup) cut code by about 4× with the same test pass rate. | Their evidence is less code. Our grader rewards less code for its own sake: a mechanical split raised the score by 1.5 (E1). A grader that pays for shortness cannot tell a real cleanup from a reshuffle. |
| Agents lean toward adding code; ask what to remove. | In the gate experiment, pushing agents toward a higher score doubled diff size and spread changes out of scope (H5). |
| A fresh-context reviewer catches what the writing agent misses. | E2: the judge's before/after verdict flips with presentation order (consistency 54% and 37%). Comparison by this LLM is not a reliable reviewer. |
| Nobody shows that maintainability improved after a fix. Only throughput, revert rate and lines removed are shown. | This is the gap MergeGrade aims at. It is also what our grader has so far failed to measure. |

## Hypotheses

| id | hypothesis | why we think so | what would refute it |
|---|---|---|---|
| **H8** | Within a task, deterministic checks matched to the review's concern separate approved from rejected patches better than the LLM file score, beyond size. The checks are: duplication introduced, definitions removed but still referenced, unused new symbols, files touched outside scope, and complexity added where the concern is complexity. | 78% of rejections are behavioural or incomplete changes such as missed call sites and incomplete moves (V6b). GoodCodeBench tasks are labelled by concern (modularity 401 runs, api_design 323, duplication 264, complexity 230). Generic metrics ignore the concern. | On the test tasks, the matched-check score is no better than the V6 file score (paired CI includes 0 or favours V6), or fails the size-controlled model. |
| **H9** | The growth bias: with the same number of changed lines, rejected patches add more and remove less. | "Agents add code" is the most repeated claim. The gate experiment showed growth under pressure. | Within-task, the share of added lines (added / (added + deleted)) does not separate approved from rejected after size covariates (OR CI includes 1). |
| **H10** | Our grader cannot verify a cleanup. A behaviour-preserving cleanup pass that removes real redundancy raises the score by no more than E1's mechanical split. | E1: the split gave +1.5 and analysability drove it. The grader rewards size, not removed redundancy. | Cleanup score gain clearly larger than the split's (difference CI above 0). The grader's change also agrees with deterministic evidence of removed redundancy (duplicates and unused symbols gone). |
| **H11** | Rules in prose are followed less than the same rules enforced by a check in the agent's loop. Enforcing a whole-file bar has side effects (bigger diffs, changes out of scope, the H5 pattern), so a check should block only new violations in the changed code. | This is the main claim of the collection (poteto, Voxyz, SpaceX via 0xAndros). Our gate experiment showed side effects of an enforced bar. | Prose and enforced conditions have the same violation counts, or enforcement keeps diff size and scope unchanged. |
| **H12** | Cleanup during the task, triggered when the change grows, beats pushing a score at the end: less added code with the solve rate kept. | Gandhi et al.: a final pass barely helps, monitor-triggered cleanup helps most. Gate experiment: end-of-task score pressure cut solves from 53% to 20–30% and doubled changed lines. | The in-trajectory arm adds as much as the product arm, or loses more than 10 points of solve rate. |
| **H13** | The evidence that a fix worked is the cost of the next change, not throughput or revert rate. | Collection: only throughput, revert rate and lines removed are shown. X1 design; Trivedi and Schmitt: −7.1% input tokens on the clean side of minimal pairs. | A fresh agent's follow-up task costs the same on every T3 arm's code. |

Backlog (not tested now): agent-written tests are weak (mostly mocks, low mutation score) and our
testability criterion rewards their presence, not their strength (Sujay__Raj). Needs runnable
repositories.

H8 and H9 ask whether the signal is in cheap deterministic evidence. H10 and H11 ask whether
practitioners' fixes can be measured, by our grader or by checks. That measurement is the product
question: "did the fix work".

## Test plan

Each step follows the rules of round 1:
- Preregistered and committed before any number it uses exists.
- Dev and test tasks split as in E2: the 15 dev tasks with seed 20261213; the other informative tasks
  are test.
- Reported before the next step starts.

### T1: deterministic checks on GoodCodeBench (H8, H9; local, about US$0, about 1 day)

- **Data:** V6's scored runs (1,239 runs, 91 informative tasks) and the local patches
  (`gate1_1258_patches.tar.gz`). Nothing from the data is committed.
- **Languages:** the runs are mostly Rust, C++, Go, C#, Java and Scala. So the checks must work from
  the patch and the before and after files alone, without builds. Tools: tree-sitter or Pygments
  tokens, jscpd (token-based duplication, many languages), Lizard.
- **Checks, fixed in the preregistration** (each a 0/1 or a count, before vs after):
  1. duplicate blocks added (jscpd on the after file, minus those already in before)
  2. names whose definition was removed or renamed but which still appear in the after file
  3. new top-level symbols that nothing in the patch uses
  4. files touched outside the reviewed file's directory
  5. complexity added (Lizard CCN sum, after − before)
  6. share of added lines (H9)
- **Score:** a fixed rule with no fitting: the number of "worsened" flags. Checks 1, 2 and 5 are
  given double weight when they match the task's concern (duplication → 1, complexity → 5,
  modularity or api_design → 2 and 4).
- **Dev tasks:** used only to check that the tools run and to fix thresholds. They do not choose the
  checks.
- **Primary (test tasks):**
  - paired concordance difference against the V6 file score on the same pairs;
  - conditional logit with V6's size covariates, score per within-task SD.
  - Readings as in E2: "better", "size-robust but not better", "no gain".
- **Secondary:**
  - each check alone and by concern;
  - H9's share of added lines;
  - V6b subsets;
  - deterministic score and LLM score together (does the LLM add anything beyond the checks?).

### T2: can the grader verify a cleanup? (H10; about US$5–15 and 30 minutes of the user's time)

- **Sample:** 30 GoodCodeBench after files from approved runs, in languages with local tooling
  (TypeScript, Python, Go, Rust; drawn with a fixed seed).
- **Cleanup:** an agent (Claude, fresh context) is asked to remove duplication, dead code and needless
  code without changing behaviour. Only edits that keep the public names and still parse are kept;
  tests run where the language allows.
- **Measured for each file:**
  - lines removed;
  - T1's deterministic checks before and after;
  - the production score change;
  - the same file's E1-style mechanical split as a control.
- **Blind check:** the user judges 20 pairs (original vs cleanup, order shuffled), answering which is
  easier to maintain.
- **Readings:**
  - **H10 supported:** the cleanup's score gain is not larger than the split's, while the checks and
    the user prefer the cleanup.
  - **H10 refuted:** the cleanup's gain is clearly larger, and the grader agrees with the user.

### T3: prose rules vs enforced rules vs in-task cleanup (H11, H12; after T1; Mac about 6–7 hours)

- **Harness:** the MergeReady pilot's 6 tasks (starlette, black, sqlglot, pydantic, vue, vite),
  Claude Code, the same judges, 30 runs an arm. This harness already runs on the Mac; a GoodCodeBench
  agent harness would have to be built first.
- **Rules:** 5 rules that can be written both as prose and as a check, taken from T1's checks (no
  duplicated blocks, no unused new symbols, no leftover references, stay within scope, no added
  complexity above a threshold).
- **Arms:**
  - A no rules, B rules in prose plus the MergeGrade score loop: reused from the pilot;
  - R the 5 rules in CLAUDE.md only;
  - L the same 5 rules as a check the agent must pass before finishing, new violations in changed
    code only, at most 3 rounds;
  - M a hook that, each time added lines pass a threshold, asks the agent to delete what the task
    does not need.
- **Measured:** violations (deterministic) and the share of added lines as primary; an arm that loses
  more than 10 points of solve rate against A is out. Secondary: merge-ready, code-review full marks,
  out-of-scope files, MergeGrade score, cost and time.
- **Readings:** R ≈ A and L below both supports H11; M adding less than B with the solve rate kept
  supports H12.
- **Why it matters:** this is the blind ablation practitioners recommend but have not published. If
  MergeGrade can run it, that is the "did the fix work" measurement.

### T4: the cost of the next change (H13; after T3)

- On each solved T3 run's final code, a fresh agent gets one follow-up task per repository (the
  repository's next real PR touching the same code, with hidden tests). Measured as in X1: input
  tokens, turns, success. Preregistered after T3's results.

### Order and dependencies

- **T1 first.** It costs nothing, uses data we have, and defines the checks that T2 and T3 reuse.
- **T2 second.** It decides whether our LLM grader has a role in verifying cleanups, or whether
  deterministic evidence must carry it.
- **T3 third.** It is the most expensive and needs T1's checks; it runs on the user's "승인".
- **T4 last**, designed from T3's results.
- **Open, not covered here:** V6e (score every file a patch touches). E2 is closed (results-e2.md).
