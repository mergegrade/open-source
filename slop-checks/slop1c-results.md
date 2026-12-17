# Check 1c, step 1: results (evaluation split)

Counts: existing_comments 95, existing_located 75, within_pr_comments 39, within_pr_located 33, library_comments 4, pos_targets 124, pos_unfetchable_or_error 8, neg_ok 229, not_run 4

Not run (stopped after running out of memory or time on the largest repositories): Azure/azure-sdk-for-java#46646@3fa74b0d97e7, Azure/azure-sdk-for-java#46951, Azure/azure-sdk-for-java#48122, Azure/azure-sdk-for-js#35161

| check | location recall (existing) | PR recall | negative flag rate | lift | implied precision | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| A t100 | 4/75 = 5% [2%, 13%] | 13/109 = 12% [7%, 19%] | 14/229 = 6% [4%, 10%] | 1.95 | 4% | not shown |
| A t50 | 11/75 = 15% [8%, 24%] | 36/109 = 33% [25%, 42%] | 34/229 = 15% [11%, 20%] | 2.22 | 4% | not shown |
| B t100 | 4/75 = 5% [2%, 13%] | 12/109 = 11% [6%, 18%] | 14/229 = 6% [4%, 10%] | 1.8 | 4% | not shown |
| B t50 | 10/75 = 13% [7%, 23%] | 35/109 = 32% [24%, 41%] | 36/229 = 16% [12%, 21%] | 2.04 | 4% | not shown |

Base rate used for implied precision: 2.02%.

Co-change (auxiliary, no verdict): mean share of commits touching both files, among commits touching either, in the year before the base (history fetched from 2024-10-01).
- A t100: near the comment 0.0 (n 2), on negatives 0.546 (n 8); within-PR location recall 3/33
- A t50: near the comment 0.167 (n 4), on negatives 0.29 (n 25); within-PR location recall 5/33
- B t100: near the comment 0.0 (n 2), on negatives 0.02 (n 18); within-PR location recall 2/33
- B t50: near the comment 0.167 (n 3), on negatives 0.052 (n 61); within-PR location recall 5/33
