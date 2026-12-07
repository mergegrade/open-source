# Aside prompt: G1 pairs batch 5/5 (labels-aside-batches.csv)

Claude made this prompt on 2026-12-07 from the pairs Claude re-judged `bug` or `unsure`, minus the 50 Aside already judged. Blind: no Claude verdicts. Paste everything below the line into Aside.

---


You are checking whether a pull request introduced a bug. For each of the 30 pairs below, open the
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
2. In the pull request, confirm that it added that line (and did not just move it).
3. Read the fix commit's message, the linked issue if there is one, and the diff around those
   lines.
4. Decide whether the pull request's line caused the wrong behaviour the fix corrects.
Do not look up any other labels or verdicts for these pairs.

**Answer format.** One line per pair: `number verdict confidence(high/medium/low) one-sentence reason`.

**Pairs**

1. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47867
   - Fix commit: https://github.com/huggingface/transformers/commit/7394e56c30fc1f2841940a7d06c8b16bb300b27f
   - Fix subject: Fix Muse Glimmer vision embedding order (#50847)
   - File: `src/transformers/models/muse_glimmer/modeling_muse_glimmer.py` (4 matched line(s); example: `target_dtype = self.patch_embedding.weight.dtype`)
   - File: `src/transformers/models/muse_glimmer/modular_muse_glimmer.py` (4 matched line(s); example: `target_dtype = self.patch_embedding.weight.dtype`)

2. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/70972
   - Fix commit: https://github.com/apache/airflow/commit/9e662c23fc02739c13215bf1edddbbe12dc1b97f
   - Fix subject: Fix stale queued asset rows in scheduler cleanup and readiness (#76002)
   - File: `airflow-core/src/airflow/assets/manager.py` (5 matched line(s); example: `if (dialect_name := get_dialect_name(session)) == "mysql":`)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (12 matched line(s); example: `event_predicate = or_(`)

3. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46556
   - Fix commit: https://github.com/huggingface/transformers/commit/2cd937d0d4d68216626cb74ef586e66241d29e13
   - Fix subject: Fix GotOCR2 image size (#50810)
   - File: `src/transformers/image_utils.py` (1 matched line(s); example: `return image.size`)

4. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46259
   - Fix commit: https://github.com/huggingface/transformers/commit/158f872ebb33a59f992f69a3abccc6472c548c3f
   - Fix subject: Fix Mask2Former _init_weights to match Meta's original initialization (#50596)
   - File: `src/transformers/models/mask2former/modeling_mask2former.py` (1 matched line(s); example: `super()._init_weights(module)`)

5. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10848
   - Fix commit: https://github.com/vitest-dev/vitest/commit/23dda738ccacb11682426426cd7b876afd107621
   - Fix subject: fix: share the server on self-referencing `extends` (#11034)
   - File: `packages/vitest/src/node/projects/resolveProjects.ts` (1 matched line(s); example: `return ''extends' doesn\'t point to the declaring config'`)

6. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10708
   - Fix commit: https://github.com/vitest-dev/vitest/commit/b0f2b3bb9d81007cc10390da5d802e5d673e7b9e
   - Fix subject: fix: track project files and mocks with --changed (#11432)
   - File: `packages/vitest/src/node/pools/rpc.ts` (1 matched line(s); example: `const nodes = moduleGraph.getModulesByFile(file)`)

7. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35805
   - Fix commit: https://github.com/storybookjs/storybook/commit/ff50a9b59171c1d474432a16989cd57f6d9ebe66
   - Fix subject: fix(angular-cm): update module paths and enhance directory resolution logic
   - File: `code/lib/angular-cm/src/analyzer/__testutils__/inline-source.ts` (1 matched line(s); example: `normalize(directoryName) === VIRTUAL_DIR || (realDirectoryExists?.(directoryName) ?? true);`)
   - File: `code/lib/angular-cm/src/analyzer/decorators.ts` (1 matched line(s); example: `declaration.getSourceFile().fileName.includes('@angular/core')`)

8. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/ba93e5b03d8d4a40c000bd6302dace0b1ac687b4
   - Fix subject: Review: Fix summary heading style overrides losing to the document wrapper
   - File: `code/core/src/manager/components/review/screens/SummaryScreen.tsx` (4 matched line(s); example: `margin: 0,`)

9. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17084
   - Fix commit: https://github.com/withastro/astro/commit/6fdc36ed97316d932d2e143b85739f0af37ab329
   - Fix subject: fix(build): preserve last modified time when copying cached files to output (#18425)
   - File: `packages/astro/src/core/build/incremental.ts` (1 matched line(s); example: `await fs.promises.copyFile(cachedOutputFile, destination);`)

10. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/2121e711b83a37b1d81d5606ebbd49336a9d4cfd
   - Fix subject: Review: Fix accessibility issues in the review UI
   - File: `code/core/src/manager/components/review/ReviewPage.stories.tsx` (3 matched line(s); example: `name: 'Review story manager-settings-guidepage--default',`)
   - File: `code/core/src/manager/components/review/components/CollectionGrid.tsx` (5 matched line(s); example: `overflow: 'hidden',`)
   - (1 more file(s) in the same fix)

11. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21357
   - Fix commit: https://github.com/vitejs/vite/commit/f68c0d5a28c96555431413e3e2cbe644337b087f
   - Fix subject: fix: handle `server.ws: false` in mergeConfig (#23511)
   - File: `packages/vite/src/node/utils.ts` (2 matched line(s); example: `Object.defineProperty(`)

12. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35896
   - Fix commit: https://github.com/storybookjs/storybook/commit/47b2d507578d0564ca3a65a9600d00469113f129
   - Fix subject: Angular: Fix @deprecated, bold-marker, and hyphen-alias rendering in docgen
   - File: `code/frameworks/angular-vite/src/docgen/api-description.ts` (3 matched line(s); example: `body.push('@default ${member.defaultValue}');`)

13. **pydantic/pydantic**
   - Pull request: https://github.com/pydantic/pydantic/pull/13503
   - Fix commit: https://github.com/pydantic/pydantic/commit/d4bf6f9dd8496063592d11e3a910a01077bf7680
   - Fix subject: Revert "Make `FailFast` hashable" (#13536)
   - File: `pydantic/types.py` (2 matched line(s); example: `def __hash__(self) -> int:`)

14. **pydantic/pydantic**
   - Pull request: https://github.com/pydantic/pydantic/pull/13438
   - Fix commit: https://github.com/pydantic/pydantic/commit/831893ed0411d45c20aacae88e067c9c33a89501
   - Fix subject: Fix race conditions in freethreaded build (#13785)
   - File: `pydantic/main.py` (4 matched line(s); example: `for attr in ('__pydantic_core_schema__', '__pydantic_validator__', '__pydantic_serializer__'):`)

15. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/64571
   - Fix commit: https://github.com/apache/airflow/commit/e6fc873407711f5e254e35c81b51d82fee94f765
   - Fix subject: fix(scheduler): populate partition_date for temporal asset partitions (#68266)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (3 matched line(s); example: `timetable: PartitionedAssetTimetable,`)

16. **excalidraw/excalidraw**
   - Pull request: https://github.com/excalidraw/excalidraw/pull/11429
   - Fix commit: https://github.com/excalidraw/excalidraw/commit/4ce70b815eccbe684866f83d2dcbcba8fc8a97a6
   - Fix subject: fix(editor): ensure canvas is cleared when background color is invalid to prevent ghosting (#11458)
   - File: `packages/excalidraw/renderer/helpers.ts` (3 matched line(s); example: `context.fillStyle = applyDarkModeFilter(`)

17. **excalidraw/excalidraw**
   - Pull request: https://github.com/excalidraw/excalidraw/pull/11665
   - Fix commit: https://github.com/excalidraw/excalidraw/commit/1da120e914e87ae2f308ff6eb41c365401e8f583
   - Fix subject: fix(editor): include custom tools in pointer capture (#11826)
   - File: `packages/excalidraw/components/App.tsx` (1 matched line(s); example: `return this.state.activeTool.type === "laser";`)

18. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35169
   - Fix commit: https://github.com/storybookjs/storybook/commit/56e24096d4fb58c5c01a737c0f4d242fc8d88bb5
   - Fix subject: fix(core): ASCII-safe open-service static-snapshot filenames
   - File: `code/core/src/shared/open-service/services/story-docs/paths.ts` (1 matched line(s); example: `return '${id}.json';`)

19. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21580
   - Fix commit: https://github.com/vitejs/vite/commit/64e0a215c24f0522b27b91f93cfd93e317b94481
   - Fix subject: fix(build): preload CSS correctly when `renderBuiltUrl` returns URLs with queries (#23611)
   - File: `packages/vite/src/node/plugins/importAnalysisBuild.ts` (4 matched line(s); example: `function importMetaResolve(specifier: string): string {`)

20. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17084
   - Fix commit: https://github.com/withastro/astro/commit/3a890d226482e98c41650fb66c0c14d45eba2717
   - Fix subject: fix(incremental): use resolved file names for imported assets in the dependency hash (#17616)
   - File: `packages/astro/src/core/build/plugins/plugin-incremental.ts` (1 matched line(s); example: `hasher.update(code);`)

21. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35896
   - Fix commit: https://github.com/storybookjs/storybook/commit/7858a0cb5ea95429eb8d691093f05ae0c503c42a
   - Fix subject: Angular: Harden docgen analyzer review fixes
   - File: `code/frameworks/angular-vite/src/docgen/api-description.ts` (1 matched line(s); example: `return isTwoWay ? '${line} // two-way: [(${member.name})]' : line;`)

22. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47452
   - Fix commit: https://github.com/huggingface/transformers/commit/77a78c9ff58422474484e7e6f14cbf4bc321550c
   - Fix subject: Fix `causal_conv1d_fn` positional `activation` colliding with hub kernel's `seq_idx` (#47527)
   - File: `src/transformers/models/bamba/modeling_bamba.py` (1 matched line(s); example: `self.activation,`)
   - File: `src/transformers/models/falcon_h1/modeling_falcon_h1.py` (1 matched line(s); example: `self.activation,`)
   - (13 more file(s) in the same fix)

23. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/90d696d44052d212ecb919fd536a6ab2ff5a3c5f
   - Fix subject: fix(browser): restore dependency reload warning (#10913)
   - File: `packages/vitest/src/node/plugins/browserLoader.ts` (1 matched line(s); example: `return browserConfig`)

24. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10848
   - Fix commit: https://github.com/vitest-dev/vitest/commit/210ba00cbb399bbc15791ab43e7826990df86aa9
   - Fix subject:  fix: preserve correct root during resolve config (#10909)
   - File: `packages/vitest/src/node/plugins/testConfig.ts` (1 matched line(s); example: `const NON_INHERITED_OPTIONS = ['name', 'projects'] as const`)
   - File: `packages/vitest/src/node/projects/resolveProjects.ts` (3 matched line(s); example: `harness,`)

25. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68008
   - Fix commit: https://github.com/apache/airflow/commit/05981d3e2aaa2a4ac4aa5c9a5fba350459b5803b
   - Fix subject: Fix task Clear and callback bundles after code-only Dag changes (#73915)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (14 matched line(s); example: `def _resolve_ti_callback_bundle_info(ti: TaskInstance) -> tuple[str, str | None, Any]:`)

26. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35017
   - Fix commit: https://github.com/storybookjs/storybook/commit/f1b0dc2c13a7dc6cfd539527696b3df93fb05f06
   - Fix subject: Open-service: Fix sync breaks the invariants pass and review reproduced
   - File: `code/core/src/shared/open-service/service-sync.ts` (2 matched line(s); example: `if (FORBIDDEN_KEYS.has(key)) {`)

27. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/48000
   - Fix commit: https://github.com/huggingface/transformers/commit/a93de5e1f4023cbc8b15a13be5effcd9cfb3b4a2
   - Fix subject: Fix cropping (#48006)
   - File: `src/transformers/generation/candidate_generator.py` (4 matched line(s); example: `target_size = input_ids.shape[-1] - 1 - remove_from_pkv - num_added_tokens`)

28. **pandas-dev/pandas**
   - Pull request: https://github.com/pandas-dev/pandas/pull/64347
   - Fix commit: https://github.com/pandas-dev/pandas/commit/65651cb17b2264fa1017316b0336060e2e2ef859
   - Fix subject: BUG: handle Unicode thousands and decimal markers in read_csv (#71179)
   - File: `pandas/io/parsers/readers.py` (1 matched line(s); example: `return False`)

29. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/52030880e9791839c2f967d22e09d412e2c854d7
   - Fix subject: Fix Inkling router precision in BF16 and autocast (#50621)
   - File: `src/transformers/models/inkling/modeling_inkling.py` (12 matched line(s); example: `router_logits = F.linear(flat, self.weight)`)
   - File: `src/transformers/models/inkling/modular_inkling.py` (12 matched line(s); example: `router_logits = F.linear(flat, self.weight)`)

30. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15320
   - Fix commit: https://github.com/remix-run/react-router/commit/c58d7152420614d6879db851aa1c74f826ddd573
   - Fix subject: Fix HTML attribute escaping for RSC redirects (#15491)
   - File: `packages/react-router/lib/rsc/html-stream/server.ts` (6 matched line(s); example: `function escapeAttribute(value: string) {`)
