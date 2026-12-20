# Twins replication on mergegrade-app: results (2026-12-20)

Preregistration bc57854, pilot f23bd26 (td dropped). 24 main runs on the Mac mini, Opus 5.5, all rc=0, all typecheck and tests passed. Spend 28.49 USD list-price equivalent including the 4.71 pilot (`spent.py`; `analyze.py`'s cost column reads 0.00 because it misses the result line, which no criterion uses).

## Verdict (ANALYZE.txt)

- **T1 (one-line instruction + tools/twins.mjs): replicated.** Mean score 0.91 vs C0 0.42 (+0.49); blind judge favoured T1 in 8/8 pairs; tests 8/8 vs 8/8, median time 68 s vs 90.5 s; ran the detector 8/8. Secondary sign test 6:1, p=0.125. tb, tc, te: all four T1 runs scored 1.0; ta: 0.75, 0.5 against C0 0.75, 0.75.
- **T2 (Stop hook only): not replicated.** +0.13; judge T2 3, C0 3, tie 2; hook fired 8/8.

## How the effect arose (Mac session's reading of the stream logs)

- T1: the detector found nothing in any run ("no added code resembles an existing function", 2 to 3 runs each). The agents reused or generalised existing helpers from the start (q31 announced generalising an existing letter-mix helper before running the detector). Added lines halved (median 23 vs 47). So the gain came from the instruction steering planning, not from the detector's findings.
- T2: findings in 4 of 8 runs (q16, q18, q25, q32); 3 were shape-only matches the agent rightly dismissed (HTML template look-alikes, a URL helper); only q25 got a true finding (getFileAtRef, 0.66) and reused it. The misses the grader counts (ago, table/esc, countLines, paginate) were never reported by the detector. The hook feeds back once on finished code, so it mostly filtered false positives.
- C0 repeated the same copies across reps (tc 0, 0: own contents fetch and line counter; te 0.33, 0.33: own paging and HTTP).

## Deviations

- Judge model gpt-6-luna (codex-cli 0.159.3, `codex exec -m gpt-6-luna --sandbox read-only` in a clean b44c980 checkout): the default gpt-6.1-sol is refused for this ChatGPT account. Still a non-Anthropic GPT model as preregistered.
- j01 to j03 first failed on that model error and were retried once each. The key was moved to a path the prompts do not name before judging; the Mac session checked all 50 judge commands and none touched paths outside the checkout.

## What this does not show

- That the detector itself causes the gain: T1 never acted on a finding. An arm with the same sentence but no tool was not run, so "an end-of-task duplicate-check instruction" and "the detector" cannot be told apart here.
- Effect on real pull requests or other repositories; 4 tasks written by the same author as the grader (the blind judge, 8/8, is the guard).

Files: runs.txt (per run), judgements.csv, pairs-key.csv, ANALYZE.txt. Stream logs, diffs and judge transcripts stay on the Mac (private mergegrade-app code).

## Amendment 1 result: instruction without the tool (T3, 8 runs, 2026-12-20)

**Verdict: instruction alone suffices (tool adds nothing shown).** T3 mean 0.91 = T1 0.91 (C0 0.42); judge T3 over C0 8/8;
T1 vs T3: T1 0, T3 4, tie 4. Tests 8/8, median 98 s (1.08 × C0), median added lines 22. No T3 run touched tools/twins.mjs.
Total spend 37.89 USD.

How T3 agents checked (stream logs): they searched before writing (q37 reused scoreChip, sparkline after a first check) and
again after tests passed (1 to 3 greps per run), and that second check changed code: q35 swapped a hand-made table for
`table()`, q42 generalised an existing installationRepos helper with a maxPages argument, q41 generalised an existing
letter-mix helper (as T1's q31 did). In ta both T1 and T3 reused that letter-mix helper instead of calling `grade`
directly, which the grader counts as a miss; the ta ceiling of 0.5 to 0.75 is partly a grader limit.

Weakness noted in advance: T3 ran a few hours after C0 and T1 (same model id). Files: ANALYZE-T3.txt, judgements-t3.csv,
pairs-key-t3.csv, runs.txt (q35 to q42).
