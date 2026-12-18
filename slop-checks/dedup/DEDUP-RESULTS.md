# Dedup demo: results (2026-12-18)

Preregistration 92721ab, amendments 1-3. Model: Sonnet via Claude Code CLI, one run per task and condition.
Conditions: N plain task; I plus one "search first, reuse" sentence; R N's session asked to review its own diff for
re-implemented logic; H N's session shown BM25 top-5 existing functions per new function (dedup_hint.py).
Outcome: the run's added lines call the existing function X the maintainer (A) or the original code (P) used.

## Verdicts (dedup_analyze.py)

| set | cond | pairs | uses X: N -> cond | cond only : N only (sign p) | leave-one-repo-out diff | cost, added lines vs N | verdict |
|---|---|---|---|---|---|---|---|
| P | I | 39 | 97% -> 97% (+0%) | 1:1 (p=0.750) | -0.03 .. 0.03 | cost 1.08x, lines 1.00x | **no verdict** |
| P | R | 39 | 97% -> 100% (+3%) | 1:0 (p=0.500) | 0.00 .. 0.03 | cost 2.39x, lines 1.00x | **no verdict** |
| P | H | 39 | 97% -> 97% (+0%) | 0:0 (p=1.000) | 0.00 .. 0.00 | cost 2.17x, lines 1.00x | **no verdict** |
| A | I | 21 | 10% -> 14% (+5%) | 2:1 (p=0.500) | 0.00 .. 0.10 | cost 0.92x, lines 1.29x | **no verdict** |
| A | R | 21 | 10% -> 14% (+5%) | 1:0 (p=0.500) | 0.00 .. 0.06 | cost 2.16x, lines 1.00x | **no verdict** |
| A | H | 21 | 10% -> 10% (+0%) | 0:0 (p=1.000) | 0.00 .. 0.00 | cost 1.24x, lines 1.00x | **no verdict** |
| pooled (reference) | I | 60 | 67% -> 68% (+2%) | 3:2 (p=0.500) | 0.00 .. 0.04 | cost 1.10x, lines 1.11x | **no verdict** |
| pooled (reference) | R | 60 | 67% -> 70% (+3%) | 2:0 (p=0.250) | 0.02 .. 0.04 | cost 2.21x, lines 1.02x | **no verdict** |
| pooled (reference) | H | 60 | 67% -> 67% (+0%) | 0:0 (p=1.000) | 0.00 .. 0.00 | cost 1.83x, lines 1.00x | **no verdict** |

- P: 39 tasks; valid runs N 39, I 39, R 39, H 39; cost US$16.87
  - H: hint empty (no new function) in 0 tasks; X in the hint list in 3 of 39 tasks with a hint (H used X in 3 of those)
  - X used elsewhere in C's file = True: N 20/20, I 19/20, R 20/20, H 20/20
  - X used elsewhere in C's file = False: N 18/19, I 19/19, R 19/19, H 18/19
- A: 21 tasks; valid runs N 21, I 21, R 21, H 21; cost US$13.32
  - H: hint empty (no new function) in 12 tasks; X in the hint list in 1 of 9 tasks with a hint (H used X in 0 of those)

**No verdict for any condition in either set**, under the preregistered rules:
- P: N already used X in 38 of 39 tasks (rate(N) > 0.70) and only 0-2 discordant pairs.
- A: N used X in 2 of 21 tasks, and I, R, H each turned at most 3 tasks around (fewer than 6 discordant pairs).

## What the runs show (descriptive, not verdicts)

1. Re-implementing one function from a behaviour spec, Sonnet reuses the helper almost always without help (P: 97%),
   whether or not the helper is still used elsewhere in the same file (20/20 and 18/19).
2. On real maintainer-flagged tasks the agent almost never makes the call the maintainer asked for (A: N 2/21), and
   none of the three cheap interventions changes that much: I 3/21, R 3/21, H 2/21.
3. R changed code in 4 of 21 A tasks; H in 1 of 21. H's list was empty in 12 of 21 A tasks (no new or mostly
   rewritten function: the agent edited inside existing ones) and held X in 1 of the 9 others.
4. Cost: I about the same as N; R about 2.2x (one more call on N's session); H 1.2-2.2x.
5. A tasks are mostly not "a new function that duplicates another": the requested reuse sits inside edited code,
   which a function-level detector (H) cannot see and a self-review (R) rarely revisits.

Total cost US$32.1 (pilot $1.95, P $16.87, A $13.32), under the US$120 ceiling.
