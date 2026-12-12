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
3. **Outside judgement (Grok, not a human, amendment 1):** Grok picked the cleanup in all 20
   pairs and agreed with the grader's preference in only 7 of 20. But in 19 of 20 reasons it
   pointed to the split's file structure, mostly circular imports. So it likely recognised the
   split, and this says more about how visible a mechanical split is than about cleanup quality.

## Blind outside judgement: Grok (amendment 1; a reference point, no decision)

The owner could not judge the pairs, so `T2-AMENDMENT-1.md` (471ab50, pushed before any answers)
moved the judging to a Grok model. The owner ran it. The model name was not given, so it is
recorded as "Grok (model not stated)". The 20 pairs went out in 8 bundles, each in a new
conversation.
- **Pairs:** the same 20 pairs and A/B order as the judging page.
- **Answer key:** `key.json`, SHA-256 `d662b1ed…7c97012`, checked unchanged before scoring.
- **Answers:** `1A 2B 3B 4B 5A 6A 7B 8A 9B 10A 11B 12B 13B 14A 15B 16B 17A 18B 19A 20B`.
  The reasons are in `t2-grok-reasons.txt`.

| measure | result |
|---|---|
| Grok picks the cleanup | **20 of 20** (two-sided sign test p = 1.9×10⁻⁶) |
| Grok picks the split | 0 |
| "=" | 0 |
| Grok agrees with MergeGrade's preference (the side whose score rose more) | **7 of 20 (35%)**, p = 0.26 against 50% |

The grader had no ties, so it preferred the split in 13 of the 20 pairs.

**Blinding check: failed, as far as the reasons show.**
- **Circular imports:** 15 of 20 reasons name a circular import or cycle between the two files.
  The mechanical split from E1 S1 makes each part import from the other.
- **File structure:** 18 of 20 name some trace of the split: a circular import, "artificial
  split", a second file full of unused imports, or a `_part` file. A 19th (pair 2) prefers the
  side that keeps things "in a single file".
- **Code content alone:** only pair 4's reason is about content and nothing else (an extracted
  duplicate). 9 of 20 reasons also name a content change, such as a removed duplicate or a simpler
  control flow.

**Reading.** The page could not hide which side was the split: the split leaves two files, a
circular import and a block of unused imports. Grok rejected the split on those traces. So 20 of 20
says "a mechanical split looks worse than a single file". It does not show that the cleanup itself
was better. On that narrower point, the judge and the grader point opposite ways: the grader rated
the split as high as or higher than the cleanup (13 of 20 pairs) despite the circular import. This
fits E1, where the split raised analysability. It comes from an LLM judge that may share the
grader's blind spots or have its own (H6), so it decides nothing.

Files: `t2-cleanups.csv` (statuses and counts), `t2-scores.jsonl` (scores only), `results-t2.json`.
