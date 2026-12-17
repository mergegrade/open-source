# S3b: how to read the results

Numbers: `results-s3b.md`, `results-s3b.json` (by `s3b_analyze.py`) and `results-s3b-posthoc.md`
(after the fact). Rules: `PREREGISTRATION-S3B.md`. Internal record; any public use is the owner's
decision.

## What was run (2026-12-17, 16:15 to 18:05 KST)

- The walk of S3 continued after the repositories S3 had screened (js 196, py 157): 1,632 PRs of
  279 further repositories screened, 739 kept; the first 60 js and 40 py repositories to qualify,
  400 PRs. No repository of S3's screen comes up again; S3's sample files are unchanged.
- The runner's two new columns were committed (`eb7188f`) before the sample existed (`8a98d24`) and
  before any grading (`bd3614b`). `gate` equals `gate_new` times `gate_changed` on every row.
- 393 of 400 graded; 7 `error`, not re-run (4 files the engine refused as too large, 1 PR GitHub no
  longer serves, 2 PRs with Java files that need a tool this Mac does not have). 99 repositories
  keep at least one pair (387 pairs with a gate result on both sides).
- Cost about US$3.8 (stop was US$10), about 2 hours.

## Verdict: holds, size control not readable

| | S3 (100 test repositories) | S3b (new sample) |
|---|---|---|
| gate, decided share | 63.4% (53.5 to 73.4), 164 pairs | **66.3% (55.2 to 76.3), 163 pairs** |
| gate among size-matched pairs | 21 of 32 (65.6%) | 13 of 19 (68.4%) |
| registered verdict | separates beyond size (a lead) | **holds, size control not readable** (19 decided size-matched pairs; 20 were needed) |
| PR score | 48.7% (42.2 to 55.1) | 48.1% (41.0 to 55.0) |
| changed lines | 60.4% (54.2 to 66.8) | 57.0% (51.0 to 62.8) |
| lowest change of an existing file | 56.2% (50.3 to 62.3) | 60.5% (53.1 to 67.8) |

By the table written before the data: **"agrees, not separable from size"; no product change from
this alone.** The rule is applied as written: 19 is under 20, whatever the 19 show.

## Reading (mine)

1. **The gate's agreement with merge decisions repeated** on new repositories: about two decided
   pairs in three, both times, with the lower bound above 50%. Merged PRs passed the gate in 48.0%
   and closed ones in 33.5% (S3: 50.0% and 38.1%).
2. **Whether that is more than size is not settled by the registered check.** The size-matched
   pairs point the same way in both samples (34 of 51 together) but the new sample alone had one
   pair too few. And the gate is tied to size: it fails larger PRs more (more files, more chances
   to miss a bar). Among the pairs where the merged PR is the larger one, the gate sided with the
   closed PR more often than not (24 to 36).
3. **After the fact** (`results-s3b-posthoc.md`): in three decided pairs of four the gate picks the
   smaller PR. It picks it more often when the smaller PR is the merged one (81.6%) than when it is
   the closed one (60.0%); the difference is +21.6 points (+2.1 to +40.6) here, +15.0 (−3.4 to
   +33.9) in S3, +18.2 (+5.0 to +31.7) together. So the gate seems to carry something beyond size,
   but this check was chosen after seeing the data and is a pointer only.
4. **The half of the gate that agrees is "a changed file did not fall under its own score"**
   (`gate_changed` 62.1%, 51.6 to 72.1) rather than "a new file reaches its bar" (`gate_new` 54.5%,
   42.5 to 66.2). Beside the verdict; one sample.
5. **The PR score did not point at the merged PR, a second time** (48.1%). That part of S3 is now
   seen twice on separate repositories.
6. Changed lines fell short of its own bar this time (57.0%); the direction is the same.

## What can be said after S3 and S3b

- Supported: in agent PRs of these repositories, PRs that pass the gate are merged somewhat more
  often than PRs that fail it (seen twice). Not supported: that the PR score tells merged from
  closed (not seen, twice). Not established: that the gate's agreement is separate from PR size.
- Nothing here is about bugs, cost or maintainability as such.

## Limits

Those of S3 (who merges, why PRs are closed, the reconstructed first commit, one dataset). The
second sample comes from the same dataset and repeats its biases. The pooled row of
`results-s3b.md` is a summary and includes the sample that produced the lead.
