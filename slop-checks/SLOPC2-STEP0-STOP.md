# Check C2: stop at step 0' (2026-12-17)

SLOPC2-PREREGISTRATION.md (46baa3f) stops at step 0' when scope agreement is under 70% or P1 fails (fewer than 60%
of comments agreed on scope and fit ask for some lines or small adjustments). Both hold, so check C2 stops here:
no judgement was run, and the evaluation split stays untouched.

Labels: Claude aa77ee9 (slopc2-shape-claude.csv, committed before reading codex), codex ceacf8f
(slopc2-shape-codex.csv, run with python3 -E -s because -I drops the script folder from the import path; same
isolation otherwise). Agreement: slopc2-shape-agreed.csv (slopc2_shape.py).

```
labelled by both: 59 of 59
scope agreement: 34/59 = 57.6%
fit agreement: 39/59 = 66.1%
named agreement: 52/59 = 88.1%
both agreement: 23/59 = 39.0%
agreed on scope and fit: 23 [(('whole', 'change'), 10), (('whole', 'as_is'), 7), (('whole', 'small'), 3), (('lines', 'as_is'), 2), (('expression', 'as_is'), 1)]
P1 share (lines/expression or small): 6/23 = 26.1%
agreed non-empty named: Counter({'eval': 22, 'dev': 11})
STOP: scope agreement < 70%; P1 share < 60%
```

Cross-tab (Claude x codex):

- scope: whole/whole 28, lines/whole 21, lines/lines 5, lines/expression 3, expression/lines 1, expression/expression 1.
  Every disagreement is Claude "lines" against codex "whole": a comment such as "use X instead" on a new function
  reads either as "delete the function and call X" or as "replace its body with a call to X".
- fit: small/as_is 14, small/small 14, change/change 13, as_is/as_is 12, change/small 3, as_is/small 2, change/as_is 1.
- Both labellers: whole + as_is (what check C's question could answer yes to) 7 of 59; the existing function must be
  changed first 13 of 59.
- P1 share per labeller: Claude 39/59, codex 26/59.

Reading (not a verdict): the scope of a maintainer's request is not a stable property of these comments, so a
check aimed at "some lines" has no agreed ground truth to be measured against. What the labellers do agree on is
that a large share of requests need the existing function changed or extended (13 of 59), which no "call it
instead" judgement can flag as such.
