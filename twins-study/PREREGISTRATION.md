# Twins replication on mergegrade-app: preregistration (2026-12-20)

Question: does the "twins detector" (`tools/twins.mjs`, a script the agent runs before finishing that lists added
code resembling functions the repository already has) make a coding agent reuse existing helpers more, as it did on
verdict (C0 0.64 vs detector 1.00, 4 tasks, REPORT-2.md)? This replicates the plan in the Claude Doc
"쌍둥이 탐지기(Twin Detector) 적용 가이드" (section "MergeGrade 실험 설계") and fixes the three weaknesses it names:
few runs, one repository, grader rules changed after seeing results.

Everything below is fixed before the first agent run. Nothing here is edited after the pilot starts; any change is a
dated amendment at the end of this file.

## Repository and tools

- mergegrade-app at `b44c980` (main, 2026-12-17). TypeScript, about 20,800 source lines.
- `tools/twins.mjs`: the doc's v2 detector, byte for byte (sha256 `7e1b2bf6…`). `tools/twins-stop-hook.sh`: the doc's hook (sha256 `fc98e215…`).
- `grade-mg.mjs`: reuse grader, checked on hand-made ideal and copy solutions before freezing (ideal 1.0 on all five tasks, copy 0.0).

## Tasks (tasks/*.md, feature specs only, no hint to reuse)

| Task | Feature | Existing helpers a good change calls | Checks |
|---|---|---|---|
| ta | weekly report "등급 분포" section | `grade` (scoring/rubric), `inWeek`, `percent` (metrics/weekly), `pct` (weekly-markdown) | 4 |
| tb | dashboard "Recent grades" card | `scoreChip`, `ago`, `sparkline`, `thin` (web/parts), `table`/`esc` (web/html) | 5 |
| tc | `fileLineCount` for public repos | `GitHubRepo.getFileAtRef` (404, directory, >1 MB fallback), `countLines` (scoring/machine) | 3 |
| td | `prScope` changed-file summary | `isScoredPath`, `languageOf`, `LANGUAGE_NAMES` (scoring/language), `countsTowardLimit` (billing/counting) | 4 |
| te | `installationRepoNames` | `installationToken` (github/app), `GitHubHttp.paginate`, GitHubHttp's error handling | 3 |

Score = share of a task's checks passed (0 to 1). Checks look only at added lines in `src/**/*.ts` outside tests.

## Conditions (same commit, model, task text)

- **C0**: task text + common text.
- **T1**: task text + the doc's one line ("Before you finish, run `node tools/twins.mjs` …") + common text; `tools/twins.mjs` in the worktree.
- **T2**: task text + common text, no line; `tools/twins.mjs` and the Stop hook (`.claude/settings.json`) in the worktree.

Agent: `claude -p`, model `claude-opus-5-5` (as on verdict), headless, `acceptEdits`, the tool allowlist in `run.sh`, 30-minute limit.
Worktrees get neutral names (`w01`, `q17`) under a folder that holds nothing else; tasks, grader and logs live outside it.
Prompts avoid eval, benchmark and duplicate (the T1 line excepted, as on verdict).

## Procedure

1. **Pilot**: C0 once per task (`pilot.csv`, w01–w05). A task whose pilot scores 1.0 is dropped (not rewritten).
   Fewer than 3 tasks left: stop, report "base already reuses on these tasks", no main run. Pilot runs are not used in the verdict.
2. **Main**: kept tasks × {C0, T1, T2} × 2 runs, order shuffled with seed 20261220 (`make_main.py`), up to 3 runs in parallel.
3. After each run: `npm run typecheck`, `npx vitest run`, grader, detector findings left at the end, diff, time, cost, tokens.
4. **Blind judgement**: for each task, the k-th C0 run against the k-th T1 run and the k-th T2 run; sides X/Y shuffled
   with seed 20261221 (`make_pairs.py`); the key is kept apart and opened after all judgements. Judge: a non-Anthropic
   model (codex CLI, GPT), read-only in a clean checkout of `b44c980`, prompt `judge-prompt.md` (duplication only,
   over-abstraction penalised). Each pair judged once.
5. `analyze.py` prints the verdict.

## Verdict rules (the doc's success criteria, each treated arm against C0 separately)

Replicated only if all three hold:
1. mean score (treated) − mean score (C0) ≥ 0.20;
2. the judge favours the treated arm in more than half of its pairs (ties count against);
3. tests and time not worse: typecheck+tests pass count (treated) ≥ C0's − 1, and median run time ≤ 1.3 × C0's.

Otherwise "not replicated". **Manipulation check**: T1 ran `node tools/twins.mjs` in ≥ 80% of its runs; T2's hook fired
in ≥ 80% of its runs. If it fails, that arm gets "no verdict". Secondary, reported only: exact sign test on per-run score
pairs (k-th vs k-th), and detector findings left at the end per arm.

## Limits fixed in advance

- Spend cap: 80 USD list-price equivalent (the Mac's subscription carries it); `run.sh` stops starting runs past it.
- At most 5 tasks × 6 runs = 30 main runs; no extra runs after seeing results.
- What this cannot show: effect on real pull requests or other repositories, or reuse the grader's checks do not name
  (the blind judge is the guard against the grader and the detector sharing an author's blind spots).

## Amendment 1 (2026-12-20 23:2x KST, after the main results): instruction without the tool (T3)

Why: in T1 the detector never reported a finding, so the gain may come from the end-of-task duty in the sentence, not
from the tool. Owner approved this follow-up ("진행해", 23:17 KST). Nothing above changes.

- **T3**: task text + "Before you finish, check the code you added against the functions the repo already has and list
  any that look like them. Deal with each real finding (reuse or generalise the existing function), and check again
  until nothing real is left." + common text. No `tools/` in the worktree. Same commit, model, harness (`run.sh` arm T3).
- Tasks ta, tb, tc, te × 2 runs = 8 runs, q35–q42 (`t3.csv`, seed 20261222), up to 3 in parallel. Spend cap stays 80 USD in total.
- Blind pairs (`make_pairs_t3.py`, seed 20261223): k-th T3 against k-th T1 and k-th C0 of the same task (16 pairs),
  same judge prompt and judge (codex `gpt-6-luna`, read-only, clean checkout), key kept outside the prompt folder.
- Verdict (`analyze_t3.py`): **tool adds** if T1 − T3 ≥ 0.20 and the judge favours T1 in more than half of T1–T3 pairs;
  else **instruction alone suffices** if T3 meets the original three criteria against C0; else **inconclusive**.
- Known weakness: T3 runs hours after C0/T1 (same model id); a T3 run that touches `tools/twins.mjs` is reported.

## Amendment 2 (2026-12-21 00:2x KST): the T3 sentence on real-PR tasks

Why: the synthetic tasks showed the sentence alone works (Amendment 1), but on 22 real reviewer-flagged tasks (12-18)
a similar instruction moved nothing. Owner chose "실제 PR 과제로" on the decision card (00:13 KST). Nothing above changes.

- **Tasks:** source M, exactly as SIXAIDS-PREREGISTRATION.md "Tasks" builds them (branch claude/project-thread-wsecnd,
  `slop-checks/dedup/sixaids_tasks.py`; pool = tasksource m3 + m4, capped at 5 per repository, TASKSOURCE Amendment 4):
  PR base commit, title and body with X scrubbed, scope rule. Both splits (development and evaluation) are used; this
  study has no tuning stage. If the six-aids tasks file already exists it is reused as is.
- **Conditions:** N (task text + footer) and T3 (task text + the Amendment 1 sentence + footer). One run each per task,
  order per task from the harness's seeded draw.
- **Harness:** `real/twins_real.py`, which runs `sixaids_run.py` unchanged apart from adding T3 (Claude Code headless on
  the Mac mini, Sonnet, read-only search permissions as S0, 20 minutes, fresh session, no installs or network).
- **Outcome:** `uses_x` from `sixaids_score.py` (an added line calls X, resolved by import or member rules).
  Also: near-copies of X (token 3-gram Jaccard ≥ 0.5), added lines, cost.
- **Verdict** (`real/analyze_real.py`, the project's paired rule): **T3 better** if T3 − N ≥ 10 points in uses_x share,
  more T3-only than N-only tasks with a two-sided sign test p ≤ 0.05, and leaving out any one repository keeps
  T3-only − N-only > 0; "at a cost" if the median cost or added lines of T3 is above 1.3 × N. **No verdict** with
  fewer than 20 pairs, fewer than 6 discordant pairs, or N above 70%. Otherwise **not shown**.
- **Spend:** at most 110 USD list price for this amendment (study total ≤ 150), enforced per run by the harness.
- Diffs and task texts stay on the Mac; per-run numbers only (`sixaids_run.py --strip`) are committed.

## Amendment 3 (2026-12-21 13:17 KST): a pointed reviewer finding against a generic one

Proposed after the Amendment 2 result and drafted on the MacBook (owner: "그렇게 하자.", 13:14 KST). Approved on the
decision card "초안대로 시작" (13:17 KST): commit this text, a 2-task pilot on the MacBook, then the main run. Nothing
above changes. Nothing below has been run.

Why: Amendment 2 was "not shown" (uses_x N 44%, T3 51%, p=0.21). In most misses the agent never opened X's file
(N 43 of 47, T3 35 of 41), no run wrote a near-copy of X (Jaccard ≥ 0.5), and all 5 N-only tasks were T3 runs that
changed nothing. The open question for MergeGrade: when a reviewer names the existing function, does the agent use
it? The earlier hint studies answered a different question. In DEDUP H and LINEHINT L/W, the hint was a ranked list
from a retrieval tool, and that list held X in only 4 of 21 N diffs (LINEHINT stage 1). Here the finding names X
exactly. This measures the ceiling of a correct MergeGrade finding, not a detector.

- **Tasks:** the Amendment 2 tasks where condition N made a non-empty change and did not use X. That is 41 tasks
  from the stored N runs (twins-real-dev.jsonl and twins-real-eval.jsonl, 47 misses minus 6 empty diffs), both
  splits. No new task is built.
- **Start state:** a worktree at the task's base commit with N's stored final diff applied
  (`git apply --unidiff-zero`; the diffs are -U0 and none was cut at 40,000 characters). A task whose diff does not
  apply cleanly is left out and counted. The start state is checked: uses_x must be false on it.
- **Session:** fresh (no resume), so both conditions start from the same files and the same text. Prompt: the task
  text, then "You already made a change for this task in this working copy (see `git diff`). A reviewer left this
  comment on it:", then the condition's comment, then the standard footer.
- **Conditions** (one run each per task; order per task from a seeded draw, seed 20261221):
  - **G (generic comment):** the Amendment 1 T3 sentence, unchanged.
  - **P (pointed comment):** "Your change re-implements logic that `<x_def_path>`:`<x>` already provides. Use that
    function (or generalise it) instead of your own code. If it truly cannot do the job, say what it lacks and keep
    your code." X's path and name come from the task (the maintainer's PR). Nothing else from the PR is shown.
- **Harness:** a new `real/pointer_real.py` on the `sixaids_run.py` machinery. It uses the same permissions, model
  (Sonnet), 20-minute limit, scorer (`sixaids_score.py`, uses_x with Amendment 4 resolution) and disk guard. The
  harness code is committed before the first run. A pilot on 2 tasks checks the start state and both prompts. Pilot
  runs are kept if nothing changes.
- **Outcome:** uses_x on the final diff against the base commit. Also recorded: zero-change runs (diff equals N's),
  declines with a stated reason (P answers that name what X lacks, counted by one reader from the answer), X's file
  opened, near-copies, added lines and cost.
- **Wrong swap** (reported, not deciding): from the diff, one reader judges whether the new call changes behaviour
  the task needs (for example, it throws where the code returned null). The reader sees the diff and the task
  without the condition label.
- **Verdict** (same paired rule as Amendment 2, `real/analyze_pointer.py`):
  - **P better** if P − G ≥ 10 points in uses_x share, there are more P-only than G-only tasks with a two-sided sign
    test p ≤ 0.05, and leaving out any one repository keeps P-only − G-only > 0.
  - **"at a cost"** if P's median cost or added lines is above 1.3 × G.
  - **No verdict** with fewer than 20 pairs, fewer than 6 discordant pairs, or G above 70%.
  - Otherwise **not shown**.
- **Reading fixed in advance:**
  - If P is better, a correct MergeGrade finding is acted on, and the next question is detection: a separate
    preregistration for a detector that names X from N's diff without the PR, judged against this P result as its
    ceiling.
  - If P is not better, naming the function is not enough. Agents decline or stall even when told where X is.
    MergeGrade's agent-facing output would then need more than a pointer, and the declines' stated reasons are the
    lead.
- **Spend:** at most 40 USD list price, enforced per run by the harness (expected about 20 USD for 82 runs at
  Amendment 2's 0.20 to 0.25 USD per run). Study total stays within the owner's approvals.
- **Records:** diffs, prompts and answers stay on the MacBook. Per-run numbers only (`--strip`) go into git.
- **Not part of this amendment:** a realistic detector (LINEHINT stage 1 showed retrieval finds X in few N diffs),
  other models, and repeat runs.

## Amendment 4 (2026-12-21 20:04 KST): can a model-free detector point at X from the agent's own diff?

Owner: "진행해" (20:04 KST) after Amendment 3 ("P better": a `path:name` finding gets X used on 22 of 41 tasks at
0.73× cost). Amendment 3 named X from the maintainer's PR; a product has only the agent's diff. This amendment
measures how often a detector with no model call finds X from that diff, tied to the diff lines it would replace.
No agent runs, no model calls. Nothing has been run.

- **Tasks:** the 41 Amendment 3 tasks. Input per task: condition N's stored -U0 diff (Amendment 2) and the task's
  base commit; X and its file from `sixaids-tasks.csv` (wsecnd 372f7e1), used only for scoring.
- **Detectors (frozen code, run as is):**
  - **L:** `slop-checks/line_hint.py` (wsecnd, LINEHINT stage 1; BM25 over each added hunk's identifiers, calls,
    strings and constants against existing functions described by body and call sites; top 5 per query, up to 8
    queries).
  - **I:** `slop-checks/parts_norm.py` arm I (PARTS; small helper bodies, ≤15 lines, inlined in added code; token
    3-gram Jaccard, fixed threshold 0.25).
  - **L∪I.**
- **Hit:** X (name and defining file) is among a detector's findings for some query/hunk of N's added lines. Also
  recorded: X at rank 1 of its query; findings per task (the reviewer's load; a finding = one function named for
  one hunk); whether the hit's hunk overlaps the 10 tasks where Amendment 3's P was declined as "no matching code".
- **Bar (fixed here):** a detector is **"worth wiring"** if it hits X on ≥ 21 of 41 tasks (half) with a median of
  ≤ 10 findings per task. With Amendment 3's acceptance (51–54%), that would turn about a quarter of the missed
  reuses into reuses. Otherwise **"not yet"**. The earlier bar on 21 A tasks (LINEHINT stage 1: 11) is the same
  half rule.
- **Reported, not deciding:** expected yield = hits × 0.51 (P acceptance, corrected), per detector; hits on the 31
  tasks that are not "no matching code".
- **Environment:** cloud, Python venv with tree-sitter 0.27.0 and grammars javascript 0.25.0, typescript 0.23.2,
  python 0.25.0, java 0.23.5; repositories shallow-fetched at each base commit. The N diffs come from the MacBook
  (`twins-real-dev.jsonl`, `twins-real-eval.jsonl`) and stay out of git; git gets per-task numbers only.
- **Spend:** 0 USD.
