# T2 results: the grader credits a light cleanup and a mechanical split about the same

As preregistered in `T2-PREREGISTRATION.md` (commit 90097bc, before any cleanup or T2 score).
- **Engine:** local `wrangler dev` on mergegrade-app `main` 7e9b032. The engine check matched: 10 of
  10 rescored originals were identical to E1's production scores (difference 0.0).
- **Cleanups:** 30 of 30 valid on the first attempt. Each parses, exports the same names and differs
  from the original.
- **Cost:** the engine used 172k input tokens, about US$0.04. The cleanups ran on the subscription
  (`claude -p`).

**Reading by the preregistered rule: H10 inconclusive.** The cleanup's rise and the split's rise
are about the same size, and the CI of their difference includes 0.

## Primary (30 files, 0–100 score)

| | mean change from the original | 95% CI |
|---|---|---|
| cleanup (one file) | **+1.34** | +0.99 to +1.73 |
| mechanical split (E1 S1, line-weighted over the two files) | **+1.26** | +0.65 to +1.86 |
| **D = cleanup − split** | **+0.08** | −0.53 to +0.70 |

## Secondary (no decision)

- **What the cleanups did: little.** They are conservative.
  - Lines removed: mean 5% (CI 3–8%), median 2.8%, at most 32%.
  - None of the 30 files had a duplicated 50-token window to begin with.
  - Single-use definitions fell by 0.07 per file on average.
- **Which criteria rose for the cleanup:**
  - dead_code +0.26 (CI 0.16–0.37) and analysability +0.09 (0.06–0.11), on the 1–5 scale;
  - every other criterion +0.01 to +0.06.

  The split's rise in E1 came mostly from analysability.
- **What the cleanup's score change follows** (all not significant, 30 files):
  - lines removed: Spearman 0.26 (p 0.17);
  - unused definitions removed: −0.24 (p 0.20);
  - duplicates removed: no variation to test.

## What this means

1. **The grader notices a real cleanup, but for the right reason only in part.**
   - Removing dead and needless code raised the dead-code criterion, which is what it should do.
   - The total gain (+1.3) is the same as the gain from cutting the file in half with no
     improvement at all (+1.3).
   - On the score alone, a user cannot tell "cleaned it up" from "split it".
2. **The test is weaker than planned because the cleanups were light.** The files are real merged
   pull-request code, without obvious duplication, and the model changed about 3% of lines. A
   stronger cleanup (larger removals) might separate further. As run, the prediction "no more than
   the split" holds in the point estimate, but the CI does not rule out a gain of up to 0.7 points.
3. **Human judgement:** pending.

## Blind human judgement (pending)

- **Pairs:** 20 pairs (cleanup vs split), A/B in a seeded order.
- **Answer key:** `~/Programming/e1-data/t2/key.json`, SHA-256
  `d662b1edb3f2162a89d2139c767a7080da280634d3a20f679597dd8769c97012`. It was committed before the
  page was sent.
- **Once the answers arrive:** the user's preferences and the grader's agreement with them are added
  here.

Files: `t2-cleanups.csv` (statuses and counts), `t2-scores.jsonl` (scores only), `results-t2.json`.
