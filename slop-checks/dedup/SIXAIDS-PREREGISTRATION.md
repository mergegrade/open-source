# Six aids that give an agent a repository map or show it the cost of copies (preregistration, 2026-12-19)

Asked by the project owner on 2026-12-19 23:10 KST ("너가 제시한 아이디어 6개 모두 구현해보고, 검증하기 위한 계획을
세워보자"); plan approved on the decision card at 23:18 KST ("전체 승인, 상한 250달러"). Plan document: Claude Doc
"에이전트에게 저장소 지도와 중복의 대가를 주는 여섯 방법: 구현·검증 계획". Follows the earlier no-verdict results
(V, L, W, W0, S0, S2, O; JOBSEARCH, PARTS) and the reading that agents mostly fail to find X, and decline it over small
behaviour differences when they do.

Nothing below has been run. Each stage's rules are fixed here before its data are looked at.

## Tasks (source M)

1. **Pool:** the clean candidates of the M scan under TASKSOURCE-PLAN.md Amendment 3 (tasksource-m3*.csv), capped at 5
   per repository. If the capped share of checked PRs is below 5%, this plan stops for lack of tasks. Between 5% and 10%,
   the owner's approval of this plan counts as the decision to proceed.
2. **One task:** start at the PR's base commit. The task text is the PR title and body, with X's name, X's path and any
   code block that calls X removed. A task whose remaining text still names X's file or describes X's call site by line
   is left out.
3. **Scope:** if the PR changes more than 3 non-test source files, the task is limited to the file that calls X plus
   the files whose changes that file needs (imports added by the PR). The text says which files to change.
4. **Split:** repositories are shuffled with seed 20261221. The first repositories up to at least 30 tasks form
   development, and the rest form evaluation, which needs at least 60. With fewer than 90 tasks, development keeps 30
   and evaluation takes the rest. If evaluation has fewer than 40, the run stops after development and the owner
   decides.
5. **No future data:** every aid is built only from the base commit and records dated before it. The task PR, later
   commits and later reviews are never used.
6. **The 22 AIDev tasks** are not part of this plan. They have been reused in more than five rounds.

## Harness

- As in LINEHINT-SEARCH-PREREGISTRATION.md (dedup_run_c.py at 63e8971): Claude Code headless on the Mac mini, logged in
  with the owner's subscription, model Sonnet, fresh session per run, read-only search permissions as S0, no
  installs, no network.
- Limit: 20 minutes per run, since tasks implement a whole change.
- Base prompt (condition N): the task text, then the standard footer. The base prompt has no reuse instruction.
- Aids arrive as files under `.agent-notes/` in the working tree, plus one fixed sentence before the footer naming the
  file: "This repository keeps notes for coding agents in `<file>`. Read it before you start." Condition F gets its
  own sentence (below).
- Condition order within a task is shuffled with seed 20261221.

## Outcome

- `uses_x`: an added line of the final diff calls X, resolved as in Amendment 3 (member calls per Amendment 2 rule 3,
  bare calls per Amendment 3).
- Also recorded: X's defining file opened (Read tool, or cat/head/tail/sed of that file) before the last edit; a new
  function whose normalized token 3-gram Jaccard with X is at least 0.5 (a near-copy of X); the files changed parse
  (Python `ast`, TypeScript and JavaScript with the TypeScript parser); cost; added lines; searches; files opened.
- Wrong swap: the diff replaces code with a call to a different existing function that changes behaviour, judged from
  the diff by one reader. Counted per condition.

## The six aids

### A. Reuse notes learned from reviews and earlier reuse

- **Build:** for each task repository, two record sources dated before the task's base commit:
  (i) review comments passing the Source R machine check (Amendment 1), and
  (ii) merged PRs passing the Source M rules (Amendments 2 and 3), from up to 200 merged PRs listed before the base
  date.
- **Lines:** each X they point to becomes one line, `- <what it does, at most 12 words> -> path:name`. Haiku writes the
  "what it does" from X's body alone, not from comment text. Lines are deduplicated by X, newest first, at most 200.
- **File:** `.agent-notes/reuse.md`.
- **Precheck:** the share of tasks whose X has a line in that task's notes.
- **Pass:** at least 20% of tasks and at least 15 tasks.
- **Comparison:** A against N, on the tasks whose notes contain X. The all-task estimate (share × difference) is
  reported, not judged.

### B. Index of small functions by what they do

- **Build:** at the base commit, every function and method in a non-test source file with a body of at most 20 lines
  (the M cap on X).
- **Lines:** Haiku writes a one-line "what it does" from the body.
- **Files:** `.agent-notes/helpers.md` lists each directory with its function count and a one-line summary.
  `.agent-notes/helpers/<dir>.md` lists that directory's functions as `- <what it does> -> path:name(signature)`. The
  agent opens the directory files it wants.
- **Precheck:** the share of tasks whose X appears in its directory file, and the size of `helpers.md` (characters / 4
  as tokens).
- **Pass:** X present in at least 80% of tasks, and a median `helpers.md` size of at most 20,000 tokens. If the size
  fails, directories are merged up one level until it passes; the rule is fixed in the development stage.
- **Comparison:** B against N, all tasks.

### C. Notes the agent keeps for itself

- **Chains:** tasks of a repository with at least 3 tasks, ordered by base date, at most 5 per chain.
- **Writing:** the footer of every chain run in C adds: "Before you finish, append to `.agent-notes/self.md` one line
  for each existing function you called and each helper you created: `- <what it does> -> path:name`."
- **Reading:** the next task in the chain starts at its own base commit, with the previous `self.md` copied in.
- **Precheck (proxy):** among chain tasks after the first, the share whose X is called or changed by the merged diff of
  an earlier task in the same chain.
- **Pass:** at least 25% and at least 15 such tasks.
- **Comparison:** C against N, on chain tasks after the first.

### D. Bug fixes that missed a copy (a check, not an agent condition)

- **History:** in the 50 M repositories, commits from 2025-07-01 to 2026-12-15 whose message matches
  `\b(fix|fixes|fixed|bug)\b` or `#\d+`.
- **Hunks:** each changed hunk of at least 3 changed lines in a non-test source file.
- **Candidate:** a block of at least 6 lines in another file of the parent tree, untouched by the commit, whose
  normalized token 5-gram Jaccard with the pre-fix hunk window is at least 0.6.
- **Sample:** 60 candidates, seed 20261221, at most 3 per repository.
- **Readers:** two readers label each independently as "the copy needed the same fix: yes / no / unclear". The readers
  are Claude in the cloud and codex on the Mac, seeing the fix hunk and the copy.
- **Reported, not deciding:** whether a later commit within 365 days changed the copy's lines.
- **Pass:** reader agreement at least 70%; at least 30 candidates; precision (both yes, among candidates both readers
  labelled) at least 70% with a 95% Wilson lower bound of at least 60%.
- **If it passes:** it becomes a MergeGrade check candidate (its own approval) and the source of E.

### E. Incidents told as stories

- **R (rule only):** `.agent-notes/lessons.md` with one rule line: "If a function in this repository already does
  what you need, call it instead of writing a new one."
- **E (rule and stories):** R's file plus up to 3 stories from D cases that both readers labelled yes, dated before
  the base: "On <date>, a fix to <path:function> missed its copy in <path:function>, so the same bug stayed there."
- **Precheck:** tasks whose repository has at least one such story.
- **Pass:** at least 15 tasks.
- **Comparison:** E against R, on those tasks. R against N on the same tasks is reported, not judged.
- If D fails, E is not run.

### F. A way to check callers and tests

- **Commands on PATH:**
  - `mg-callers NAME` prints up to 50 call sites (file:line) of NAME in the working tree, resolved as in Amendment 3.
  - `mg-tests NAME` prints test files that call NAME.
- **Running tests:** the harness also allows the repository's test command on those files only, when it runs without
  installs or network. Whether it runs is recorded per repository.
- **Prompt:** "Two commands show how an existing function is used: `mg-callers NAME` lists its call sites and
  `mg-tests NAME` lists the tests that call it. Use them before you change an existing function or decide not to
  reuse one."
- **Precheck:** on 50 (repository, name) pairs, seed 20261221, a reader compares `mg-callers` output with a
  `git grep -w` listing read by hand. Also reported: the share of tasks where X has at least one test file.
- **Pass:** at least 95% of pairs exactly right, and at least 15 tasks.
- **Comparison:** F against N, all tasks.
- **Reported, not deciding:** among runs that opened X's file, the share that used X, so a drop in declines can be
  seen on its own.

## Stages

1. Build the tasks once the M scan ends.
2. Build A to F and run the prechecks. An aid that fails its precheck stops, with the reason recorded.
3. **Development:** run the aids that passed, and N, on the development tasks. Only these may change:
   - the note line format;
   - B's directory size rule;
   - the tool output length;
   - each condition's sentence, at most twice.

   Development results are not judged.
4. Commit the frozen settings.
5. **Evaluation:** run once on the evaluation tasks.
6. Analysis and log reading.

If two or more aids pass, their combination may be run once on the evaluation tasks as a reference number, never
judged.

## Rule

- **"<Aid> better":** its `uses_x` rate minus its comparison's rate is at least 20 points; the one-sided sign test on
  discordant tasks gives p <= 0.05 after a Holm correction across the comparisons run in evaluation; and the difference
  stays above 0 with any one repository left out.
- **"Better at a cost":** additionally, median cost or median added lines exceed 1.3 times the comparison's.
- **"With side effects":** wrong swaps plus non-parsing changes exceed the comparison's by more than 3 tasks.
- **No verdict:** for a comparison with fewer than 15 completed pairs or fewer than 6 discordant tasks. For the whole
  evaluation, if N uses X in more than 70% of evaluation tasks (too easy).
- **Otherwise:** not shown.
- **Log reading, reported, not judged:** every run without X is classified as before: X never shown in tool output;
  shown but its file not opened; opened and declined (with the stated reason); a different function used.

## Reading fixed in advance

- An aid helps mainly by cutting "never shown" or "shown, not opened" (A, B, C): the gap is the map.
- F helps mainly by cutting "opened and declined": the gap is checking the risk.
- E beats R: a concrete cost adds to a rule.
- No aid passes while N stays well below 70%: neither a map nor a visible cost is enough at this scale. The next step
  is the owner's call.

## Budget and records

- **Budget:** list-price estimate $95 to $235, stop at $250 list price. Runs use the owner's Claude Code subscription,
  so nothing is billed separately; usage limits may lengthen the schedule. If development's cost per run exceeds
  $0.50, stop before evaluation and ask the owner.
- **In git:** locations, names, counts and per-run numbers only (dedup/sixaids-*.csv, runs-sixaids.jsonl without diff,
  hint, note, answer or comment text).
- **On the Mac outside git:** notes, indexes, task texts, diffs, answers and logs.
- **Mac mini rules:** one heavy job at a time, the 4 GB disk guard, fetches deleted after use.

## Amendment 1 (2026-12-19, after the code commit 1dcbe68, before any task, aid or run)

- F gives `mg-callers` and `mg-tests` only. Running the repository's tests is dropped: it would execute untrusted
  repository code on the owner's Mac. `mg-tests` still shows where X is tested.
- Implementation readings confirmed: A lists up to 200 merged PRs before the base (2 search pages) and keeps only X
  still defined at the base; B's directory one-liners are written by Haiku from that directory's function lines; in C
  the notes sentence appears only when a previous `self.md` exists, the append line always; D's message regex is
  case-insensitive, with 30 minutes per repository; the parse check uses TypeScript 5.9.3.

## Amendment 2 (2026-12-21, after the task pool is known, before any task is built)

- Pool: m3 plus m4 under TASKSOURCE Amendment 4, 87 capped candidates from 25 repositories (6910ba6), before the
  scrub and leak checks.
- D's two readers both run on the Mac: codex as planned, and Claude through Claude Code headless (Sonnet, a fresh
  isolated session per candidate, no tools) in place of "Claude in the cloud", because the candidates' code stays on
  the Mac. The labels, rule and pass bar are unchanged.

## Amendment 3 (2026-12-21, after tasks were built in 372f7e1, before A is built)

Tasks: 84 (87 minus 3 dropped by the leak check), development 32 from 9 repositories, evaluation 52 from 16.

A's second source as written (up to 200 merged PRs before each base, each checked by the M rules) would take about
25 to 60 hours. It changes to:

- Per repository, one pass, newest first, over merged PRs older than that repository's latest task base. Each task
  then uses only records merged before its own base.
- PRs already checked in the m3 and m4 scans are reused without fetching again.
- Each repository's pass runs in a child process killed at 45 minutes. The number of PRs checked is recorded per
  repository.
- A's precheck and pass bar are unchanged, so a thinner note shows up as lower coverage rather than being hidden.

## Amendment 4 (2026-12-21, during F's precheck, before any agent run)

- Resolution gains one re-export hop, both in `mg-callers` / `mg-tests` and in the outcome `uses_x`. A name imported
  from a module of this repository counts as X when that module imports and re-exports X from X's defining file
  (Python `from .x import X` in a package `__init__` or similar module; JavaScript and TypeScript `export { X } from`
  or `export * from`). Without this, calling X through the package's public module, the usual way in some
  repositories, would count as not using X. Calls inside X's own defining file count as well (bare, or `this.` /
  `self.` for a method).
- F's precheck for a pair counts as exactly right when every listed site is a true call of that function, and:
  - with fewer than 50 listed, no true call is missing;
  - with 50 listed (the output limit), there are at least 50 true calls.
  The tool prints the total number of call sites it found.
- Clarification (same day, before F's precheck finished): Python `from .x import *` counts as a re-export of X, as
  JavaScript `export * from` does, when X's name does not start with `_` or the source module's `__all__` lists it.
