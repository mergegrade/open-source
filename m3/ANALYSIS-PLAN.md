# M3 analysis plan: agent PRs vs human PRs (equivalence)

Committed on 2026-12-15 (KST), **before** the last 24 fork PRs are opened (12/15: 20, 12/16: 4).
At this point 170 of 200 PRs had been graded and an interim tally had been looked at
(82 complete pairs; delta mean difference about +0.3 points, PR score mean difference about +1.8 points).
The margins below were chosen by the project owner after seeing that interim tally, and before the
remaining 12 pairs exist. That is stated here so readers can weigh it.

Data: `pairs.tsv`, `fork-prs.tsv` (branch `claude/m3-candidates`) and a grading export from the
production database (`results.csv`, query in [`export.sql`](export.sql)). Code: [`analyze.py`](analyze.py),
tests [`test_analyze.py`](test_analyze.py) (`python3 -m unittest m3/test_analyze.py`).

## Units and inclusion

- One PR = one row of `fork-prs.tsv` (withdrawn PRs in `fork-prs-withdrawn.tsv` are not used).
- Its grade = the latest `runs` row with `kind='pr'`, `status='done'` for that fork and PR number.
  `score` = the PR score; `delta` = `summary_json.delta` (score of the changed files after the PR
  minus before it).
- A pair (`match_id`) is used for a metric only when both PRs have that metric. PRs that ended
  `skipped` (no gradeable files) or have no `delta` are listed with the reason and left out.

## Primary analysis (decided 2026-12-15 by the owner)

For each complete pair, `d = agent − human`.

| Metric | Margin | Test |
|---|---|---|
| **P1. delta** (main M3 metric) | ±1 point | TOST, α = 0.05 each side: 90% t-interval of mean `d` inside (−1, +1) |
| **P2. PR score** | ±5 points | TOST, α = 0.05: 90% t-interval of mean `d` inside (−5, +5) |

Verdict per metric:

- **equivalent**: the 90% interval lies inside the margin and the 95% interval includes 0.
- **different**: the 95% interval excludes 0 and the 90% interval is not inside the margin.
- **equivalent, small difference**: the 90% interval lies inside the margin and the 95% interval
  excludes 0.
- **inconclusive**: anything else.

No multiplicity correction: P1 and P2 answer separate questions and are reported side by side.

## Secondary (reported, no verdict)

1. Repository-level: mean `d` per repository, then a t-interval over repositories (n = 10), and
   leave-one-repository-out intervals for P1 and P2.
2. Sensitivity: without `epam/ketcher` (largest deltas) and without `mlflow/mlflow` (fewest pairs).
3. Sign counts: pairs where agent > human, < human, tied.
4. Tails: PRs with `delta ≤ −2` and `delta ≥ +2`, and `≤ −1` / `≥ +1`, per side (counts only).
5. By bot (`devin-ai-integration`, `claude`, `copilot-swe-agent`): mean `d` and n. Each repository
   has essentially one bot, so this is a repository comparison, not a bot comparison.
6. Grades A–F per side.

## Wording rules for any write-up

- "Merged PRs in these 10 repositories", never "AI code" in general (reviewed PRs only; human PRs may
  include unmarked AI help).
- MergeGrade scores did not predict later bug fixes once size was controlled (M2, M2b, H6), so M3
  speaks about maintainability scores only.
