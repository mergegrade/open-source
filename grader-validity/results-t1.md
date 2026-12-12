# T1 results: deterministic checks do not separate approved from rejected patches; three of them point the wrong way

As preregistered in `T1-PREREGISTRATION.md` (commit 341e047, before any check value). Local only,
no engine call, US$0.
- Dev tasks: 199 runs. No implementation error was found, so the code was not changed after the
  dev run.
- Test tasks: 962 runs, 76 informative tasks, 2,463 within-task pairs, 0 errors.

**Readings by the preregistered rules: H8 "no gain", H9 "no gain".**

## Primary (test tasks)

| score | concordance (95% CI) | V6 file score, same pairs | minus file (95% CI) | beyond size: OR per SD (95% CI) | reading |
|---|---|---|---|---|---|
| **H8** count of "worse" flags | **48.7%** (45.0–52.1) | 61.2% (56.3–66.1) | −12.5 points (−19.0 to −6.5): worse | 1.04 (0.90–1.21): fail | no gain |
| **H9** share of added lines | **55.0%** (49.3–60.9) | 61.2% | −6.2 points (−13.6 to +1.5): worse | 1.18 (1.003–1.38): under the 1.25 bar | no gain |

On the same runs, the V6 file score's own beyond-size OR is 1.14 (0.93–1.39).

## Secondary (no decision)

- **Each check alone** (higher concordance = "fewer flags goes with approval"):

| check | runs flagged | concordance (95% CI) |
|---|---|---|
| cc: decision points added | 21% | **56.6%** (51.9–61.6) |
| dup: duplicate code added | 24% | 49.6% (46.5–52.4) |
| leftover: removed definitions still referenced | 19% | 47.4% (45.0–49.7) |
| unused: new definitions not used | 18% | 46.5% (43.5–49.2) |
| scope: files outside the reviewed file and tests | 77% | **44.0%** (39.9–47.9) |

  Three checks point the wrong way: approved patches touch more files outside the reviewed file,
  leave more removed names visible and add more definitions that nothing visible uses. Only added
  complexity points the expected way.
- **By concern:** matching the check to the review's concern does not help.
  - duplication tasks: dup 48.5%
  - complexity tasks: cc 58.1%
  - modularity tasks: scope 45.5%, leftover 48.4%
  - api_design tasks: leftover 49.7%, unused 47.3%
  - H8 is 45–51% in every major concern; the V6 file score is 61–65%.
- **V6b subsets:** H8 is below the file score in every subset.
  - unanimous: 43.1% vs 61.9%
  - no behaviour flag: 41.2% vs 65.8%
  - single-file patches: 49.0% vs 63.5%
- **Does one add to the other?** No, in either direction (size-adjusted conditional logit).
  - V6 file score added to H8: p = 0.19
  - H8 added to the V6 file score: p = 0.57
- **Size:** within a task, H8 rises with patch size (Spearman 0.26 with log1p changed lines, 0.11 with
  log after lines).
- **By language:** H8 is between 42% and 55% in every language with at least 25 runs.

## What this means

1. **H8 is refuted on this benchmark.** Simple checks that need no build do not tell approved from
   rejected fixes. Matching them to the review's concern does not help either. They are no better
   than chance and clearly worse than the LLM whole-file score.
2. **Some practitioner rules point the wrong way here.**
   - The tasks are structural reviews: modularity, API design, duplication and complexity.
   - For these, a complete fix usually changes the callers and other files. So "touched files
     outside the reviewed file" goes with *approval* (44% concordance means more files, more often
     approved).
   - The same likely explains the leftover and unused checks. They see only the patch and the
     reviewed file, so a complete fix that moves or adds code shows more removed and new names.
   - "Stay in scope" is a good rule for small edits. As a fixed count for refactoring tasks, it
     penalises the complete fix.
3. **H9 points the expected way but is weak.**
   - Patches with a higher share of added lines are rejected somewhat more often, beyond size
     (OR 1.18, CI just above 1).
   - It is under the preregistered bar and does not beat the file score. It is a small signal, not a
     grader.
4. **Added complexity is the only check with a signal (56.6%)**, about the level of the static
   baselines in V6.
5. **For the plan:**
   - T2 and T3 planned to reuse these checks as their rules. That needs rethinking.
     - "No changes out of scope" and "no unused new symbols", measured from the patch alone,
       penalise good refactors on this kind of task.
     - In T3 they would need to be "new violations in changed code" checks with a whole-repository
       view, not patch-only counts.
   - Within T1's limits: what separates good from bad patches here is the completeness and
     correctness of the change. That needs the repository (build, references, tests), not
     patch-only heuristics.

## Limits

- **Patch-only view:** checks b and c see the reviewed file whole and other files only through the
  patch, so a use elsewhere in the repository is invisible. A build- and repository-aware version
  might behave differently.
- **Approximate definitions:** the definition rule is approximate. For example, C++ macros called on
  a removed line can be counted as definitions.
- **Benchmark:** GoodCodeBench labels come from three LLM judges against a reference fix. The tasks
  are structural reviews, not everyday feature work.

Files: `t1-checks.csv` (numbers per run, no source), `results-t1.json`.
