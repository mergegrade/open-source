# R6 results: written rules against feedback after the fact

Tasks 30, second-turn runs 90 ({'ok': 90}).

**Verdict (F against R): R better**

## F against R (feedback against rules): the experiment's verdict

- Verdict: **R better**.
- Readable pairs 30: both labellers pick F in 3, R in 19, both say same in 0, they differ in 8.
- F wins 13.6% of the 22 decided pairs (95% interval 0.0% to 30.4%; with one repository left out 10.5% to 17.6%).
- Valid versions (tests and type check pass): F 86.7%, R 100.0%.
- Without pairs where a second turn stopped at a denied tool call (secondary): 20 pairs, F wins 2 of 14 decided (14.3%).
- Labellers give the same answer on 73.3% of pairs (kappa 0.32).

## F against S (the product's feedback against a generic second pass)

- Verdict: **not shown**.
- Readable pairs 30: both labellers pick F in 8, S in 14, both say same in 0, they differ in 8.
- F wins 36.4% of the 22 decided pairs (95% interval 18.2% to 56.5%; with one repository left out 31.6% to 44.4%).
- Valid versions (tests and type check pass): F 86.7%, S 96.7%.
- Without pairs where a second turn stopped at a denied tool call (secondary): 18 pairs, F wins 6 of 14 decided (42.9%).
- Labellers give the same answer on 73.3% of pairs (kappa 0.48).

## RF against R (feedback added to rules)

- Verdict: **not shown**.
- Readable pairs 30: both labellers pick RF in 6, R in 14, both say same in 0, they differ in 10.
- RF wins 30.0% of the 20 decided pairs (95% interval 10.5% to 52.4%; with one repository left out 18.8% to 37.5%).
- Valid versions (tests and type check pass): RF 100.0%, R 100.0%.
- Without pairs where a second turn stopped at a denied tool call (secondary): 23 pairs, RF wins 5 of 14 decided (35.7%).
- Labellers give the same answer on 66.7% of pairs (kappa 0.38).

## R against N (rules against no rules, R5 read with this measure; reference)

- Verdict: **not shown**.
- Readable pairs 30: both labellers pick R in 11, N in 6, both say same in 3, they differ in 10.
- R wins 64.7% of the 17 decided pairs (95% interval 41.2% to 86.7%; with one repository left out 60.0% to 69.2%).
- Valid versions (tests and type check pass): R 100.0%, N 100.0%.
- Without pairs where a second turn stopped at a denied tool call (secondary): 30 pairs, R wins 11 of 17 decided (64.7%).
- Labellers give the same answer on 66.7% of pairs (kappa 0.47).

## Arms (secondary, no verdict)

| arm | versions | second turns | valid | confirmed violations | either labeller | MergeGrade score | added lines | deleted lines | list price (US$) | seconds |
|---|---|---|---|---|---|---|---|---|---|---|
| N | 30 | 0 | 100.0% | 7 | 17 | 66.8 | 55.0 | 12.0 | 0.231 | 49 |
| R | 30 | 0 | 100.0% | 4 | 9 | 66.9 | 53.0 | 12.8 | 0.251 | 51 |
| F | 30 | 30 | 86.7% | 9 | 22 | 71.5 | 426.6 | 358.9 | 0.644 | 147 |
| S | 30 | 30 | 96.7% | 6 | 18 | 67.4 | 87.1 | 52.1 | 0.422 | 83 |
| RF | 30 | 30 | 100.0% | 6 | 14 | 71.7 | 463.6 | 407.5 | 0.722 | 165 |

Cost and time of F, S and RF include the first run. Score: mean research score of the target files.

- The product's pull-request rule would have written a prompt for 4 of 30 first runs without the rules and 3 of 30 with them.
- Versions whose second turn edited a test file (restored before the tests ran): F 0, S 0, RF 0.
- Second turns that stopped at a denied tool call (Amendment 1): F 10, S 9, RF 7.
- Labelling: 422 calls, 2 failed, 33.6 minutes, Claude Code list price US$14.17 (Aside's is not reported by its CLI).
