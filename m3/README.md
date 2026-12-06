# M3 candidate repositories: AI-agent PRs vs human PRs

Candidates for M3, a public benchmark that grades merged pull requests written by AI coding agents
and by people in the same repositories. This step only searches GitHub (read-only); nothing has
been graded yet.

**Criteria:** at least 10 merged PRs by an AI-agent bot account and at least 10 merged human PRs,
merged 2026-06-01..2026-11-30, in a repository written mostly in JavaScript, TypeScript or Python.

**Result:** [`candidates.tsv`](candidates.tsv): 32 repositories, 27 meeting the criteria. Counts were
taken on 2026-12-06.

## How it was produced

1. **Agent PRs, all of GitHub** ([`scripts/search.py`](scripts/search.py)), GitHub search API,
   `per_page=100`, up to 10 pages each:

   ```
   is:pr is:merged author:app/copilot-swe-agent merged:2026-06-01..2026-11-30      (240,615)
   is:pr is:merged author:app/devin-ai-integration merged:2026-06-01..2026-11-30   (159,982)
   is:pr is:merged author:app/claude merged:2026-06-01..2026-11-30                 (61,330)
   is:pr is:merged author:app/chatgpt-codex-connector merged:2026-06-01..2026-11-30 (0: Codex PRs are opened by the person, not the app)
   is:pr is:merged author:app/openhands-agent ...                                   (422: no such app)
   is:pr is:merged author:openhands-agent merged:2026-06-01..2026-11-30            (57, user account)
   ```

   Search returns at most 1,000 results per query, so step 2 slices the same queries.

2. **Sliced by language and period** ([`scripts/search2.py`](scripts/search2.py)): each bot above with
   `language:python`, `language:typescript`, `language:javascript` and
   `merged:2026-06-01..2026-08-31` or `merged:2026-09-01..2026-11-30` (24 queries, up to 1,000
   results each). Results were grouped by repository: 4,589 repositories, 741 with at least 5 agent
   PRs in the sample.

3. **Stars and language** ([`scripts/stars.py`](scripts/stars.py)), GraphQL `repository { stargazerCount
   primaryLanguage isFork }`: kept 29 repositories with ≥ 300 stars, not forks, primary language
   not C. Added the four pilot repositories (microsoft/vscode-python-environments, debugpy,
   agent-framework, rushstack).

4. **Exact counts per repository** ([`scripts/counts.py`](scripts/counts.py)), GitHub search
   `total_count`, for `R` each repository and `W` = `merged:2026-06-01..2026-11-30`:

   ```
   merged_total:  repo:R is:pr is:merged W
   per bot:       repo:R is:pr is:merged author:app/<bot> W
   human:         repo:R is:pr is:merged W -author:app/copilot-swe-agent -author:app/devin-ai-integration
                  -author:app/claude -author:app/dependabot -author:app/renovate -author:app/github-actions
                  -author:app/pre-commit-ci -author:app/copilot-pull-request-reviewer
                  -author:app/renovate-bot -author:app/mergify
   ```

## Columns

`repo`, `language` (GitHub primary language), `stars`, `copilot_swe_agent`, `devin_ai_integration`,
`claude` (merged PRs by each bot in the window), `agent_total`, `human`, `merged_total`,
`js_ts_python`, `meets_criteria`, `note`.

## Known limits

- **Sampling:** the candidate list comes from search samples (1,000 results per query), so
  repositories with few agent PRs can be missed. OpenHands had too few PRs to matter.
- **Human count:** `human` removes only the bots listed above. Other bot accounts, and people who
  merge an agent's work under their own name (Codex, Claude Code run locally), count as human.
- **Agent mix:** some repositories are dominated by one bot (Devin in litellm, airbyte, kody),
  so per-bot comparisons should be stratified by repository.
- **Language:** microsoft/BotFramework-WebChat reports HTML as its primary language; its code is
  mostly TypeScript.
