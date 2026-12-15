# H23 observational check and the H27 ceiling (preregistration)

2026-12-15. Written before any file of the sample was drawn or measured. The owner approved it on
2026-12-15 11:00 KST ("start steps 1 and 2"). Cloud only, no model calls, no cost.

## H23: do new files look like the files beside them?

H23 says an agent (and a person) writes new code after the code around it, more than after written
rules, so cleaning the files that get imitated would improve what is written later. R5 pointed that
way: with the rules deleted from the documents, agents still rarely broke them (6 of 30 changes).

This check is the cheap gate before any intervention: **within a repository, does the complexity of
a new source file go with the complexity of the files already in its directory, beyond what the
repository's own level explains?** If not, H23 has little to stand on and its arm is left out of
the later sequence experiment.

### Sample

- Repositories: the 17 JS/TS clones kept from V4 (`REPOS` in `h23_collect.py`). Python clones are
  left out: the per-function measure for Python needs a library this environment does not have.
- Units: source files (`.ts .tsx .js .jsx .mjs .cjs`) added on the default branch (first parent,
  merges read against their first parent) since 2026-01-01, outside tests, fixtures, docs, examples,
  build output, generated code and `.d.ts`, `.config.`, `.min.` files (`EXCLUDE`).
- Per repository the candidates are shuffled (seed 20261220 with the repository's name) and taken
  in that order until 60 are kept, at most 3 from one commit. A unit is kept when the new file has
  30 lines or more and its directory held 3 or more source files in the parent commit.
- Neighbours: up to 10 of those files (seeded), as they were in the parent commit. Placebo: as many
  source files from other directories of the same repository, same commit (seeded).
- Before this file was committed, only the number of candidate paths per repository was looked at
  (12 to 11,026), and the scripts were tried on mergegrade-app, which is not in the sample.

### Measure

`h23-measure.mjs` lints each file version in memory with the analyzer's parser set-up
(mergegrade-analyzer, the function-counting rule and sonarjs cognitive complexity at threshold 0).
A file's value is `log(1 + sum of cognitive complexity / number of functions)`; files with no
function, files that do not parse and files over 400,000 bytes have none. A unit enters the analysis
when the new file and at least 3 neighbours and 3 placebo files have a value.

### Analysis and verdict (`h23_analyze.py`)

y = the new file's value, x = median of its neighbours, z = median of its placebo files,
size = log(lines of the new file). Each repository's mean is taken out of all four, they are
standardised, and y is regressed on x, z and size. Intervals: percentile bootstrap over
repositories, 2,000 draws, seed 20261220.

1. Fewer than 200 units or fewer than 8 repositories: **none**.
2. Coefficient of x at least 0.15, its 95% interval above 0, and the interval of (x − z) above 0:
   **follows the neighbours**.
3. Upper end of the interval of x below 0.15: **no association of that size**.
4. Otherwise **not shown**.

Only "follows the neighbours" keeps H23 in the sequence experiment on this evidence.

Secondary, no verdict: the same model with the highest complexity of a function in place of the
mean; the same model on commits that carry an agent's co-author trailer (`AGENT`).

### What a pass would and would not mean

A pass is necessary for H23 and far from enough. The same people write a directory's old and new
files, and a hard problem (a parser, a layout engine) makes all its files complex whoever writes
them. The check cannot tell imitation from either. The placebo term only takes out what the whole
repository shares. Whether cleaning neighbours changes what an agent writes is for the experiment.

## H27: how much could checks of written rules gain? (a reading rule on numbers already known)

H27 says turning a repository's written, machine-checkable rules into checks on new code removes
those violations. No new measurement: the three numbers below are already in this branch. **H27 is
set aside when all three hold**, because then little is left for a check to remove on ordinary
changes:

| question | source | number | set aside when |
|---|---|---|---|
| What share of confirmed maintainability rules can a program check? | R2 Amendment 1 | 200 of 1,057 | under 25% |
| How often does new code break the repository's own checkable rules after they were written? | R4b, median repository | 0.20 lines per 1,000 added | under 1 |
| How often does an agent break a confirmed rule on a small task with no rules in the documents? | R5, without the rules | 7 in 30 changes | under 0.5 per change |

The numbers are known, so this is not a test; it records the rule the decision follows. H27 can
come back for tasks chosen because rules bite (large changes, new files).

## Files

Committed: this file, `h23_collect.py`, `h23-measure.mjs`, `h23_analyze.py`, `test_h23.py`; then
`h23-units.csv`, `h23-versions.jsonl` (paths and commit ids), `h23-measures.csv` (numbers) and the
results. No source text.
