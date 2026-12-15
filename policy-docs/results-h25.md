# H25 cheap check: existing cleanups read blind, each on its own

Items 210, read by both labellers 210.

**Verdict (W4, fix prompt): after better**

## W4, the product's fix prompt on one file (the verdict)

- Verdict: **after better**.
- Items read by both labellers 60: both pick the code after the change in 56, the code before in 0, both say same in 0, they differ in 4.
- After is picked in 100.0% of the decided items (95% interval 100.0% to 100.0%; with one repository left out 100.0% to 100.0%).
- Secondary: without items cut at the length cap, 56 after and 0 before (100.0%); valid changes only, 50 after and 0 before (100.0%).
- Picks: Claude Code {'after': 56, 'before': 4}, Aside {'after': 60}; same answer on 93.3% (kappa 0.00).
- Score change of the grader (descriptive): mean +6.3 where after is picked, n/a where before is picked; after is picked in 100.0% of the 50 decided items whose score rose by 1.7 or more and in 100.0% of the other 6.
- By start-score band: high {'after': 18, 'split': 2}; low {'after': 19, 'split': 1}; middle {'after': 19, 'split': 1}.

## W4, the generic instruction on one file

- Verdict: **after better**.
- Items read by both labellers 60: both pick the code after the change in 54, the code before in 0, both say same in 0, they differ in 6.
- After is picked in 100.0% of the decided items (95% interval 100.0% to 100.0%; with one repository left out 100.0% to 100.0%).
- Secondary: without items cut at the length cap, 54 after and 0 before (100.0%); valid changes only, 54 after and 0 before (100.0%).
- Picks: Claude Code {'after': 58, 'before': 2}, Aside {'after': 56, 'same': 4}; same answer on 90.0% (kappa -0.02).
- Score change of the grader (descriptive): mean +1.7 where after is picked, n/a where before is picked; after is picked in 100.0% of the 22 decided items whose score rose by 1.7 or more and in 100.0% of the other 32.
- By start-score band: high {'after': 17, 'split': 3}; low {'after': 19, 'split': 1}; middle {'after': 18, 'split': 2}.

## R6, fix-prompt turn after a task without the rules

- Verdict: **after better**.
- Items read by both labellers 30: both pick the code after the change in 30, the code before in 0, both say same in 0, they differ in 0.
- After is picked in 100.0% of the decided items (95% interval 100.0% to 100.0%; with one repository left out 100.0% to 100.0%).
- Secondary: without items cut at the length cap, 27 after and 0 before (100.0%); valid changes only, 26 after and 0 before (100.0%).
- Picks: Claude Code {'after': 30}, Aside {'after': 30}; same answer on 100.0% (kappa n/a).
- Score change of the grader (descriptive): mean +4.7 where after is picked, n/a where before is picked; after is picked in 100.0% of the 25 decided items whose score rose by 1.7 or more and in 100.0% of the other 5.

## R6, fix-prompt turn after a task with the rules

- Verdict: **after better**.
- Items read by both labellers 30: both pick the code after the change in 29, the code before in 0, both say same in 0, they differ in 1.
- After is picked in 100.0% of the decided items (95% interval 100.0% to 100.0%; with one repository left out 100.0% to 100.0%).
- Secondary: without items cut at the length cap, 24 after and 0 before (100.0%); valid changes only, 29 after and 0 before (100.0%).
- Picks: Claude Code {'after': 29, 'before': 1}, Aside {'after': 30}; same answer on 96.7% (kappa 0.00).
- Score change of the grader (descriptive): mean +4.8 where after is picked, n/a where before is picked; after is picked in 100.0% of the 22 decided items whose score rose by 1.7 or more and in 100.0% of the other 7.

## R6, generic turn after a task without the rules

- Verdict: **after better**.
- Items read by both labellers 30: both pick the code after the change in 29, the code before in 0, both say same in 0, they differ in 1.
- After is picked in 100.0% of the decided items (95% interval 100.0% to 100.0%; with one repository left out 100.0% to 100.0%).
- Secondary: without items cut at the length cap, 29 after and 0 before (100.0%); valid changes only, 28 after and 0 before (100.0%).
- Picks: Claude Code {'after': 29, 'same': 1}, Aside {'after': 30}; same answer on 96.7% (kappa 0.00).
- Score change of the grader (descriptive): mean +0.6 where after is picked, n/a where before is picked; after is picked in 100.0% of the 5 decided items whose score rose by 1.7 or more and in 100.0% of the other 24.

## Across groups (secondary)

- W4, fix prompt minus generic instruction, share picking after: +0.0 points (95% interval +0.0 to +0.0).
- Labelling: 420 calls, 0 failed, 21.5 minutes, Claude Code list price US$11.83 (Aside's is not reported by its CLI).
