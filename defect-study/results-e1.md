# E1 results: can a rubric reviewer catch defects in a diff? (2026-12-08)

Preregistered in `PREREGISTRATION.md` ("E1/E2/E5", "G2 and G3", "G2/G3 freeze", "E1 scoring
amendment 1"). Run record: `runs/2026-12-07-e1.md`.

## Gate on the scoring: passed

The second audit of 30 scoring decisions agreed **30/30 (100%, Wilson 95% interval 89–100%)**,
against the ≥ 90% gate. It covered 12 Claude decisions (12/12) and 18 Clef decisions (18/18). The
second reader was Aside, an AI assistant, run by the owner (`e1-audit30b.csv`). The first audit
(24/30) failed on Clef's category-only findings and led to the strict rule, before any test result
was read.

## G2 test (injected defects, 130 pairs from 13 repositories): primary for E1

| Reviewer | Paired accuracy | Wilson 95% | Repository cluster bootstrap 95% | Detection | Quiet at site (clean) | Findings per clean version | Cost per review |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Claude (`claude-opus-5-5`), prompt v2** | **118/130 (90.8%)** | 84.6–94.6% | 85.4–94.4% | 122/130 | 126/130 | 0.15 | US$0.033 |
| Clef (`@cf/cloudflare/clef`), prompt v3 | 0/130 (0%) | 0–2.9% | 0–0% | 0/130 | 118/130 | 1.72 | US$0.014 |

- **Reading for G2:** Claude v2 passes the G2 gate (≥ 70%). Clef v3 is below the stop line (< 55%)
  after three prompt versions.
- Clef answers only scored or yes/no questions, so its findings carry no cause beyond a category
  label. Under the strict rule such a finding is never a hit, so Clef's G2 score is 0 by
  construction. Its *location* signal is real (see the run record), but it does not name causes.
- **Claude v2 by operator (correct/pairs):**

  | Operator | Correct |
  | --- | --- |
  | boolean | 25/26 |
  | swapArgs | 10/10 |
  | negate | 24/25 |
  | wrongVar | 25/27 |
  | constant | 21/24 |
  | boundary | 4/5 |
  | await | 4/4 |
  | guard | 4/8 |
  | swallow | 1/1 |

  Removed null guards are its weakest case.
- About 5% of G2 mutants are not valid defects (G2 check 3: 38/40), so these figures may slightly
  understate accuracy on valid defects.

## G3 (real defects as before/after pairs, secondary, no threshold)

| Reviewer | Test (8 pairs) | Dev (7 pairs) | Detection (test) | Findings per clean version (test) |
| --- | --- | --- | --- | --- |
| Claude v2 | 0/8 | 0/7 | 0/8 | 0.25 |
| Clef v3 | 0/8 | 0/7 | 0/8 | 2.00 |

Neither reviewer pointed to the real defect site with the right cause in any of the 15 pairs.
Claude, which finds 94% of the injected defects (122/130), found none of these real ones.

- The sample is tiny: the Wilson 95% upper bound is about 32%.
- Two causes are possible: real defects are subtler and depend on context outside the diff, and one
  G3 pair has no site lines.
- Even so, the gap between injected and real defects is the main caution on the G2 result. **G2
  shows that the reviewer recognises planted local mistakes. It does not show that it catches the
  bugs real pull requests introduce.**

## G1 (real bug pull requests) and the two baselines: not yet run

E1's full pass also needs these on the test repositories:
- G1 precision ≥ 0.60 and recall ≥ 0.30;
- beating "largest diffs" and the size-and-activity logistic at the same number of flagged pull
  requests (McNemar, p < 0.05).

The reviewers have not been run on G1's pull requests yet, so **E1 as a whole has no reading yet**.

The G1 caveats stand: 92 bug pull requests on the issue-label fallback, an underpowered sample, and
labels that confirm a real fix but not which pull request caused the bug.

## Spend

US$29.01 of the US$150 cap: Clef 7.55, Claude reviews 17.80, scoring 3.66.
