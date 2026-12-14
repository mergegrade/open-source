# R4a results: are the documents cited in code review

Comments: 2336 labelled top-level human review comments in 28 repositories.

| measure | M comments | 95% (repositories resampled) | O comments | M minus O, points |
|---|---|---|---|---|
| cites a document (strict, primary) | 3 / 552 (0.5%) | 0.0% to 1.8% | 3 / 1784 (0.2%) | +0.4 (-0.2 to +1.5) |
| names an external standard | 0 / 552 (0.0%) | 0.0% to 0.0% | 0 / 1784 (0.0%) | +0.0 (+0.0 to +0.0) |
| document or convention appeal (broad) | 16 / 552 (2.9%) | 1.5% to 4.0% | 34 / 1784 (1.9%) | +1.0 (-1.1 to +2.4) |

**Verdict:** documents are rarely cited in review (bar: strict share among M of 10% or more).

Strict hits by class: file_name 1, named_guide 2, link 3.

## Hand check

- Strict hits read: 6; citing a project document: M 1, O 2.
- M comments without a hit read: 100; missed citations: 0.

## Per repository (strict)

| repository | M citing / M | O citing / O | documents at head |
|---|---|---|---|
| TanStack/query | 0 / 12 | 0 / 22 | agent, ai_policy, contributing, pr_template |
| apache/airflow | 1 / 32 | 0 / 132 | agent, contributing, pr_template |
| django/django | 0 / 26 | 0 / 119 | agent, contributing, pr_template |
| eslint/eslint | 0 / 34 | 0 / 124 | agent, contributing, pr_template |
| excalidraw/excalidraw | 0 / 20 | 0 / 38 | agent, contributing |
| facebook/react | 0 / 6 | 0 / 56 | agent, contributing, pr_template |
| fastapi/fastapi | 0 / 7 | 0 / 25 | none |
| honojs/hono | 0 / 16 | 0 / 28 | contributing, pr_template |
| huggingface/transformers | 0 / 152 | 0 / 272 | agent, contributing, pr_template |
| langchain-ai/langchain | 0 / 16 | 0 / 93 | agent, pr_template |
| mui/material-ui | 0 / 18 | 0 / 64 | agent, contributing, pr_template |
| nestjs/nest | 0 / 16 | 0 / 69 | contributing, pr_template |
| pandas-dev/pandas | 0 / 7 | 0 / 56 | agent, pr_template |
| prisma/prisma | 0 / 7 | 0 / 10 | agent, contributing, pr_template |
| pydantic/pydantic | 0 / 5 | 0 / 50 | agent, contributing, pr_template |
| python-poetry/poetry | 0 / 4 | 0 / 15 | contributing, pr_template |
| remix-run/react-router | 0 / 5 | 0 / 46 | agent, contributing |
| scikit-learn/scikit-learn | 0 / 81 | 0 / 236 | agent, contributing, pr_template |
| storybookjs/storybook | 0 / 13 | 0 / 48 | agent, contributing, pr_template |
| sveltejs/svelte | 0 / 14 | 0 / 35 | agent, contributing, pr_template |
| trpc/trpc | 0 / 2 | 0 / 11 | agent, contributing, pr_template |
| vercel/next.js | 2 / 12 | 1 / 55 | agent, contributing, pr_template |
| vitejs/vite | 0 / 13 | 0 / 58 | agent, contributing, pr_template |
| vitest-dev/vitest | 0 / 13 | 0 / 37 | agent, ai_policy, contributing, pr_template |
| vuejs/core | 0 / 8 | 0 / 31 | contributing |
| withastro/astro | 0 / 13 | 2 / 54 | agent, contributing, pr_template, style_guide |
