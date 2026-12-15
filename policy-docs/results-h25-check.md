# H25 Amendment 1: a check of the readers

Written by h25_check_analyze.py from the committed readings; rules in H25-AMENDMENT-1.md.

## Control: rule-made variants of public files

### claude: passes

- Worse-made variants (D1, D5, D6): 52 read, original picked 51 (98.1%), variant picked 0, same 1. The bar is 80.0%.
- Neutral edits (I2, I3): 40 read, variant picked 3 (7.5%), original picked 12, same 25 (62.5%). The bar is at most 20.0% for the variant.
- Comments removed (D3, descriptive): original 20, variant 0, same 0 of 20.
- By kind, original/variant/same: D1 19/0/1, D5 12/0/0, D6 20/0/0, I2 7/2/11, I3 5/1/14, D3 20/0/0.
- Version A among A-or-B answers: 57.0%.

### aside: passes

- Worse-made variants (D1, D5, D6): 52 read, original picked 52 (100.0%), variant picked 0, same 0. The bar is 80.0%.
- Neutral edits (I2, I3): 40 read, variant picked 0 (0.0%), original picked 9, same 31 (77.5%). The bar is at most 20.0% for the variant.
- Comments removed (D3, descriptive): original 20, variant 0, same 0 of 20.
- By kind, original/variant/same: D1 20/0/0, D5 12/0/0, D6 20/0/0, I2 5/0/15, I3 4/0/16, D3 20/0/0.
- Version A among A-or-B answers: 44.4%.

### codex: passes

- Worse-made variants (D1, D5, D6): 52 read, original picked 52 (100.0%), variant picked 0, same 0. The bar is 80.0%.
- Neutral edits (I2, I3): 40 read, variant picked 2 (5.0%), original picked 6, same 32 (80.0%). The bar is at most 20.0% for the variant.
- Comments removed (D3, descriptive): original 20, variant 0, same 0 of 20.
- By kind, original/variant/same: D1 20/0/0, D5 12/0/0, D6 20/0/0, I2 5/2/13, I3 1/0/19, D3 20/0/0.
- Version A among A-or-B answers: 57.5%.

## The outside reader on H25's and R6's items

### W4-P: H25 holds with an outside reader

W4 files after the product's fix prompt, public repositories (the outside verdict on H25).

- Read 41: after 35, before 3, same 3.
- Share of after among answers that are not same: 92.1% (83.8% to 100.0%); leaving one repository out 85.0% to 100.0%.

### W4-G: after better

W4 files after the generic instruction, public repositories.

- Read 41: after 39, before 0, same 2.
- Share of after among answers that are not same: 100.0% (100.0% to 100.0%); leaving one repository out 100.0% to 100.0%.

### R6-F: after better

R6 fix-prompt turns after a task without the rules.

- Read 30: after 29, before 1, same 0.
- Share of after among answers that are not same: 96.7% (90.0% to 100.0%); leaving one repository out 96.0% to 100.0%.

### R6-RF: after better

R6 fix-prompt turns after a task with the rules.

- Read 30: after 30, before 0, same 0.
- Share of after among answers that are not same: 100.0% (100.0% to 100.0%); leaving one repository out 100.0% to 100.0%.

### R6-S: after better

R6 generic turns after a task without the rules.

- Read 30: after 26, before 1, same 3.
- Share of after among answers that are not same: 96.3% (88.0% to 100.0%); leaving one repository out 95.5% to 100.0%.

### R6-FR: R6's verdict holds with an outside reader

R6 pairs, feedback (F) against rules (R): share picking R.

- Read 30: R 24, F 6, same 0.
- Share of R among answers that are not same: 80.0% (66.7% to 93.3%); leaving one repository out 76.0% to 88.0%.

Fix prompt minus generic instruction, share of after: -7.9% (-17.1% to 0.0%).

## Agreement of the outside reader with the first reading

- file: 82 items, same answer as Claude Code 86.6%, as Aside 90.2%.
- change: 90 items, same answer as Claude Code 92.2%, as Aside 94.4%.
- pair: 30 items, same answer as Claude Code 90.0%, as Aside 70.0%.

## Labelling

- claude (claude-sonnet-5-5): 112 calls, 0 failed, 5.0 minutes, US$5.97 reported.
- aside (claude-code/claude-opus-5-5): 112 calls, 0 failed, 5.0 minutes, US$0.00 reported.
- codex (gpt-5.6-terra (medium)): 314 calls, 0 failed, 37.4 minutes, US$0.00 reported.
