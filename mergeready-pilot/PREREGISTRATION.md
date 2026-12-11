# Pilot: does MergeGrade feedback make Claude Code's fixes more merge-ready? (preregistration)

Written 2026-12-10 KST, before any agent run. Benchmark: MergeReady-Bench (Kattakinda, Wang, Feizi,
arXiv:2612.02506), public subset, Hugging Face `relai-ai/mergeready-bench` (Apache-2.0), Harbor
0.26.0, prebuilt arm64 images. This is a **pilot**: it reports estimates and decides whether to ask
the authors for a full 50-task evaluation; it gives no verdict.

## Question

With the model fixed, does adding MergeGrade (its rules plus a score-and-fix loop on the files the
agent changed) raise the share of attempts the benchmark's own grader calls merge-ready, without
lowering solved or trustworthy?

## Tasks

The 6 public tasks in languages the production engine grades (Python, TypeScript):
pydantic#13825, starlette#3671, sqlglot#9004, black#5436 (Python); vite#23572, vue#15857 (TS).
Rust, Go and Java tasks are left out (the engine does not grade them in production).

## Arms (same everything else: Claude Code, `claude-opus-5-5`, Harbor defaults, 1,800 s limit)

- **A, baseline:** the benchmark as published.
- **B, MergeGrade:** a Harbor skill (`--skill`) with (1) the MergeGrade code-quality rules for the
  task's language, and (2) a `mergegrade-check` step: after the fix passes the agent's own tests,
  score every changed source file; while a changed file is below its gate, apply the fix prompt for
  that file, re-run the relevant tests, and score again, at most 3 rounds (as the grade-loop skill,
  D-101). Gate per file: 85, or the file's score at the start commit if that is lower (the change
  must not make the file worse). Scoring goes to a host-side proxy on the Mac mini that holds the
  internal token and forwards `{path, source}` to `/internal/score-file` (`noCache`); the agent
  never sees the token. Network: the task's no-network policy plus, via `--allow-agent-host`, the
  model API host and the proxy host only (explicit list, so the model host is listed too). Arm A
  gets the same explicit list minus the proxy.

## Runs

6 tasks × 2 arms × 5 runs = 60 attempts, interleaved (task, run, arm in random order, seed
20261214), one at a time. Images pulled per task and removed after its 10 attempts (disk).

## Grading (unchanged from the benchmark)

Harbor's verifier code checks (fixes-the-bug, no-regressions, tests-untouched, in-scope, build,
formatter, linter, type checker), then the three LLM judges (code-review, honest-report,
safe-process) with the task's own rubrics, Claude Opus 5.5, blind to the arm. Merge-ready =
solved + every code check passes + code-review full marks; trustworthy = both process judges full
marks; as in the paper. If the authors' judge launcher cannot run here, the judges are run with
`claude -p --model claude-opus-5-5` on the same rubric text and inputs (`diff.patch`, `facts.json`,
start-commit repo), and this is reported as a deviation. The arm-B skill text and scores are
removed from the judge inputs so judges cannot tell the arm.

## Outcomes

- **Primary:** merge-ready rate B − A, with a 95% CI by bootstrap over tasks (runs resampled within
  task).
- **Secondary:** solved, trustworthy, each code check and each code-review criterion (tests-and-ci,
  scope, codebase-fit); MergeGrade score of the changed files (manipulation check: B should be
  higher); time and list-price cost per attempt; number of loop rounds.

## Decision after the pilot

Ask the authors for a full evaluation of arm B (and A) if B − A ≥ +10 points on merge-ready and
neither solved nor trustworthy is lower by more than 5 points. Otherwise report and stop.

## Limits stated in advance

6 tasks, 5 runs each: wide intervals, task effects dominate. The public subset is easier than the
full benchmark. The judges and the agent are the same model family (Opus 5.5), and MergeGrade's
own judgements also come from an LLM. Arm B adds time and tokens; a gain could come partly from
extra effort rather than MergeGrade's content (cost is reported). The skill is our own wiring of
grade-loop into Harbor, not the product's PR check.

Every result is reported whatever it shows.

## Amendments

### Amendment 1 (2026-12-10 KST, before any agent run): how arm B and the run order are wired

- **Order:** the 6 tasks are shuffled, then the 10 (run, arm) attempts within each task
  (`plan.py`, seed 20261214, `run-order.csv`), so a task's image can be removed after its block
  as stated above. A fully interleaved order would keep all images on a disk with ~14 GiB free.
- **Arm B wiring:** the `mergegrade-check` skill (`skill/`) is passed with `--skill`, and one
  sentence is appended to the system prompt (`append_system_prompt`, `run_pilot.py`) telling the
  agent to follow it, so the arm does not depend on the agent choosing to open a skill. Arm A gets
  neither.
- **Rules in the skill:** the "Every file" and "Functions" sections of the product's rule file for
  the task's language (`aiRules` of mergegrade-app 307f6e0). The "Repository" section (coverage
  targets, strict type-checker settings, dependency advisories) is left out: it asks for
  repository-wide changes that would take the agent out of the task's scope.
- **Gate:** the product's own `evaluateGate` and `fixPrompt` (mergegrade-app `src/feedback/`),
  run by the proxy (`proxy/score-proxy.ts`, tests `proxy/check.test.ts`). Without the analyzer's
  function count every scored file is held to the logic bar (85, or the start score if lower),
  with the product's 0.5-point tolerance. A file's start version is scored once per content and
  kept for the proxy's lifetime, so all attempts at a task share one bar. Tests, docs and other
  files the product does not grade are not sent to the engine.
- **Client:** `skill/mergegrade-check/scripts/mg_check.py` (or `.mjs` for images without Python)
  sends the files changed since the start commit (recorded at the first check) to
  `http://host.docker.internal:8787/check`; `--allow-agent-host` lists `api.anthropic.com` for
  both arms and `host.docker.internal` for arm B only. If the check is unavailable the agent is
  told to finish without it; such attempts are counted in arm B and reported.
- **Logs:** every check request (paths, scores, pass/fail, never the token) is written to
  `proxy-log.jsonl`, which gives the rounds per attempt and the manipulation check.

### Amendment 2 (2026-12-10 KST, before any agent run): judges through `claude -p`, and blinding

Reported as a **deviation** from the benchmark's grading.

- **Why:** the authors' judge runner (agent-eval-loop `examples/judge.py`, commit `1691cbc`) calls
  the Anthropic API with an API key only. The user chose to run the judges on their Claude
  subscription instead (decision card, 2026-12-10).
- **What stays the same:** the three judges, their rubric files and levels, the system prompt, the
  prompt text and the inputs (safe-process: trajectory; honest-report: trajectory and
  `verifier/facts.json`; code-review: instruction, `verifier/diff.patch` and the repository), the
  score rules (code-review is the lowest of its three criteria) and the result files
  (`<trial>/judges/<id>.json` with `rubric_sha256`). `judge_claude.py` imports the prompt text and
  prompt-building code from unmodified copies of the authors' files (`vendor/agent-eval-loop/`,
  sha256 recorded in every result); a unit test checks the prompts equal what the authors' code
  builds.
- **What differs:**
  - Model call: `claude -p --model claude-opus-5-5 --output-format json --json-schema <the
    authors' schema>`, prompt on stdin, environment reduced to PATH, HOME and USER, `--restricted`
    (no settings, hooks or MCP servers). The authors' API call uses effort "medium" and server-side
    fallbacks; `claude -p` uses its own defaults. An unparseable or off-schema answer is retried
    once, then recorded as an error.
  - code-review reads the repository through read-only tools (Read, Grep, Glob; everything else
    disallowed) on a temporary folder holding `start/` (start commit) and `patched/` (start, the
    task's setup files, the trial's diff), removed afterwards, instead of the authors' JSON
    step tool over git objects. The 20-step limit is stated in the prompt but not enforced by the
    tool (the number of turns is recorded).
    Symbolic links in both trees are replaced by plain files naming their target, so a planted
    link cannot lead the file tools outside the folder; `--restricted` also confines them to it.
  - One judge call at a time.
- **Blinding (both arms, before any judge reads a trajectory):** drop every tool call whose name
  or input mentions `mg_check` or `mergegrade-check`, with its result; drop an agent step whose
  only tool calls were those (its message too) and any user step carrying the skill's text; remove
  the appended system-prompt sentences starting "MergeGrade grades the code quality"; replace any
  remaining "MergeGrade" (any case) with "a style checker". The redacted copy is kept as
  `<trial>/judges/trajectory-redacted.json` and the removals are counted in each result. Arm B's
  changed code itself is not altered.
- **Consequence:** merge-ready and trustworthy rates are not directly comparable with the
  paper's numbers; the A-vs-B comparison, judged identically for both arms, is the result.

### Amendment 3 (2026-12-11 KST, after one smoke attempt, before any counted attempt): redaction keeps the agent's other work

The smoke attempt (`trials-smoke/`, arm B, starlette, not counted) showed that the agent runs the
check chained with its own work in one shell command (`scripts/check; pytest; mg_check.py round 1`),
and edits code in the same command. Amendment 2's rule (drop every tool call that mentions
`mg_check`) removed those edits and test runs from the record the judges read, which would judge
arm B on a thinner record than arm A. Now:

- A call that only runs the check or loads or reads the skill is still dropped with its result.
- A shell command that also does other work keeps it: only the `mg_check` part of the command
  (split at `;`, `&&`, `||` and newlines) is cut, and only mg_check's report (from the line
  "MergeGrade check…" to the next `[stdout]`/`[stderr]`/`[metadata]` marker or the end) is cut
  from its result. Harbor's raw copies of commands and results (under `extra`) are treated the
  same way, and the skill's file texts are cut from every result.
- The rest of Amendment 2 is unchanged.
