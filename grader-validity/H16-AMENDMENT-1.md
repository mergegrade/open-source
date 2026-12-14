# H16 Amendment 1: structural change judged by Aside on every run (post hoc)

2026-12-14. Decided by the owner after the result was known ("H16은 Aside 라벨로 다시 판정하도록
해"), written and committed before any of the labels below. It is shown beside the original verdict,
not in its place. The original H16 verdict stays **no verdict**: the structural rule agreed with the
Aside audit on 65%, below the 85% set in `H15-PREREGISTRATION.md`.

## Why

In the 40-run audit Aside agreed with every run the rule called structural (20 / 20) and called 14 of
the 20 the rule did not call structural structural. The rule misses restructuring rather than
inventing it, so the rule's count is not usable as the measure, but Aside's reading may be.

## What changes

- **Measure.** "Structural" for H16 is Aside's answer, not the rule's, on all 120 runs.
- **Labels.** Aside CLI (`aside exec --agent claude-code`), the same question, header, item format and
  parser as the audit (`h15-audit.mjs`: `QUESTION`, `header`, `itemText`, `parseAnswers`). Each item
  shows only the run's diff (`diff.patch`): no prompt, band, score or rule. All 120 runs are shuffled
  with seed 20261217 and asked 10 items a call (12 calls). A call whose answer does not parse is asked
  once more; nothing is edited by hand. Prompt and answer files stay in `H15_DATA/h16-aside`, outside
  the repository.
- **Analysis.** `h16_amend.py` calls `h15_analyze.py`'s `prepare`, `paired_difference` and
  `h16_verdict` unchanged, with the structural column replaced by Aside's labels. The audit gate does
  not apply because the audited labeller is now the measure itself. The bars are unchanged: pass needs
  P minus G at +10 points or more with the lower bound above 0, and the valid share no more than 5
  points lower; "structure at a cost" when the first holds and the second does not.
- **Checks reported, no bar.** Agreement of the new labels with the 40 audit labels (same labeller,
  asked again in a new order), and agreement of the rule with Aside over all 120 runs.

## What does not change

The runs, the files, the prompts, validity, the improved share, H15 and its verdict, and every other
rule. Limit: Aside is one AI labeller; its labels are not ground truth.
