# S1, after the fact

Written by s1_posthoc.py from the committed data. Nothing here was preregistered and nothing here is a verdict; the verdicts are in results-s1.md.

## E against N without task U08 (Amendment 5)

- Cost: not shown. 24 valid pairs, geometric mean 1.02 (0.95 to 1.09).
- Reading: not shown. 28 pairs: E 12, N 13, same 2, split 1; E's share of decided pairs 48.0% (28.0% to 68.0%).

## Position

Picks of the cleaned arm / N / same, by where the cleaned arm stood for that labeller.

| comparison | labeller | cleaned arm first | cleaned arm second |
|---|---|---|---|
| CN | claude | 5 / 7 / 0 (41.7%) | 10 / 8 / 0 (55.6%) |
| CN | aside | 13 / 4 / 1 (76.5%) | 9 / 2 / 1 (81.8%) |
| CN | codex | 6 / 6 / 0 (50.0%) | 14 / 4 / 0 (77.8%) |
| EN | claude | 3 / 9 / 0 (25.0%) | 10 / 6 / 1 (62.5%) |
| EN | aside | 4 / 8 / 5 (33.3%) | 8 / 3 / 1 (72.7%) |
| EN | codex | 6 / 6 / 0 (50.0%) | 9 / 6 / 2 (60.0%) |

## The majority outcome by position (as claude and codex saw the pair; aside saw the reverse)

| comparison | position | cleaned | N | same | split | cleaned's share of decided |
|---|---|---|---|---|---|---|
| CN | cleaned arm first | 7 | 4 | 0 | 1 | 63.6% |
| CN | cleaned arm second | 15 | 3 | 0 | 0 | 83.3% |
| EN | cleaned arm first | 6 | 6 | 0 | 0 | 50.0% |
| EN | cleaned arm second | 6 | 8 | 2 | 1 | 42.9% |

## The majority outcome per repository

| comparison | repository | cleaned | N | same | split | unanimous pairs |
|---|---|---|---|---|---|---|
| CN | actualbudget/actual | 7 | 2 | 0 | 1 | 4 |
| CN | coleam00/Archon | 6 | 4 | 0 | 0 | 6 |
| CN | firebase/firebase-tools | 9 | 1 | 0 | 0 | 5 |
| EN | actualbudget/actual | 6 | 3 | 1 | 0 | 4 |
| EN | coleam00/Archon | 3 | 4 | 1 | 1 | 3 |
| EN | firebase/firebase-tools | 3 | 7 | 0 | 0 | 2 |

## What the reasons talk about

Reasons that use a word about structure (`split|separat|extract|helper|module|isolat|centrali[sz]|reus|duplicat|focused|small`), of all reasons given for that pick.

- CN, picked cleaned: 46 of 57
- CN, picked N: 18 of 31
- EN, picked cleaned: 23 of 40
- EN, picked N: 21 of 38
