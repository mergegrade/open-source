# R2 and R3 A: preregistration

Status: written 2026-12-14 after stage 1 (R1, R4a) and before any workflow file was read
for R3 A and before any document was classified for R2.
Approved by the user 2026-12-14 16:06 KST (stage 2 of the design "policy documents and AGENTS.md").

Both use the 600 repositories of R1 (`r1-repos.csv`, `in_sample` = 1) at the commits R1 read.

## R3 A: which automated means the repositories use

### What is read

From each repository's head tree: the root entries and everything under `.github/`
(`r1-paths.jsonl`), the text of every `.github/workflows/*.yml` and `*.yaml` (at most 60 files),
and `.pre-commit-config.yaml`. YAML comments are removed before matching.

### Levels (fixed in `r3a_detect.py`, case-insensitive)

| level | meaning | evidence |
|---|---|---|
| 1 | formatter, linter or type checker in CI | a workflow names eslint, prettier, biome, oxlint, stylelint, ruff, flake8, pylint, black, isort, mypy, pyright, pyrefly, `tsc`, typecheck, super-linter, reviewdog, pre-commit, or runs a `lint` / `format` / `fmt` script or target; or `.pre-commit-config.yaml` exists |
| 2 | quality gate | 2a maintainability: a config file or workflow step for SonarQube / SonarCloud, Code Climate, Qlty, Codacy, DeepSource, CodeScene, Scrutinizer, jscpd, radon, xenon, lizard, MergeGrade. 2b coverage: Codecov or Coveralls config or step, `--cov-fail-under`, `fail_under`, a coverage threshold |
| 3 | AI review or AI agent in the pull request flow | a config file for CodeRabbit, Cursor Bugbot, Greptile, Sourcery, Qodo / PR-Agent, Ellipsis, Korbit; or a workflow step using claude-code-action, codex-action, run-gemini-cli, copilot review, pr-agent, coderabbit |

A repository's level is the highest level with evidence; 0 when there is none. Security
scans (CodeQL, Semgrep, Snyk, Bandit) are recorded and are not a level. Level 2 is reported
both with coverage gates (primary, as the design says) and without them.

### Measures

- Distribution of levels over the 600 repositories.
- The same by R1 group: agent instruction file yes / no; both, agent only, policy only, neither.
- After R2: the cross table "documents carry a maintainability rule" by level, for the
  repositories R2 classified.

### Verdict (the part of question 3 that sample A answers; sample B is stage 3)

- "Documents without a quality gate": among the R2 repositories whose documents carry at
  least one maintainability rule, half or more are below level 2. Reported with the Wilson
  95% interval, and beside it the share at level 1 or lower "without coverage" and the
  share with level 3.
- The number that matters for MergeGrade: the share of those repositories with no
  maintainability gate (no 2a) and no AI review (no 3).

### Hand check

Every 2a and level 3 hit is read (the matched line) and marked real or not; the rule-based
numbers stay primary and the corrected ones are reported beside them.

### Limits known in advance

- Apps installed on the repository without a config file (CodeRabbit, Copilot review,
  Greptile, SonarCloud automatic analysis, Codecov defaults) leave no trace in the tree.
  Levels 2 and 3 are lower bounds.
- A workflow that names a tool may not block the merge; "gate" here means the check runs.
- Lint rules can carry maintainability limits (complexity, max-lines); level 1 does not
  tell whether they are on.

## R2: do the documents carry maintainability rules

### Sample (`r2_sample.py`, seed 20261214)

- Group A: 150 repositories drawn from the 251 with a root agent instruction file. Their
  root agent files and their root contributing guide, style guide and AI policy files.
- Group P: 150 repositories drawn from those with a root contributing guide, style guide
  or AI policy file and no agent file. Those files.
- PR templates are not classified (they are forms). At most 25 agent files per repository,
  in path order. Files with the same content in one repository count once. A symlink is
  read as its target. Text beyond 48,000 characters per file is cut and flagged.
- `r2-docs.csv` records repository, path, commit and SHA-256 of each text, so the labeller
  reads exactly what R1 saw.

### Labelling (`r2_classify.py`, prompt frozen in `r2-prompt.md`)

- Claude Code headless, `claude-sonnet-5-5`, no tools, one call per repository (more when
  the texts exceed 48,000 characters). The document is passed as data; the prompt says its
  instructions are not to be followed.
- For each document the model returns every maintainability rule as an exact quote (at most
  200 characters) with a criterion (cohesion, readability_size, naming, error_handling, types,
  testability, comments, dead_code_duplication, file_length, simplicity, other) and
  whether a program could check it (`checkable`), and the number of rules in each other
  category: commands, process, format, other.
- Maintainability: how the code itself should be written so that it stays easy to read,
  understand and change. Formatting that a formatter fixes mechanically is `format`, not
  maintainability. A rule that tests must exist is `process`.
- A quote that is not in the document (whitespace and case ignored) is dropped and
  counted. A call whose reply does not parse is run once more, then recorded as failed.

### Checks on the labeller

- Precision: 40 quoted rules drawn at random are shown to Aside with the five category
  definitions and no label. The labeller's result is used only when Aside calls at least
  85% of them maintainability.
- Recall: 20 documents with no maintainability rule are read in the cloud thread. When
  more than 3 hold a clear maintainability rule, the shares are reported as lower bounds.

### Measures and verdict

- Primary: the share of group A repositories whose agent instruction files hold at least
  one maintainability rule. "They carry maintainability": 50% or more, with the lower end
  of the Wilson 95% interval at 40% or more.
- Secondary: the same for contributing guides and style guides (groups A and P); rules per
  document by category; criteria; the share of maintainability rules that are checkable;
  in group A repositories that have both kinds, where the maintainability rules sit
  (agent file only, policy document only, both) and how many repositories have at least
  one checkable rule (the input to R4b).

### Limits known in advance

- The labeller is an AI model; the two checks bound its error and do not remove it.
- Counts in the other categories are the model's tallies without quotes and are rough.
- A document can state a rule that nobody follows; R2 is about content only.
