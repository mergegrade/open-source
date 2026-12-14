# R1 and R4a: preregistration

Status: written 2026-12-14 before any R1 clone and before any R4a text match was run.
Approved by the user 2026-12-14 15:54 KST (stage 1 of the design "policy documents and AGENTS.md").

The claim under test: open-source maintainers choose policy documents and agent
instruction files, rather than tools, as their means of keeping code maintainable.
Stage 1 answers two of the five questions at no cost: do the documents exist (R1), and
are they cited in code review (R4a). Nothing here says whether the documents work.

## R1: how common the documents are

### Sample

- Frame: `../grader-validity/v2c-repos.csv`, 5,971 repositories with 2,000 stars or more,
  primary language TypeScript, JavaScript or Python, all pushed since 2026-11-01.
- Order: `r1_sample.py` shuffles the frame with `random.Random(20261214)` and writes
  `r1-order.csv`. Repositories are processed in that order.
- A repository is valid when the clone succeeds, the tree lists at least one file, and the
  head commit of the default branch is dated 2026-09-15 or later (90 days before 2026-12-14).
- The sample is the first 600 valid repositories in the order. Invalid ones are kept in
  `r1-repos.csv` with their status and are not replaced by choice.

### What is read

`git clone --depth 1 --filter=blob:none --no-checkout`, then `git ls-tree -r HEAD`. Only
paths and modes are read for detection. The text of a matched file is fetched to measure
its size; that text is kept outside this repository and is never committed.

### Detection rules (fixed in `r1_detect.py`, case-insensitive)

Agent instruction files:

| class | paths |
|---|---|
| agents_md | `AGENTS.md`, `AGENT.md` |
| claude_md | `CLAUDE.md`, `CLAUDE.local.md`, `.claude/rules/**` |
| cursor | `.cursorrules`, `.cursor/rules/**` |
| copilot | `.github/copilot-instructions.md`, `.github/instructions/**.instructions.md` |
| gemini | `GEMINI.md` |
| windsurf | `.windsurfrules`, `.windsurf/rules/**` |
| cline_roo | `.clinerules` (file or directory), `.roorules`, `.roo/rules*/**` |
| junie | `.junie/guidelines.md` |
| kiro | `.kiro/steering/**` |

Policy documents:

| class | paths |
|---|---|
| contributing | a file named `CONTRIBUTING` with any or no extension |
| style_guide | a file named style guide, styleguide, style, coding style / standards / conventions / guidelines, code style, conventions (`.md`, `.rst`, `.txt`, `.adoc` or none) |
| ai_policy | a file whose name joins ai / genai / llm with policy, usage, use, contributions, guidelines or disclosure |
| pr_template | `pull_request_template` at the root, in `.github/` or `docs/`, or under `.github/PULL_REQUEST_TEMPLATE/` |

Scope. `root`: the file is at the repository root, or in its tool's directory at the root
(`.github/`, `.cursor/`, `.claude/`, `.windsurf/`, `.clinerules/`, `.roo/`, `.junie/`,
`.kiro/`); for contributing, style_guide and ai_policy also a direct child of `.github/`,
`docs/` or `doc/`. `nested`: anywhere else. `excluded`: any path with a segment named
node_modules, vendor(s), third_party, fixture(s), `__fixtures__`, testdata, example(s),
sample(s), template(s), snapshot(s), dist or build; these are not counted anywhere.

A symlink counts as the file it points to when the target is in the same tree. A file
with no non-blank line does not count.

### Measures

- Primary A: share of the 600 repositories with at least one agent instruction file at
  root scope.
- Primary P: share with at least one policy document at root scope.
- Secondary: each class on its own; P without PR templates; A including nested files;
  both / only one / neither; A by language and by stars (2,000 to 4,999, 5,000 to 19,999,
  20,000 and more); size of the agent files (bytes, non-blank lines); AGENTS.md and
  CLAUDE.md pointing at each other; whether the contributing guide's text names AI tools
  (`AI`, `LLM`, `Copilot`, `ChatGPT`, `Claude`, `generative`); for root agent files, the month
  they were first added, from `git fetch --shallow-since=2025-01-01` (an add at the shallow
  boundary is reported as "before 2025").

### Verdict

- "Agent instruction files are common": A is 25% or more and the lower end of its Wilson
  95% interval is 20% or more. Otherwise "not common at this bar".
- "Policy documents are common": the lower end of the Wilson 95% interval of P is 50% or more.
- Gate to stage 2 (R2 content, R3 choice): at least 60 of the 600 repositories have a root
  agent instruction file. Below that, stage 2 is not run on agent files.
- Earlier studies for reference only: 5% of 10,000 repositories (arXiv 2510.21413, 2025),
  50% to 66% of repositories that already merge agent pull requests (arXiv 2611.02383).

## R4a: are the documents cited in code review

### Data

`../grader-validity/v4-comments.jsonl` joined with `v4-labels-final.jsonl`: every top-level
human review comment that V4 labelled, 2,335 comments in 28 repositories (552 labelled M,
a maintainability remark; 1,783 labelled O, anything else). The labels are used as they are.
(The design document said 1,948; the committed label file holds 2,335 and that is the set.)

### Measure (fixed in `r4a_analyze.py`)

A comment "cites a document" (strict) when its body matches one of:

- a file name: `CONTRIBUTING`, `AGENTS.md`, `CLAUDE.md`, `copilot-instructions`, `.cursorrules`,
  "cursor rules";
- a named guide: style guide, coding style / standards / conventions / guidelines,
  code style, contributing guide / guidelines / docs, contribution guide / guidelines,
  developer / development / maintainer guide or docs, guideline(s);
- a link whose URL contains contributing, style-guide, styleguide, coding-style,
  coding-standards, coding-conventions, guidelines, conventions, AGENTS.md or CLAUDE.md.

Reported beside it, not part of strict:

- external standard: PEP 8, PEP 257, numpydoc, Google / Airbnb style;
- convention appeal (broad): "convention(s)", "we usually / typically / generally / always /
  never / prefer / tend to / try to / avoid", "in this repo / codebase / project",
  "elsewhere", "rest of the code / codebase / file", "consistent with".

Text inside fenced code blocks and suggestion blocks is removed before matching.

### Verdict

- "Documents are used in review": the strict share among M comments is 10% or more.
  Otherwise "rarely cited".
- Reported with it: a 95% interval from 2,000 bootstrap resamples of repositories
  (seed 20261214); the same share among O comments and the M minus O difference; the
  broad share; shares per repository beside whether that repository has a contributing
  guide, a style guide and an agent instruction file today (R1 rules on its head).
- Hand check, reported beside the rule-based number and never replacing it: every strict
  hit is read and marked as citing a project document or not; 100 M comments without a
  hit (seed 20261214) are read for missed citations.

## Limits known in advance

- The frame is popular, active TypeScript, JavaScript and Python repositories.
- A file that exists is not a file that is used; R1 says nothing on use.
- R4a sees review comments on merged pull requests of 28 large repositories; most are
  from 2026, some from 2024 and 2025, before many agent files existed.
- A reviewer can apply a documented rule without naming the document; R4a counts only
  the naming, so it is a lower bound on use.
