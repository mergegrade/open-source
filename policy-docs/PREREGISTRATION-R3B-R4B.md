# Preregistration: R3 B (what projects chose) and R4b (are written rules followed)

Written 2026-12-14, before any discussion thread is collected and before any commit is
measured. Stage 3 of the study in `PREREGISTRATION-R1-R4A.md` and `PREREGISTRATION-R2-R3A.md`.
Approved by the project owner the same day ("3단계 전체 진행").

Known when this was written: stages 1 and 2 and R2 Amendment 1 (`results-stage1.md`,
`results-stage2.md`). The four repositories that prompted the question (sunpy, Point72/csp,
bytewax, gitfourchette) were read before and are excluded from R3 B.

## R3 B: what did projects choose when AI contributions became a quality problem

### Sample (`r3b_collect.py`, run on the Mac mini with `gh`)

- Source: GitHub issues and discussions created on or after 2025-01-01 whose **title**
  contains one of these phrases (case-insensitive): "AI slop", "AI-generated",
  "AI generated", "LLM-generated", "LLM generated", "AI contributions", "AI contribution",
  "AI-assisted", "AI assisted", "vibe coded", "vibe-coded", "generative AI", "AI PRs",
  "AI pull requests". The phrases name the problem and no remedy: none says policy, bot,
  rule, ban, AGENTS.md or review tool.
- Threads with no comment are left out. GitHub search returns at most 1,000 results per
  query; `r3b-search-log.csv` records each query's total and how many were fetched.
- Repository: public, not archived, not a fork, 500 stars or more at collection time.
- Screening (`r3b-screen-prompt.md`): a thread is kept when it is the project deciding how
  to handle AI-assisted contributions **to itself** (code, pull requests, issues). Out:
  feature requests and bugs about AI features of the product, announcements with no
  discussion (no comment by a second person), threads about one single pull request.
  Screening sees the title and the first 1,500 characters of the body, nothing else.
- One thread per repository: the one with the most comments; ties go to the earliest.
- When more than 80 remain, 80 are drawn with seed 20261214. Fewer than 30: no verdict.

### What the labellers see (`r3b_fetch.py`)

Title, body, comments in order (the whole thread cut at 40,000 characters, keeping the
start and the last 10,000), state, and for issues the titles and merge state of pull
requests that reference the thread. Texts stay on the Mac and are not committed.

### Labels (`r3b-prompt.md`, frozen)

For each thread, what the project **decided or did**, not what was proposed:

- `concluded`: yes when the maintainers decided on at least one means below or decided
  explicitly to do nothing; no when the thread is open-ended or was dropped.
- `document`: yes when rules for AI-assisted contributions were written, or agreed to be
  written, into a document people read: a contributing guide, an AI policy, a code of
  conduct, a pull request template or checklist, a disclosure requirement.
- `agent_file`: yes when instructions for coding agents were added or agreed (AGENTS.md,
  CLAUDE.md, Copilot or Cursor instructions).
- `automation`: yes when a program was added or agreed that acts on contributions: a bot,
  a CI check, an action that closes, labels or limits pull requests, an AI or static
  review tool, a required quality gate.
- `ban`: yes when AI-generated contributions are prohibited outright.
- `manual`: yes when the answer is case-by-case handling by maintainers with no written
  rule and no program (close, block, ask).
- Several can be yes at once.

### Labellers and how they are combined

- Two labellers label every thread independently with the same prompt: Claude Code
  headless (`claude -p --model claude-sonnet-5-5`, no tools) and Aside
  (`aside exec --agent claude-code`), one thread per call.
- Against the claim on both sides: `document` and `agent_file` count only when **both**
  say yes; `automation` counts when **either** says yes. `concluded` counts when both say
  yes. Agreement per label is reported.
- The cloud thread cannot read the threads. It recomputes the tables from the two label
  files.

### Measures and verdict

- Denominator: threads both labellers call concluded. Fewer than 30: no verdict.
- "Documents rather than tools (sample B)": `document` or `agent_file` in 60% or more of
  concluded threads, and `automation` in 20% or fewer. Wilson 95% intervals are reported.
- Question 3 as a whole is "yes" when this holds and sample A holds (R2 Amendment 1:
  amended, post hoc); the report says which parts rest on the amended verdict.
- Secondary: each label's share among all sampled threads; `ban` and `manual`; the same
  verdict with bans removed from the document count; `automation` among threads that also
  chose a document; by year of creation.

### Limits known in advance

- Title search finds threads that name the problem in these words; projects that decided
  in chat or in a pull request are missed.
- A thread can end before the project acts. Referencing pull requests are shown to the
  labellers; nothing else of the repository is.
- Both labellers are AI models.

## R4b: after a rule is written into a document, does new code follow it

### Rules (`r4b-patterns.csv`, `r4b-rules.csv`, both committed with this file)

- Starting set: the 200 confirmed rules marked checkable (R2 Amendment 1), 59 repositories.
- A rule is measured when it can be read off added lines with a regular expression.
  `r4b-patterns.csv` holds the library: generic patterns (for example `any` in TypeScript,
  `# type: ignore`, `.forEach(`, `eslint-disable`) and a few repository-specific ones
  (a forbidden import). `r4b-rules.csv` maps each of the 200 rules to a pattern or says
  why it is not measured (needs a parser, is about file names, is too vague, is in a
  language outside the patterns). The mapping was made by reading the rule text only.
- The design named function length, nesting and complexity; these need a parser at every
  commit and are **not measured**. File-length rules are reported separately (new files
  over the stated limit, before and after) and are not part of the verdict.

### Date of a rule (`r4b_dates.py`)

- For each mapped rule: the first commit since 2025-01-01 in which any of the repository's
  policy or agent documents gains the line that carries the rule (`git log -S` on the
  quoted line as it stands today, over the paths R1 and R2 found). A hit at the shallow
  boundary is "before 2025" and the rule is dropped.
- A repository's **event day** is the day on which most of its mapped rules entered
  (ties: the earliest). Only rules that entered on that day are its treated rules.
- Windows by committer date: before = the 90 days before the event day, after = the 90
  days after it; the event day itself is left out. Both windows must lie inside the
  history fetched and before the head commit read in R1.

### Measurement (`r4b_measure.py`)

- Commits: non-merge commits on the default branch in each window. Commits by dependency
  bots (dependabot, renovate) are left out.
- Lines: added lines of files with the pattern's extensions, outside vendored, generated,
  minified, lock and snapshot paths (list in the script).
- Rate: matches per 1,000 added lines.
- Treated: the repository's treated rules' patterns. Control: generic patterns of the same
  language whose subject is **not mentioned** in any of the repository's documents (each
  pattern has a mention expression in `r4b-patterns.csv`, applied to the documents'
  text), measured in the same windows.
- A commit is "agent" when its message has a co-author or generated-by trailer naming an
  AI tool or its author is an AI agent account (list in the script); otherwise "human".

### Analysis and verdict (`r4b_analyze.py`)

- A repository enters when both windows have 500 or more added lines in scope, its
  treated patterns matched 5 or more times in the two windows together, and so did its
  control patterns.
- Per repository: the log of the treated rate ratio (after / before, 0.5 added to counts)
  minus the same for the control. Estimate: the mean over repositories; interval:
  bootstrap over repositories, 2,000 resamples, seed 20261214.
- "Followed": the treated rate falls 30% or more beyond the control (ratio of ratios 0.70
  or lower) and the interval's upper end is below 1.
- Fewer than 20 repositories: **no verdict**; the estimate is shown as descriptive when
  there are 8 or more, and only counts when fewer.
- Secondary, no bar: the treated ratio without a control; the share of repositories whose
  after window still holds a violation of their own rule, and the rate; human and agent
  commits apart in the after window; rules that were already at zero before; file-length
  rules.

### Limits known in advance

- A regular expression over added lines sees neither context nor comments; counts are
  rough and the same roughness applies before and after.
- A linter rule added in the same change is not separated from the document; R5 is the
  controlled test.
- The date is that of today's wording. A rule that was reworded is dated at the rewording.
- Agent commits without a trailer count as human.
