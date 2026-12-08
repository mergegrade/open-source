# Aside prompt: G1 pairs batch 3/5 (labels-aside-batches.csv)

Claude made this prompt on 2026-12-07 from the pairs Claude re-judged `bug` or `unsure`, minus the 50 Aside already judged. Blind: no Claude verdicts. Paste everything below the line into Aside.

---


You are checking whether a pull request introduced a bug. For each of the 40 pairs below, open the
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

1. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35324
   - Fix commit: https://github.com/storybookjs/storybook/commit/34bb25749d3dd6312313468c61dbaee0d40e30c8
   - Fix subject: fix(docgen): let the docgen worker release the process on exit
   - File: `code/core/src/shared/open-service/services/docgen/worker/docgen-worker-client.ts` (1 matched line(s); example: `this.worker.unref();`)

2. **excalidraw/excalidraw**
   - Pull request: https://github.com/excalidraw/excalidraw/pull/11819
   - Fix commit: https://github.com/excalidraw/excalidraw/commit/1e22618ab2adee8e1947a218aa23dbacd6095c17
   - Fix subject: fix(packages/excalidraw): viewportStatusFrame label offset on mobile (#11840)
   - File: `packages/excalidraw/components/ViewportStatusFrame/ViewportStatusFrame.tsx` (1 matched line(s); example: `backgroundColor: label.background || border || undefined,`)

3. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35154
   - Fix commit: https://github.com/storybookjs/storybook/commit/f1b0dc2c13a7dc6cfd539527696b3df93fb05f06
   - Fix subject: Open-service: Fix sync breaks the invariants pass and review reproduced
   - File: `code/core/src/shared/open-service/service-sync.ts` (4 matched line(s); example: `if (!options.preserveMissingKeys) {`)

4. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10744
   - Fix commit: https://github.com/vitest-dev/vitest/commit/3850323e2123bd5cc8972436de79a9e80f395340
   - Fix subject: fix(vm): stop retaining every finished test file in vm pool workers (#10854)
   - File: `packages/vitest/src/runtime/vm/commonjs-executor.ts` (4 matched line(s); example: `const cachedData = codeCache?.get(filename, cjsModule)`)

5. **pydantic/pydantic**
   - Pull request: https://github.com/pydantic/pydantic/pull/13518
   - Fix commit: https://github.com/pydantic/pydantic/commit/35b8d94c1435a3e78fc919cfdb439a1ef85a8d6f
   - Fix subject: Fix `SecretStr` equality comparison raising `TypeError` on non-ASCII values (#13537)
   - File: `pydantic/types.py` (1 matched line(s); example: `return secrets.compare_digest(self.get_secret_value(), other.get_secret_value())`)

6. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/3667cf8a3c1844543a3569a0d5ddf94428ea2942
   - Fix subject: fix: support api.port 0 (#11641)
   - File: `packages/vitest/src/node/config/resolveConfig.ts` (1 matched line(s); example: `if (!api.port) {`)
   - File: `packages/vitest/src/node/plugins/browserLoader.ts` (1 matched line(s); example: `if (config.api.port) {`)

7. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/67537
   - Fix commit: https://github.com/apache/airflow/commit/15b9666071f9a4dfc73f694d777ef0a203c7c479
   - Fix subject: Fix partitioned backfill widening a sub-day window to the whole day (#68718)
   - File: `airflow-core/src/airflow/serialization/definitions/dag.py` (12 matched line(s); example: `rather than ''logical_date''. ''earliest'' and ''latest'' are resolved`)
   - File: `airflow-core/src/airflow/timetables/base.py` (3 matched line(s); example: `earliest_date: datetime.date,`)
   - (1 more file(s) in the same fix)

8. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21357
   - Fix commit: https://github.com/vitejs/vite/commit/574d5e351905fe99891364d03c2440531378f7fd
   - Fix subject: fix: avoid mutating hmr defaults (fix #23575) (#23576)
   - File: `packages/vite/src/node/utils.ts` (1 matched line(s); example: `const hmrProxy = hmrConfig || {}`)

9. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35743
   - Fix commit: https://github.com/storybookjs/storybook/commit/bd1ee2a64b9d132288a814466c79c71d60feb374
   - Fix subject: fix(react): parse each tsconfig once per components manifest run
   - File: `code/renderers/react/src/componentManifest/reactDocgenTypescript.ts` (2 matched line(s); example: `function readTsconfig(typescript: TypeScriptRuntime, configPath: string) {`)

10. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15416
   - Fix commit: https://github.com/remix-run/react-router/commit/f45d4ca9f3cb19db3471f8c34930a81620f1932e
   - Fix subject: Revert "fix: normalize control characters in relative URLs (#15416)" (#15442)
   - File: `packages/react-router/lib/dom/lib.tsx` (3 matched line(s); example: `isAbsoluteUrl,`)
   - File: `packages/react-router/lib/dom/server.tsx` (1 matched line(s); example: `href = normalizeRelativeUrl(href);`)
   - (5 more file(s) in the same fix)

11. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/e549bbf7c83c776942ded4eec619b5397251a85c
   - Fix subject: fix(astro): recover async manifest memo from loads stranded by cancelled requests (#18765)
   - File: `packages/astro/src/core/manifest/memo.ts` (8 matched line(s); example: `let promise = cache.get(manifest);`)

12. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15185
   - Fix commit: https://github.com/remix-run/react-router/commit/988aab9efa8fbd8fa0a0142b434424f376080f94
   - Fix subject: fix(architect): handle IPv6 Host headers when creating the request URL (#15660)
   - File: `packages/react-router-architect/server.ts` (1 matched line(s); example: `let [hostname, portStr] = rawHost.split(":");`)

13. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/62501
   - Fix commit: https://github.com/apache/airflow/commit/9e662c23fc02739c13215bf1edddbbe12dc1b97f
   - Fix subject: Fix stale queued asset rows in scheduler cleanup and readiness (#76002)
   - File: `airflow-core/src/airflow/assets/manager.py` (1 matched line(s); example: `if dialect_name == "postgresql":`)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (24 matched line(s); example: `association_table,`)

14. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10744
   - Fix commit: https://github.com/vitest-dev/vitest/commit/b0f2b3bb9d81007cc10390da5d802e5d673e7b9e
   - Fix subject: fix: track project files and mocks with --changed (#11432)
   - File: `packages/vitest/src/node/pools/rpc.ts` (1 matched line(s); example: `const nodes = moduleGraph.getModulesByFile(file)`)

15. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22757
   - Fix commit: https://github.com/vitejs/vite/commit/cf97711963ddcdcfac3e4fcd00771d7a55e92141
   - Fix subject: fix: revert, "fix: resolve pnpm .modules.yaml from workspace root instead of cwd (#22757)"
   - File: `packages/vite/src/node/server/index.ts` (9 matched line(s); example: `const workspaceRoot = searchForWorkspaceRoot(root)`)

16. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/210ba00cbb399bbc15791ab43e7826990df86aa9
   - Fix subject:  fix: preserve correct root during resolve config (#10909)
   - File: `packages/vitest/src/node/config/resolveConfig.ts` (5 matched line(s); example: `const root = resolve(options.root || process.cwd())`)
   - File: `packages/vitest/src/node/plugins/config.ts` (1 matched line(s); example: `VitestOptimizer(),`)
   - (3 more file(s) in the same fix)

17. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10583
   - Fix commit: https://github.com/vitest-dev/vitest/commit/28dc1edfb6ba5a181fe208576989063795aeadb3
   - Fix subject: fix: keep vite default `fs.deny` with api token file (#11578)
   - File: `packages/vitest/src/node/plugins/workspace.ts` (1 matched line(s); example: `deny: [API_TOKEN_FILE],`)

18. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21580
   - Fix commit: https://github.com/vitejs/vite/commit/4d16e7c14d5e1c361f148238b1e81131238ab8e9
   - Fix subject: fix(build): include preload dependencies to chunk import map hashing (#23793)
   - File: `packages/vite/src/node/plugins/importAnalysisBuild.ts` (3 matched line(s); example: `const addDeps = (rawFilename: string) => {`)

19. **pandas-dev/pandas**
   - Pull request: https://github.com/pandas-dev/pandas/pull/65284
   - Fix commit: https://github.com/pandas-dev/pandas/commit/a2bab607987e3e9af354557754eb94a48cd2922a
   - Fix subject: BUG: isin false matches from list targets that numpy casts lossily (#70217)
   - File: `pandas/core/algorithms.py` (1 matched line(s); example: `needs_object = values_dtype.kind in "fc"`)

20. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47573
   - Fix commit: https://github.com/huggingface/transformers/commit/838763bf4372a5d0e5643fbd76f88294fb66277f
   - Fix subject: Fix patching in some models (#47798)
   - File: `src/transformers/models/kimi_k25/image_processing_kimi_k25.py` (6 matched line(s); example: `merge_size: int,`)
   - File: `src/transformers/models/kimi_k25/video_processing_kimi_k25.py` (6 matched line(s); example: `merge_size: int,`)
   - (3 more file(s) in the same fix)

21. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/44178
   - Fix commit: https://github.com/huggingface/transformers/commit/7f5d5d1aaca3cc3d236c80ec8cb34d06f08a5fb8
   - Fix subject: Fix Xcodec2 attention to be non-causal. (#46963)
   - File: `src/transformers/models/xcodec2/modeling_xcodec2.py` (6 matched line(s); example: `self.is_causal = True`)
   - File: `src/transformers/models/xcodec2/modular_xcodec2.py` (5 matched line(s); example: `semantic_param = next(iter(self.semantic_encoder.parameters()), None)`)

22. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/a2ae5a16eb654fdae32f070a896f80a841606f9e
   - Fix subject: Final fixes to agentic review a11y
   - File: `code/core/src/manager/components/review/components/AttentionBanner.tsx` (28 matched line(s); example: `<Bar role="status" aria-live="polite">`)
   - File: `code/core/src/manager/components/review/components/ReviewHeader.tsx` (12 matched line(s); example: `'&:focus': {`)
   - (7 more file(s) in the same fix)

23. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22891
   - Fix commit: https://github.com/vitejs/vite/commit/a7d56967ef0050a09c0507e63a18164bc7a0d486
   - Fix subject: fix(optimizer): skip patches dir hash for nub lockfile (#23761)
   - File: `packages/vite/src/node/optimizer/index.ts` (1 matched line(s); example: `checkPatchesDir: 'patches',`)

24. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/66c1cbb53a1bf2a59888df2fa3c002958d21394c
   - Fix subject: fix: combine multiple --project filters correctly (#10988)
   - File: `packages/vitest/src/node/config/resolveConfig.ts` (3 matched line(s); example: `return projects.some((project) => {`)
   - File: `packages/vitest/src/node/projects/resolveProjects.ts` (3 matched line(s); example: `const filteredInstances = keepAllInstances`)

25. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34979
   - Fix commit: https://github.com/storybookjs/storybook/commit/23a78efcbf4c1b4116ddbfbb97734b5a5e3c9c6f
   - Fix subject: Fix docgen hot update controls refresh
   - File: `code/core/src/shared/open-service/service-runtime.ts` (1 matched line(s); example: `return validateQueryOutput(refs, queryName, queryDef, output);`)

26. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47630
   - Fix commit: https://github.com/huggingface/transformers/commit/56ea23dbd2f6b3233b6f49096ea7bd476b02e109
   - Fix subject: Fix mamba & mamba2 updating in-place its recurrent state (#51493)
   - File: `src/transformers/models/falcon_mamba/modeling_falcon_mamba.py` (1 matched line(s); example: `recurrent_state,`)
   - File: `src/transformers/models/jamba/modeling_jamba.py` (1 matched line(s); example: `recurrent_state,`)
   - (1 more file(s) in the same fix)

27. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35805
   - Fix commit: https://github.com/storybookjs/storybook/commit/47b2d507578d0564ca3a65a9600d00469113f129
   - Fix subject: Angular: Fix @deprecated, bold-marker, and hyphen-alias rendering in docgen
   - File: `code/lib/angular-cm/src/analyzer/jsdoc.ts` (5 matched line(s); example: `const jsDocs = ts`)

28. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/0a2ab102a91c141f42b6d7da9810db74f61d1fa0
   - Fix subject: fix: rewrite selects the wrong dynamic route (#18078)
   - File: `packages/astro/src/container/environment.ts` (1 matched line(s); example: `const { newUrl, pathname, routeData } = findRouteToRewrite({`)
   - File: `packages/astro/src/core/build/environment.ts` (1 matched line(s); example: `const { routeData, pathname, newUrl } = findRouteToRewrite({`)
   - (3 more file(s) in the same fix)

29. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/28dc1edfb6ba5a181fe208576989063795aeadb3
   - Fix subject: fix: keep vite default `fs.deny` with api token file (#11578)
   - File: `packages/vitest/src/node/config/resolveConfig.ts` (1 matched line(s); example: `rootViteConfig.server.fs.deny.push(API_TOKEN_FILE)`)

30. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47181
   - Fix commit: https://github.com/huggingface/transformers/commit/cbf4d720ec734edb77d25452b2790c7e4be2f8d7
   - Fix subject: Fix Cosmos 3 Edge Patch packing order (#47399)
   - File: `src/transformers/models/cosmos3_edge/image_processing_cosmos3_edge.py` (1 matched line(s); example: `patches = patches.permute(1, 4, 2, 5, 0, 3, 6).reshape(grid_height * grid_width, -1)`)
   - File: `src/transformers/models/cosmos3_edge/image_processing_pil_cosmos3_edge.py` (1 matched line(s); example: `patches = patches.transpose(1, 4, 2, 5, 0, 3, 6).reshape(grid_height * grid_width, -1)`)
   - (3 more file(s) in the same fix)

31. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46556
   - Fix commit: https://github.com/huggingface/transformers/commit/c6329dd080cb60758fb8eba34f748a7015b285cb
   - Fix subject: Fix! (#50430)
   - File: `src/transformers/models/qianfan_ocr/modular_qianfan_ocr.py` (1 matched line(s); example: `super().validate_inputs(images=images, text=text, videos=videos, **kwargs)`)
   - File: `src/transformers/models/qianfan_ocr/processing_qianfan_ocr.py` (1 matched line(s); example: `super().validate_inputs(images=images, text=text, videos=videos, **kwargs)`)

32. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/56ea23dbd2f6b3233b6f49096ea7bd476b02e109
   - Fix subject: Fix mamba & mamba2 updating in-place its recurrent state (#51493)
   - File: `src/transformers/cache_utils.py` (1 matched line(s); example: `self.recurrent_states[state_idx].copy_(recurrent_states)`)

33. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35887
   - Fix commit: https://github.com/storybookjs/storybook/commit/7858a0cb5ea95429eb8d691093f05ae0c503c42a
   - Fix subject: Angular: Harden docgen analyzer review fixes
   - File: `code/lib/angular-cm/src/analyzer/members.ts` (4 matched line(s); example: `const entry = entryFor(ctx, member, {`)
   - File: `code/lib/angular-cm/src/extract-arg-types.ts` (2 matched line(s); example: `return true;`)

34. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15185
   - Fix commit: https://github.com/remix-run/react-router/commit/c091832969928593bf9f7d56d1b371bd0f6d5412
   - Fix subject: fix: validate schemeful action origins (#15419)
   - File: `packages/react-router/lib/actions.ts` (3 matched line(s); example: `let host = new URL(request.url).host;`)

35. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46738
   - Fix commit: https://github.com/huggingface/transformers/commit/93ebf6b11127967f2725cf4d012aae55c3654f5a
   - Fix subject: [`MoE`] Fix eager EP (#48653)
   - File: `src/transformers/models/granitemoe/modeling_granitemoe.py` (1 matched line(s); example: `expert_mask = torch.nn.functional.one_hot(top_k_index, num_classes=self.num_experts)`)
   - File: `src/transformers/models/granitemoehybrid/modeling_granitemoehybrid.py` (1 matched line(s); example: `expert_mask = torch.nn.functional.one_hot(top_k_index, num_classes=self.num_experts)`)
   - (1 more file(s) in the same fix)

36. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15239
   - Fix commit: https://github.com/remix-run/react-router/commit/eb0700a1013b0b26c62803bfe6db5b36dd3464ce
   - Fix subject: fix:15735(create-react-router) (#15737)
   - File: `packages/create-react-router/index.ts` (2 matched line(s); example: `await runCommand("git", ["add", "."], options);`)

37. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/de4df060306ea4ad78db8438e06bc4640df60ef2
   - Fix subject: fix(astro): register cache provider in composable cache() handler
   - File: `packages/astro/src/core/fetch/index.ts` (1 matched line(s); example: `return handleCache(state, next);`)

38. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/48342
   - Fix commit: https://github.com/huggingface/transformers/commit/0b179b2df599b7edd6f91de59f71e51faee4cc5a
   - Fix subject: [GLM 5.3 Flash] Fix NaN gradients in chunked KDA (#48455)
   - File: `src/transformers/models/glm5_next/modular_glm5_next.py` (1 matched line(s); example: `decay_mask = (g.unsqueeze(-2) - g.unsqueeze(-3)).exp().float()`)

39. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/48337
   - Fix commit: https://github.com/huggingface/transformers/commit/8f542025728f98e8b3338b997fe569065b6204aa
   - Fix subject: Simplify and fix qwen4 tests (#48340)
   - File: `src/transformers/models/qwen4_exp/modular_qwen4_exp.py` (1 matched line(s); example: `return self.ngram_embedding(ngram_ids.to(self.ngram_embedding.weight.device)).to(ngram_ids.device).flatten(-2)`)

40. **pandas-dev/pandas**
   - Pull request: https://github.com/pandas-dev/pandas/pull/64347
   - Fix commit: https://github.com/pandas-dev/pandas/commit/e602f09b0da69ada294307965d8fce03848469bf
   - Fix subject: BUG: parallel read_csv raising released memoryview on free-threaded Python (GH#71418) (#71442)
   - File: `pandas/io/parsers/readers.py` (1 matched line(s); example: `memoryview(mm) as mv,`)
