# E1 results: can a rubric reviewer catch defects in a diff? (2026-12-08)

**Verdict: stop for both reviewers.** Claude passes the injected-defect gate (G2 90.8%) but fails on
real bug pull requests (G1 recall 0.033, precision 0.021) and does not beat size and prior activity.
Clef fails G2.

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

## G1 (real bug pull requests, test repositories): secondary measures and baselines

The frozen Claude v2 reviewer read every labelled, logic-changing pull request of the 17 test
repositories once: 61 bug pull requests (issue-labelled fixes, the preregistered fallback) and 398
clean ones. Clef was not run on G1: it had already stopped on G2, and G1's much larger diffs would
have cost far more than US$5.

A finding is a true positive when it is within ±5 lines of a line the pull request added that a
later fix changed, and the blind strict scorer says its cause matches the fix (issue title and fix
subject).

| Measure | Claude v2 | Preregistered threshold |
| --- | --- | --- |
| Precision (true-positive findings / all findings) | **2/94 = 0.021** | ≥ 0.60 |
| Recall (bug pull requests with a true positive / bug pull requests) | **2/61 = 0.033** | ≥ 0.30 (stop if < 0.15) |
| Clean pull requests with any finding | 25/398 = 6.3% | (reported) |
| Pull requests flagged (any finding) | 52 | |
| Bug pull requests among them | 27/52 (52%; base rate 61/459 = 13%) | |

Only 4 findings fell near a fixed line at all, and the scorer judged 2 of them to name the fix's
cause.

**Baselines at the same number of flagged pull requests (52)**, judged per pull request as correct
when flagged and bug, or not flagged and clean. McNemar's exact test:

| Baseline | Bug pull requests among its 52 | Correct only for the reviewer | Correct only for the baseline | p |
| --- | --- | --- | --- | --- |
| Largest diff first | 22 | 39 | 29 | 0.27 |
| **Logistic: size and prior activity** (log changed lines, log commits on the touched files in the 90 days before; fitted on 178 dev pull requests) | 28 | 27 | 29 | 0.89 |
| Extra, not preregistered: logistic of size, files and insider author | 21 | 42 | 30 | 0.19 |

The reviewer beats neither preregistered baseline. Picking pull requests by size and prior activity
finds as many bug pull requests as the reviewer's flags.

## E1 verdict (preregistered rules)

- **Claude (`claude-opus-5-5`, prompt v2): stop.**
  - It passes the G2 gate (90.8% paired accuracy, ≥ 70%).
  - On real bug pull requests its recall is 0.033, under the stop line of 0.15, and its precision
    is 0.021, under 0.60.
  - It does not beat the size-and-activity baseline (p = 0.89).
- **Clef (`@cf/cloudflare/clef`, prompt v3): stop** on G2 (0%, < 55% after three prompt versions).
- **What this means for MergeGrade:**
  - Reading the diff with D1's five questions makes Claude very good at spotting a planted local
    mistake.
  - It does not locate the defects real pull requests introduce. G2's 91% does not carry over: G3
    0/15, G1 recall 3%.
  - Its pull-request-level flags carry some bug signal (52% of flagged pull requests are bug pull
    requests, against 13%), but no more than size and prior activity already give.
  - **D1 is therefore not adopted as a MergeGrade defect criterion on this evidence.**
- **Limits:**
  - G1's bug labels confirm a real fix but not that this pull request caused it.
  - G1 has 61 bug pull requests in the test repositories, which is underpowered.
  - Real defects often depend on code outside the diff, which the reviewer did not see. Showing only
    the diff is a recorded deviation.
  - These results do not rule out a reviewer that reads the repository context.

## Spend

US$55.73 of the US$150 cap: Clef 7.55, Claude reviews on G2/G3 17.80, Claude reviews on G1 26.71, scoring 3.68.
