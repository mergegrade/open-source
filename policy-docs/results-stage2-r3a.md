# Stage 2, part 1: R3 A results (2026-12-14)

Preregistration: `PREREGISTRATION-R2-R3A.md` (commit 1ac94bd, before any workflow was read).
Generated report: `results-r3a.md`. The verdict for sample A needs R2 and is added when R2 is done.

## What the 600 repositories show (rule-based; hand-checked numbers in brackets)

- 3,654 workflow files read; 87 repositories have no workflow.
- Level 0 (no automated means found): 223 (224). Level 1 (formatter, linter or type checker): 228 (230).
  Level 2 (quality gate): 103 (103), of which only 12 (9) are a maintainability service or tool; the
  rest are coverage gates (Codecov, Coveralls, a coverage threshold). Level 3 (AI review or AI agent
  in the pull request flow): 46 (43).
- A maintainability quality service (SonarQube / SonarCloud, Code Climate, Codacy, DeepSource and the
  like) is configured in 15 (12) of 600 repositories, 2.5% (2.0%).
- AI review is where the agent files are: 41 (38) of the 251 repositories with an agent instruction
  file are at level 3, against 5 of the 349 without one. The usual form is `claude-code-action` (22
  repositories) or CodeRabbit (19).
- Repositories with an agent instruction file and neither a maintainability gate nor AI review that
  the tree shows: 202 (207) of 251, 80.5% (82.5%).

## Hand check

Every 2a and level 3 hit was read (`r3a-evidence.csv`); 6 were not real (`r3a-handcheck.csv`):
3 of 15 repositories at 2a (a security scan, a coverage upload, the repository's own name) and 3 of
46 at level 3 (translation only, a cleanup command, a description).

## Limits

- Apps installed without a config file (CodeRabbit, Copilot review, SonarCloud automatic analysis,
  Codecov defaults) leave nothing in the tree, so levels 2 and 3 are lower bounds.
- A lint configuration can hold complexity or length limits; level 1 does not say whether it does.
