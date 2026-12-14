# R2 Amendment 1: Aside labels every quoted rule

Written 2026-12-14, after the R2 result and before any of the labels below exist.
Approved by the project owner the same day ("Aside로 전체 재확인 후 판정").

## Why

The preregistered precision check did not pass: Aside called 32 of 40 quoted rules
maintainability (80%, bar 85%). By `PREREGISTRATION-R2-R3A.md` the labeller's result is
not used, so R2 has no verdict and the R3 A row that depends on it has none either.
That verdict stays as it is. This amendment adds a second, stricter count.

## What is known at the time of writing

This is a post hoc change and is reported as one. Already seen: the labeller-only share
(group A repositories with a maintainability rule in agent instruction files) is
97 / 149 = 65.1%; the eight rules Aside did not call maintainability were mostly
project-specific code rules; scaled by 80% precision the expected share is about 63%.
The amended verdict is therefore expected to come out as "carry". It is shown beside
the original "none", never in place of it.

## Procedure

- Items: all 1,167 quoted rules in `r2-rules.jsonl` (commit e029456), including the 40 of
  the first check. Order shuffled with seed 20261215, batches of 100 (`r2_reaudit.py draw`
  writes `r2-reaudit-items.csv`, committed with this file).
- Labeller: Aside (`aside exec --agent claude-code`), one call per batch, with the same
  five category definitions and the same instructions as the first check
  (`r2_audit.DEFINITIONS`): no label, no criterion, no document name, no tools.
- A batch whose answer does not give a category for every item is asked once more and
  the second answer is used whole. Items still without a category count as not
  maintainability. Answers are parsed by the first check's parser and written unedited
  to `r2-reaudit-result.csv`. Raw answers stay on the Mac.
- A rule is **confirmed** when the labeller quoted it as a maintainability rule and Aside
  puts it in the maintainability category.

## Measures and verdict

- Primary (amended): the share of group A repositories whose agent instruction files hold
  at least one confirmed rule. Bar unchanged: 50% or more, with the lower end of the
  Wilson 95% interval at 40% or more.
- When Aside gives no category for more than 5% of the rules, there is no amended verdict.
- Secondary, on confirmed rules: contributing guides and style guides; confirmed share by
  criterion; checkable confirmed rules and the repositories that have one (the input to
  R4b; "checkable" stays the first labeller's call); placement in group A repositories
  with both kinds.
- R3 A (amended): "documents without a quality gate" when half or more of the
  repositories with at least one confirmed rule are below level 2; reported with the share
  that has no maintainability gate and no AI review.
- Test-retest: the 40 rules of the first check are labelled by Aside twice. Reported: how
  many get the same category and how many stay on the same side of maintainability. No bar.
- Reading: 30 confirmed and 30 rejected rules, drawn with seed 20261215, are read in the
  cloud thread and described (what kind of rule was rejected, whether any confirmed rule
  is clearly not about maintainability). No bar.

## Limits

- Both labellers are AI models and can share a bias; agreement between them is not truth.
- Requiring both to agree removes rules that either doubts, so the confirmed share errs
  low for precision reasons, while rules both missed stay missed (recall check: 0 of 20).
- Tallies in the other categories are not re-labelled.
