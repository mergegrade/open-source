# Aside prompt: owner re-judging of 10 G1 pairs (labels-owner10.csv)

Claude made this prompt from `labels-owner10.csv` and `candidates.csv` on 2026-12-07. It is blind:
Claude's verdicts are not shown. Paste everything below the line into Aside.

---

You are checking whether a pull request introduced a bug. For each of the 10 pairs below, open the
pull request and the later fix commit on GitHub, and decide independently.

**Rule.** Answer `bug` only when the fix commit corrects wrong behaviour that the pull request's
listed line(s) caused. A revert of that pull request's own change also counts as `bug`.
Otherwise answer `not`. Typical `not` cases:
- the fix only touches the line while refactoring, renaming or moving code;
- it fixes types, tests, examples, docs, generated files or build tooling, with no change in runtime
  behaviour;
- the "fix" is a migration or follow-up feature step, not a defect correction;
- the defect it fixes came from other code, not the listed line(s).

**How to check each pair.**
1. In the fix commit, find the listed file and the removed line(s) matching the example.
2. In the pull request, confirm that it added that line.
3. Read the fix commit's message, the linked issue if there is one, and the diff around those
   lines.
4. Decide whether the pull request's line caused the wrong behaviour the fix corrects.
Do not look up any other labels or verdicts for these pairs.

**Pairs**

1. **prisma/prisma**
   - Pull request: https://github.com/prisma/prisma/pull/29867
   - Fix commit: https://github.com/prisma/prisma/commit/f63e152868e373a5b6f364606875b035e8678653
   - Fix subject: Fix: aggregate() ignored take/skip/cursor/distinct (#30067)
   - File: `packages/3-extensions/sql-orm-client/src/query-plan-select.ts` (1 matched line(s); example: `): AnyExpression {`)

2. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47872
   - Fix commit: https://github.com/huggingface/transformers/commit/b856a67bea4fdbb5368de1c8a9f183df048dafbe
   - Fix subject: Fix tests due to dropping attn mask (#48903)
   - File: `src/transformers/models/qwen3_omni_moe/modeling_qwen3_omni_moe.py` (8 matched line(s); example: `past_key_values_length = 0 if past_key_values is None else past_key_values.get_seq_length()`)

3. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22453
   - Fix commit: https://github.com/vitejs/vite/commit/043a81096ddf8c6f9077c8e3e12362c83f9ed089
   - Fix subject: fix: ignore bundled config temp dir (#22800)
   - File: `packages/vite/src/node/config.ts` (2 matched line(s); example: `ignoreInput(tempFileName)`)

4. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10799
   - Fix commit: https://github.com/vitest-dev/vitest/commit/498fbe9222eb9aa3d8cf48481e200c16bb693bbd
   - Fix subject: fix: resolve ResolvedConfig exactOptionalPropertyTypes errors (#11175)
   - File: `packages/vitest/src/node/types/benchmark.ts` (1 matched line(s); example: `provider?: string | undefined`)

5. **TanStack/query**
   - Pull request: https://github.com/TanStack/query/pull/11282
   - Fix commit: https://github.com/TanStack/query/commit/9d61f1e43e57fff466d770d73612ff73ea5f1748
   - Fix subject: fix(examples): remove horizontal overflow in 'shadow-dom' and make character selection keyboard accessible in 'prefetching' (#12436)
   - File: `examples/react/prefetching/src/pages/index.tsx` (3 matched line(s); example: `.query({`)

6. **excalidraw/excalidraw**
   - Pull request: https://github.com/excalidraw/excalidraw/pull/11605
   - Fix commit: https://github.com/excalidraw/excalidraw/commit/4850bf336fe0a8501af49d84deebc7fb56357cc2
   - Fix subject: fix(editor): Binding hit test based on distance (#10753)
   - File: `packages/excalidraw/components/App.tsx` (1 matched line(s); example: `this.scene.getNonDeletedElementsMap(),`)

7. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35726
   - Fix commit: https://github.com/storybookjs/storybook/commit/0e50fcc3413f01f20cb8a5988234d58e696bbb22
   - Fix subject: fix(open-service): reject ternary toolset inputs with a non-strict branch at the type level
   - File: `code/core/src/shared/open-service/toolset-definition.ts` (1 matched line(s); example: `methods: TMethods & MethodContracts<TMethods>;`)

8. **pydantic/pydantic**
   - Pull request: https://github.com/pydantic/pydantic/pull/13518
   - Fix commit: https://github.com/pydantic/pydantic/commit/d4bf6f9dd8496063592d11e3a910a01077bf7680
   - Fix subject: Revert "Make `FailFast` hashable" (#13536)
   - File: `pydantic/types.py` (1 matched line(s); example: `def __hash__(self) -> int:`)

9. **scikit-learn/scikit-learn**
   - Pull request: https://github.com/scikit-learn/scikit-learn/pull/34543
   - Fix commit: https://github.com/scikit-learn/scikit-learn/commit/76e81962bc4c9e048b0e12e66c781f33c0706990
   - Fix subject: FIX Inconsistencies between solvers in `LinearDiscriminantAnalysis` and `QuadraticDiscriminantAnalysis` (#33626)
   - File: `sklearn/discriminant_analysis.py` (2 matched line(s); example: `fac = xp.asarray(`)

10. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/66767
   - Fix commit: https://github.com/apache/airflow/commit/d4a4d853e9d6f32b212d85d514666bd5848927cb
   - Fix subject: Fix duplicate heartbeat-timeout task callbacks (#68008)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (3 matched line(s); example: `if ti.max_tries > 0 and ti.is_eligible_to_retry():`)

**Answer format.** Reply only with this CSV, 10 rows in the same order. The reason is one short
sentence in English or Korean, without commas.

```
repo,pr,fixSha,verdict,reason
prisma/prisma,29867,f63e152868e373a5b6f364606875b035e8678653,,
huggingface/transformers,47872,b856a67bea4fdbb5368de1c8a9f183df048dafbe,,
vitejs/vite,22453,043a81096ddf8c6f9077c8e3e12362c83f9ed089,,
vitest-dev/vitest,10799,498fbe9222eb9aa3d8cf48481e200c16bb693bbd,,
TanStack/query,11282,9d61f1e43e57fff466d770d73612ff73ea5f1748,,
excalidraw/excalidraw,11605,4850bf336fe0a8501af49d84deebc7fb56357cc2,,
storybookjs/storybook,35726,0e50fcc3413f01f20cb8a5988234d58e696bbb22,,
pydantic/pydantic,13518,d4bf6f9dd8496063592d11e3a910a01077bf7680,,
scikit-learn/scikit-learn,34543,76e81962bc4c9e048b0e12e66c781f33c0706990,,
apache/airflow,66767,d4a4d853e9d6f32b212d85d514666bd5848927cb,,
```
