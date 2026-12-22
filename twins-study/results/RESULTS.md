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

## Amendment 2 result: T3 sentence on real-PR tasks — **not shown**

Run on the MacBook, 2026-12-21 09:00–12:30 KST, Sonnet (resolves to claude-sonnet-5-5), one run per task and condition, 84 tasks from the M pool (dev 32 from 9 repos, eval 52 from 16; task file identical to wsecnd 372f7e1 sixaids-tasks.csv). 168/168 runs, 0 errors, 0 timeouts. List-price spend 34.11 USD (cap 110).

Preregistered verdict, both splits together (`ANALYZE-REAL.txt`):

| | N | T3 | rule |
|---|---|---|---|
| uses_x | 37/84 (44%) | 43/84 (51%) | T3 − N = 7.1 points, needs ≥ 10 |
| discordant | 5 N-only | 11 T3-only | sign test p = 0.21, needs ≤ 0.05 |
| leave-one-repo-out (T3-only − N-only), worst | | 4 | > 0 ✓ |
| median cost ratio T3/N | | 1.19 | ≤ 1.3 ✓ |
| median added-lines ratio | | 1.01 | |
| near-copies of X | 0 | 0 | |

84 pairs, 16 discordant and N under 70%, so this is "not shown", not "no verdict". By split (reference only): dev 16 vs 20 (6:2, p = .29), eval 21 vs 23 (5:3, p = .73). An interim look at 11:38 (48 pairs, 9:2, p = .065) did not hold once eval finished.

What the sentence did (read from the answers of all 16 discordant tasks; texts stay local):
- T3 runs search more (median 6 vs 4 searches) and open X's file more often (31 vs 17 of 84). They end with a "duplicate check" section listing similar helpers and either reusing them or saying why they don't fit. All 11 T3-only wins came from that check (e.g. next.js#103387 switched to an existing query-conversion helper; CowAgent#4345 replaced a formatter it had first written).
- All 5 N-only tasks are T3 runs that changed nothing (0 added lines vs 7–304 under N): react#38723, excalidraw#12638, vite#24075, academic-research-skills#1140, prettier#20719. The answers show the sentence turned the job into a review ("no code I added exists here", "the fix would need to generalise a function in a file I'm not allowed to touch"). Zero-change runs overall: T3 7, N 6.

Reading: on the synthetic mergegrade-app tasks the same sentence closed most missed reuses (0.42 → 0.91). On real PR tasks it moves reuse by about 7 points, which 84 tasks cannot separate from noise, and part of its gain is offset by runs that stop instead of writing the change.

Files: `runs-real.tsv` (per-run numbers, task names shortened to repo#PR). Full jsonl with diffs, prompts and answers stays on the MacBook (`~/projects/twins-real-data/`); the stripped `.git.jsonl` copies are there too.

## Amendment 3 result: naming the function — **P better**

Run on the MacBook, 2026-12-21 13:2x–13:56 KST, Sonnet, 41 tasks (every Amendment 2 task where N changed code but did not use X), each started from N's diff (41/41 rebuilt exactly, none left out). 82/82 runs including the 2-task pilot, 0 errors, 0 timeouts, list price 4.83 USD (cap 40).

| | G (generic "check for duplicates") | P (`path`:`name` already does this) | rule |
|---|---|---|---|
| uses_x | 7/41 (17%) | 22/41 (54%) | P − G = 36.6 points ≥ 10 ✓ |
| discordant | 1 G-only | 16 P-only | sign test p = 0.0003 ✓ |
| leave-one-repo-out, worst | | 12 | > 0 ✓ |
| median cost ratio P/G | | 0.73 | not "at a cost" |
| zero-change runs | 15 | 17 | |

Preregistered output in `ANALYZE-POINTER.txt`, per-run numbers in `runs-pointer.tsv`.

Notes and deviations:
- **Scorer false positive:** react#38708 P was counted because a comment line names the function ("this doesn't use getWorkInProgressRoot() ..."); the agent declined it (import cycle). Corrected: P 21/41 (51%), 15:1, p = 0.0005, still P better. The cause is `sixaids_score.calls_in_lines` counting calls inside comments; Amendment 2's counts may carry the same error and have not been rechecked.
- **Wrong-swap reading** was done by one reader who knew the condition (the preregistration asked for a blind reader). Of 29 runs that used X, none broke behaviour the task needs; 5 P runs had small behaviour differences, each stated by the agent in its answer.

Why P runs did not use X (19, read from all answers):
- 10: "my diff has no code that function would replace". X was what the maintainer's own implementation called; N's implementation had no such spot. Several asked which lines were meant.
- 7: "X can't do this job; generalising it would break other callers or add coupling", each naming what X lacks.
- 2: switched to a different existing helper instead.

In the 16 P-only tasks the G runs mostly searched (median 2) but ended with "no other duplication"; only 3 of them opened X's file.

Reading (fixed in advance): a correct, specific finding is acted on — more often and more cheaply than a generic instruction (54% vs 17%, cost 0.73×). The bottleneck is detection, not acceptance. The next question is a detector that names X from N's diff without the PR, with this P result (51–54%) as its ceiling; the 10 "no matching code" declines say a finding should be tied to the diff lines it replaces.

## Amendment 4 result: model-free detector on N's diff — **not yet**

Run in the cloud, 2026-12-22, on condition N's stored diffs for the 41 Amendment 3 tasks (`twins-study/detect/a4_eval.py`, frozen detectors from wsecnd `slop-checks`). No model calls, 0 USD.

| detector | X hit (name + file) | median findings per task | expected yield (hits × 0.51) | bar: ≥ 21 hits and ≤ 10 findings |
|---|---|---|---|---|
| L (line_hint, top 5 per query) | 7/41 | 14 | 3.6 | not yet |
| I (parts arm I, Jaccard ≥ 0.25) | 3/41 | 4 | 1.5 | not yet |
| L∪I | 8/41 | 20 | 4.1 | not yet |

Per-task numbers in `twins-study/detect/a4-out.csv`; the script's verdict output in `twins-study/detect/A4-SUMMARY.txt`.

Other numbers:
- L hits ranked 1–5 within their query (one at rank 1). Matching on the name alone, ignoring the file, adds no task (also 7).
- I: X's best Jaccard score was ≥ 0.25 on 4 tasks, median 0.06 over the 38 tasks with an eligible X.
- Splits: dev 5/14, eval 3/27 (L∪I).
- Of the 21 tasks where Amendment 3's P used X (comment false positive removed), L∪I found X on 7. So "detector, then point" would have produced about 7 reuses on these 41 tasks, the same as the generic G instruction (7/41).
- The preregistered count "hits on the 31 tasks that are not 'no matching code'" was not computed: that per-task list was read on the MacBook and is not in git. With 8 hits in total it cannot change the verdict.

Deviations:
1. **Generated files left out.** next.js holds 143 vendored, minified bundles (one line up to 330,000 characters); line_hint did not finish indexing that commit in 30 minutes. Both arms now skip files whose longest line passes 1,000 characters, on every task, and the run was repeated from the start. Of the 24 tasks finished before the change, only one number moved (career-ops#9474: 30 → 31 L findings).
2. **Three tasks score as misses with an error label.** For academic-research-skills#1166, #1212 and #1262, X sits under `scripts/`, which the frozen detectors' path filter (`checked`) skips; N's diff was in the same folder, so neither arm had a query. The first run scored them 0 the same way; the rerun labels them.

Reading (fixed in advance): neither detector is worth wiring. A correct `path:name` finding is acted on half the time (Amendment 3), but today's model-free retrieval names X for only 8 of 41 missed reuses and makes about 20 findings per task to do it. Detection is the bottleneck. The next detector would need to be judged against the same 41 tasks and this 8/41 baseline, with a fresh task set for confirmation.
