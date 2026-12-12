# M amendment 1 results: the amended detector passes M1 and M2, so the moved-code signal is valid

As preregistered in `M-PREREGISTRATION.md`, "Amendment 1" (commit b37a63f). The round-3 sample
(`c3-sample-r3.csv`, `c3-paths-r3.jsonl`) was committed as 22cd350 before the detector ran on any
of it. Data: `m-detect-a1.csv`, `m-prs-a1.csv`, `m-moves-a1.csv`, `m-review-todo-a1.csv`,
`m-review-a1.csv`, `m-prs-a1-old.csv`, `m-moves-a1-old.csv`; analysis `results-m-a1.json`
(`M_TAG=a1 python3 m_analyze.py`). No scoring was run, so there is no model cost.

- **Detector tests:** 14 of 14 pass.
- **Round-3 sample:** 450 merged PRs (150 per language group) from 114 repositories, none of them in
  rounds 1 or 2 (seed 20261220). All 450 ran (status `ok`).

**Reading by the preregistered rule: M1 passes, M2 passes. The moved-code signal is valid.** With
the group scoring that passed in `results-m.md` (M3, M4, M5), the next step under the decision rule
is a product design shown to the user as a mockup before any code.

## Primary

| test | result | bar | verdict |
|---|---|---|---|
| **M1** split-out found on E1 S1 | **46 / 47 = 97.9%**; 0 flags on N1 (60), N2 (49), P1 (60), T2 cleanups (30) | ≥ 95%, 0 control flags | **pass** |
| **M2** flagged round-3 moves that are true moves | **57 / 58 = 98.3%** (Wilson 90.9–99.7%) | ≥ 95%, lower bound ≥ 90% | **pass** |

M1's numbers are the same as before the amendment, case by case: S1 46 / 47, CS 28 flagged (23
split-outs), S1N 38 (26), S1P 17 (3).

The M2 lower bound (90.9%) is close to the bar: with 58 moves reviewed, one more false move would
have failed it.

## M2: the review

58 moves were flagged in 16 of the 450 PRs, all reviewed (`m-review-a1.csv`), read at each PR's
base and head with renames followed. They come mostly from four large refactors:
- GitNexus#4163 (14 moves): the 6,105-line `python.test.ts` was split into conformance files.
- Motrix#2624 (18): helpers duplicated across scripts and tests were moved into shared modules.
- PaddleOCR#18104 (6).
- OpenCLI#2912 (4): `clis/rednote/*` became `clis/xiaohongshu/*`.

The rest are single extractions in astro, prettier, material-ui, dify, agent-skills and others.

**The one false move:** PaddleOCR#18104, `paddleocr/_pipelines/ocr.py` → the new JS package's
`pipelines/ocr/shared.ts`.
- The language-code lists left `ocr.py` for the Python module `_utils/langs.py`; that move is
  counted as true.
- `shared.ts` holds the JS package's own copy of the same lists.
- Read literally, the same tokens were removed from A and added to B, so the strict reading would
  make it 58 / 58. It is counted as false.

**Per-PR precision:** 15 of 16 flagged PRs (93.8%, Wilson 71.7–98.9%) had only true moves.

The review was done by the agent that wrote the detector and the amendment, a stated limit.

## Secondary (no decision)

- **Round-3 flag rates:** 16 / 450 = **3.6%** (Wilson 2.2–5.7%), with a split-out 7 / 450 = 1.6%.
  By group: JavaScript 5.3% (split-out 1.3%), Python 1.3% (1.3%), TypeScript 4.0% (2.0%).
- **Rounds 1–2 rerun with the amended detector** (600 PRs; 24 flagged, 10 with a split-out, before
  31 and 11):
  - Of the 150 moves reviewed before, 42 are still flagged: 40 true, plus 2 false from OpenMAIC#2522
    (test boilerplate rewritten in another test file).
  - All 61 earlier false moves except those 2 are gone: the minified bundles, the re-indented modals,
    dsh and lobehub.
  - No new moves appear.
  - **49 true moves are dropped, all from odysseus#7425**, the real split of `galleryEditor.js` into
    49 modules. `galleryEditor.js` has 23 hand-written changed lines of 1,000+ characters, so the
    "generated file" rule (any changed line of 1,000 characters or more) leaves the whole file out.
  - So the long-line rule costs recall on hand-written files with very long lines. Per the
    preregistration this is recorded and not tuned. Changing it would need a new decision and
    sample.

## What this means

- Amended, the detector's flags on unseen real PRs are almost all real moves: 57 / 58 moves, 15 / 16
  PRs. It still finds E1's mechanical splits as before.
- Known gaps, recorded rather than fixed:
  - a split whose moved names are renamed is missed (S1P 6%);
  - a source file with a 1,000-character changed line is skipped (odysseus);
  - a cross-language copy can count as a move (PaddleOCR).
- Both halves of H14 now hold under their preregistered tests:
  - the detector finds moved code precisely enough (M1, M2);
  - scoring a split as one file removes its gain while a cleanup keeps its own (M3, M4, M5).
