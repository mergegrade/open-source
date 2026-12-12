# M results: group scoring works, the moved-code detector is not precise enough on real PRs

As preregistered in `M-PREREGISTRATION.md` (commit da9a5c9, before any step ran on E1, T2, the C3
pull requests or GoodCodeBench). Data: `m-variants.csv`, `m-detect.csv`, `m-prs.csv`,
`m-moves.csv`, `m-review.csv`, `m-gcb.csv`, `m-scores.jsonl`; analysis `results-m.json`
(`python3 m_analyze.py`).

- **Engine:** local `wrangler dev` on mergegrade-app `main` 57f6eff (no change under `src/scoring`
  since T2's engine). Its local D1 needed the migrations applied first (`--local`); nothing remote
  except the Workers AI binding was used. **Engine check passed:** the first 10 E1 originals scored
  exactly E1's production scores (10 of 10, difference 0.0).
- **Cost:** 869k input tokens, about **US$0.21** at V6's rate (cap US$3).
- **Variants:** CS 30 of 30, S1N 47 (2 failed, 11 skipped because S1 skips the file), S1P 47.

**Reading by the preregistered rule:**
- **Moved-code signal: not valid.** M1 passes, M2 fails (59% of flagged real-PR moves are true moves).
- **Group scoring: valid.** M3 and M4 pass. **M5 (H10): the cleanup now beats the split** as a group.

Per the decision rule the detector is not tuned on this sample; a changed detector needs an amendment
and a fresh sample.

## Primary

| test | result | bar | verdict |
|---|---|---|---|
| **M1** split-out found on E1 S1 | **46 / 47 = 97.9%** (Wilson 88.9–99.6%); 0 flags on N1 (60), N2 (49), P1 (60), T2 cleanups (30) | ≥ 95%, 0 control flags | **pass** |
| **M2** flagged real-PR moves that are true moves | **89 / 150 = 59.3%** (Wilson 51.3–66.9%) | ≥ 95%, lower bound ≥ 90% | **fail** |
| **M3** S1 group − original (47 files) | **−0.13** (90% CI −0.32 to +0.04) | mean within ±0.5, 90% CI inside ±1.0 | **pass** |
| **M4** CS group − cleanup alone (30 files) | **−0.34** (90% CI −0.65 to −0.04) | same | **pass** |
| **M5** cleanup − S1 group (T2's 30 files) | **+1.54** (95% CI +1.09 to +2.02) | 95% CI lower bound > 0 | **pass** |

Today's line-weighted rise for the same S1 files was +1.49 (E1). Scored as one group the split earns
nothing (−0.13), while T2's cleanup keeps its +1.34 gain, so the two now separate (T2's D was +0.08).

## M2: what the false flags were

150 moves were flagged in 31 of the 600 PRs, all reviewed (`m-review.csv`, read at each PR's base
and head). The 61 false ones come from 5 PRs:

- **oh-my-openagent#16601 (33) and #16578 (1):** built, minified bundles. Each changed "line" is 80k–
  900k characters that the PR regenerated; the shared library code inside two bundles matched. No
  line removed from one file appears among the other's added lines.
- **nginx-proxy-manager#6029 (18):** every modal's `<Formik>` wrapper was replaced by `<FormModal>`,
  so each modal's body was removed and re-added one level shallower in the **same** file. The
  boilerplate common to the modals matched between them, flagged in both directions.
- **dsh-our-free-model#1194, #1188 (4), lobehub#24884 (1):** same pattern: code edited in place, with
  boilerplate shared by both files.
- **OpenMAIC#2522 (4):** test boilerplate (`startLoopback`, redirect and error-body tests) deleted in
  one test file and rewritten in another that already had the same pattern at base.

The 89 true moves include one large real split (odysseus#7425: `galleryEditor.js`, 10,199 lines
removed, into 49 `static/js/editor/*` modules) and smaller extractions (e.g. drawio-desktop's
`electron.js` → `pdf-xml.js`, orca's import resolver, pi's `signInMake`).

The verdict reads "true" as "code moved from A to B". Read literally ("the same lines were removed
from A and added to B"), the in-place edits above (nginx, dsh, lobehub, OpenMAIC: 27) would count as
true: 116 / 150 = 77%, still a fail. The review was done by the agent that wrote the detector, a
stated limit.

Two failure patterns are clear for a later amendment, not applied here: (1) the same text re-added
in A itself is not a move; (2) generated or minified files. Both need a fresh sample.

## Secondary (no decision)

- **Recall on harder splits:** S1N (reformatted, then split) 55%; S1P (split, then the moved names
  renamed) 6%; CS (cleanup, then split) 77%. S1 on the 35 mutual splits 34 / 35, on the 12 one-way
  12 / 12. A rename of the moved code defeats the detector.
- **S1 per file:** today's line-weighted change minus the group change +1.62 (CI +1.12 to +2.11);
  group change minus N2's (reorder) change +0.16 (CI −0.22 to +0.54), i.e. the group scores like a
  reordered file.
- **Real PRs flagged:** 31 / 600 = 5.2% (Wilson 3.7–7.2%); with a split-out 11 / 600 = 1.8%.
  JavaScript 3.0%, Python 4.5%, TypeScript 8.0%. All 600 PRs ran (none `too_large`).
- **Real-PR effect:** 15 split-out groups (A with its new files); 13 scored, 2 errors not fixed:
  odysseus#7425 (`fetch failed`: its group file joins 49 modules) and pi#13022 (A was renamed, so
  its base path does not exist). Today's line-weighted change against A at base **+2.07**, the group
  **−2.35**, difference **+4.42** (CI +2.74 to +6.05). On real PRs too, splitting raises today's score.
- **GoodCodeBench (exploratory):** 192 of 1,258 patches flagged (138 moved code out of the reviewed
  file). Approved share 53% when flagged, 47% when not. V6 within-task pair agreement 64% when either
  run moved code, 61% when neither.

## What this means

- Scoring the files a split touched as one virtual file removes the split's gain and keeps a real
  cleanup's gain. That is the fix for E1's finding, **if** the split can be found.
- The detector finds E1's mechanical splits, but on real PRs 4 in 10 of its flags are wrong. Used to
  group files for scoring or to show a "moved code" line, it would misfire on regenerated bundles
  and on PRs that re-indent many similar files. It also misses a split when the moved names change.
