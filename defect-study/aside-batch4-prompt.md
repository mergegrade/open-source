# Aside prompt: G1 pairs batch 4/5 (labels-aside-batches.csv)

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

1. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/637b76e40bac9398965086863a818f2dd1e7bfd1
   - Fix subject: fix: Pass the MTP layer type to per-layer-type rotary embeddings (#49468)
   - File: `src/transformers/modeling_layers.py` (2 matched line(s); example: `position_embeddings = (`)

2. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10848
   - Fix commit: https://github.com/vitest-dev/vitest/commit/972e24bab5fb96843de72447eb65585628b8dbde
   - Fix subject: fix(browser): avoid double quotes in `config.define` (#11198)
   - File: `packages/vitest/src/node/plugins/testConfig.ts` (3 matched line(s); example: `if (sharedServer) {`)

3. **vuejs/core**
   - Pull request: https://github.com/vuejs/core/pull/14968
   - Fix commit: https://github.com/vuejs/core/commit/0516c43284084f0526032a1cc312fb6916bf04fe
   - Fix subject: fix(types): preserve defineModel inference with factory defaults (#15097)
   - File: `packages/runtime-core/src/apiSetupHelpers.ts` (2 matched line(s); example: `options: ({ default: DefineModelDefault<T> } | { required: true }) &`)

4. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/d7e1315c116991544df1a6adb898e0a0cf7759e3
   - Fix subject: fix(ui): remove duplicate browser-open call opening two tabs (fix #11356) (#11358)
   - File: `packages/vitest/src/node/create.ts` (2 matched line(s); example: `if (vitest.config.api.port && vitest.config.ui && vitest.config.open) {`)

5. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35516
   - Fix commit: https://github.com/storybookjs/storybook/commit/eef467e9c333164ce16836a074e7d689107b4ef9
   - Fix subject: fix(core): subscribe the review to module-graph changes only in the dev server
   - File: `code/core/src/shared/open-service/services/review/server.ts` (16 matched line(s); example: `type SubscribeToModuleGraphChanges = (onChange: () => void) => () => void;`)

6. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/67285
   - Fix commit: https://github.com/apache/airflow/commit/bf022cc64f2a0f621922b6ed2ddfba59c0c705d4
   - Fix subject: Fix duplicate pending Dag runs for the same asset partition key (#71074)
   - File: `airflow-core/src/airflow/assets/manager.py` (21 matched line(s); example: `session.flush()`)

7. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10727
   - Fix commit: https://github.com/vitest-dev/vitest/commit/bf04b9ccc7235949e63490d310cdca00e61b3e4a
   - Fix subject: fix(browser): run browser instances as workers (#11525)
   - File: `packages/browser-playwright/src/playwright.ts` (11 matched line(s); example: `let pending = pendingWarmBrowsers.get(project.vitest)`)
   - File: `packages/vitest/src/node/plugins/browserLoader.ts` (1 matched line(s); example: `projectConfig.browser.provider?.prewarm?.({ config: projectConfig, vitest })`)

8. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/af903c65e4d192b7bf2b788a7910b93cfe4c59f4
   - Fix subject: fix(ui): store module graph once per environment (#11421)
   - File: `packages/ui/node/reporter.ts` (1 matched line(s); example: `testModule.viteEnvironment?.name,`)
   - File: `packages/vitest/src/utils/graph.ts` (1 matched line(s); example: `: getTestFileEnvironment(project, testFilePath, browser)`)

9. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10727
   - Fix commit: https://github.com/vitest-dev/vitest/commit/1094748921b7f9e9a959ffc2ec01a8721ad97014
   - Fix subject: fix: respect CLI filters when prewarming browsers (#11706)
   - File: `packages/vitest/src/node/projects/resolveProjects.ts` (1 matched line(s); example: `entry.hasTestFiles = fileLists[index].length > 0`)

10. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/3794477e3145a9fc12c45e875273b77c48e10279
   - Fix subject: Fix AI-written conversion mappings (#47755)
   - File: `src/transformers/conversion_mapping.py` (1 matched line(s); example: `WeightRenaming(`)

11. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15318
   - Fix commit: https://github.com/remix-run/react-router/commit/f0c55a323ee458f61dd2d0a7999855162a641fa9
   - Fix subject: fix(ssr): reload when a manifest mismatch target only differs by hash (#15840)
   - File: `packages/react-router/lib/dom/ssr/fog-of-war.ts` (1 matched line(s); example: `window.location.href = errorReloadPath;`)
   - File: `packages/react-router/lib/rsc/browser.tsx` (9 matched line(s); example: `fetcherKey`)

12. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/e060b8fa92390bc28108e0987b4edba4a90e707f
   - Fix subject: fix: disable server HMR before plugins read it in their config hook (#10731)
   - File: `packages/vitest/src/node/config/resolveConfig.ts` (1 matched line(s); example: `VitestConfigServer(pluginsHarness),`)
   - File: `packages/vitest/src/node/plugins/server.ts` (25 matched line(s); example: `return {`)
   - (1 more file(s) in the same fix)

13. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/aafc0996f1641f824d5053bddf536f2598fe82c0
   - Fix subject: fix(browser): keep config of browser-consumed environments (#11378)
   - File: `packages/vitest/src/node/plugins/runnerTransform.ts` (1 matched line(s); example: `if (name === 'client' && testConfig.browser?.enabled) {`)

14. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/4b92ddc6ab0795ac78c30aedfe43b081dcf5b6b0
   - Fix subject: Guard setFetchHandler call in non-runnable dev entrypoint to fix sessions + middleware + Cloudflare adapter in dev mode (#17936)
   - File: `packages/astro/src/core/app/entrypoints/virtual/dev.ts` (1 matched line(s); example: `app.setFetchHandler(fetchable);`)

15. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/848d7243e608efcfb6c31baaa722f17a094a841d
   - Fix subject: fix: don't duplicte `oxc.target` if user provides a custom array (#11095)
   - File: `packages/vitest/src/node/plugins/config.ts` (7 matched line(s); example: `if ('rolldownVersion' in vite) {`)

16. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/aeb67209596883cbdce93b4ce179a26bc3382633
   - Fix subject: fix(browser): don't redirect vitest in client environment (#10975)
   - File: `packages/browser/src/node/index.ts` (1 matched line(s); example: `'@vitest/browser/client',`)

17. **vuejs/core**
   - Pull request: https://github.com/vuejs/core/pull/14950
   - Fix commit: https://github.com/vuejs/core/commit/cbd95955a5362b44060908f6e28ad447c3031b8a
   - Fix subject: fix(compiler-sfc): preserve generic type argument scopes (#16253)
   - File: `packages/compiler-sfc/src/script/resolveType.ts` (3 matched line(s); example: `...node.types`)

18. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/23035
   - Fix commit: https://github.com/vitejs/vite/commit/41df81a6a4c3eef08f7a9a8ac9530cd136c0eafa
   - Fix subject: fix: support resolving top-level input option with plugins (#23101)
   - File: `packages/vite/src/node/config.ts` (4 matched line(s); example: `resolvedRoot,`)
   - File: `packages/vite/src/node/server/index.ts` (6 matched line(s); example: `input: InputOption | undefined,`)

19. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22415
   - Fix commit: https://github.com/vitejs/vite/commit/2531ac7ccd1d581df5febe4a3814226ba8939a20
   - Fix subject: fix: resolve pnpm .modules.yaml from workspace root instead of cwd (#22757)
   - File: `packages/vite/src/node/server/index.ts` (2 matched line(s); example: `const pnpmModulesYaml = path.join(cwd, 'node_modules', '.modules.yaml')`)

20. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/2548abf1874f2fdfc7438aab51cfea03424753cc
   - Fix subject: fix: invalid internal declarations (#17869)
   - File: `packages/astro/src/core/app/entrypoints/virtual/dev.ts` (2 matched line(s); example: `setLogger(manifest, createConsoleLogger(manifest.logLevel));`)
   - File: `packages/astro/src/vite-plugin-app/createAstroServerApp.ts` (1 matched line(s); example: `newRoutes.map((r: RouteInfo) => r.routeData),`)

21. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/83f535ad74fa6871a84bac189b59a9b4def67062
   - Fix subject: Fix review thumbnail frame sizing inside grid cells.
   - File: `code/core/src/manager/components/review/components/CollectionGrid.tsx` (14 matched line(s); example: `display: 'grid',`)

22. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/774a675d827ed321b302a907941b4bee33efda03
   - Fix subject: Fix Inkling inputs_embeds and add more tests (#47827)
   - File: `src/transformers/models/inkling/modeling_inkling.py` (5 matched line(s); example: `self.e_score_correction_bias = nn.Parameter(torch.empty(self.num_experts))`)
   - File: `src/transformers/models/inkling/modular_inkling.py` (5 matched line(s); example: `self.e_score_correction_bias = nn.Parameter(torch.empty(self.num_experts))`)

23. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46738
   - Fix commit: https://github.com/huggingface/transformers/commit/0cf6d1780cfa5c2483f4290e0c8ff2d5d1d21582
   - Fix subject: Fix minicpm 4.6V video batching and CI (#49259)
   - File: `src/transformers/models/minicpmv4_6/modeling_minicpmv4_6.py` (8 matched line(s); example: `batch_size = target_sizes.shape[0]`)
   - File: `src/transformers/models/minicpmv4_6/modular_minicpmv4_6.py` (9 matched line(s); example: `get_vision_merged_shape,`)

24. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46434
   - Fix commit: https://github.com/huggingface/transformers/commit/f02ee386724df0096e9e0bb011a840a3463b769b
   - Fix subject: Fix out-of-bounds error in continuous batching top-k processor (#50282)
   - File: `src/transformers/generation/continuous_batching/cb_logits_processors.py` (1 matched line(s); example: `top_k = tensor_arg[: scores.size(0)]  # shape [B]`)

25. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/191ae136950893d9384a0f97df1bef40585ed384
   - Fix subject: Fix ReviewWidget story count to match the active review
   - File: `code/core/src/manager/components/sidebar/ReviewWidget.tsx` (20 matched line(s); example: `experimental_useStatusStore,`)
   - File: `code/core/src/manager/components/sidebar/Sidebar.tsx` (2 matched line(s); example: `const reviewingStoryCount = useReviewingStoryCount();`)

26. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21580
   - Fix commit: https://github.com/vitejs/vite/commit/15f03073c915d6ffb9a1fda447ef66b02bf5cde8
   - Fix subject: fix(build): make client chunkImportMap work with `sharedPlugins: true` (#23184)
   - File: `packages/plugin-legacy/src/index.ts` (1 matched line(s); example: `if (config.build.chunkImportMap) {`)
   - File: `packages/vite/src/node/plugins/html.ts` (4 matched line(s); example: `config.command === 'build' && config.build.chunkImportMap`)
   - (1 more file(s) in the same fix)

27. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10583
   - Fix commit: https://github.com/vitest-dev/vitest/commit/1bc2495c7f6bc0c5b0ac64e2eb9de343639d5a0d
   - Fix subject: fix(ui): mount index.html handler on the ui base path (#11517)
   - File: `packages/ui/node/index.ts` (5 matched line(s); example: `if (isValidApiRequest(ctx.config, req)) {`)

28. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/068e5c71999d9dfeab81af60fb00b7b0367cde4b
   - Fix subject: Fix review summary staying inert on return
   - File: `code/core/src/manager/components/review/review-actions.ts` (2 matched line(s); example: `reviewStore.suppressSummaryOverlay();`)
   - File: `code/core/src/manager/components/review/review-store.ts` (2 matched line(s); example: `suppressSummaryOverlay: () => {`)

29. **prisma/prisma**
   - Pull request: https://github.com/prisma/prisma/pull/29833
   - Fix commit: https://github.com/prisma/prisma/commit/8286cb20322e7c9627ab924ff867edcc4ee91e95
   - Fix subject: fix(psl-parser): validate AST kinds across parser copies (#30228)
   - File: `packages/1-framework/2-authoring/psl-parser/src/attribute-spec/combinators/json.ts` (2 matched line(s); example: `if (!(arg instanceof StringLiteralExprAst)) {`)
   - File: `packages/1-framework/2-authoring/psl-parser/src/attribute-spec/combinators/str.ts` (1 matched line(s); example: `const parsed = arg.value();`)

30. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46146
   - Fix commit: https://github.com/huggingface/transformers/commit/3794477e3145a9fc12c45e875273b77c48e10279
   - Fix subject: Fix AI-written conversion mappings (#47755)
   - File: `src/transformers/conversion_mapping.py` (1 matched line(s); example: `WeightRenaming(`)

31. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35805
   - Fix commit: https://github.com/storybookjs/storybook/commit/28267101f2d3a65da777843070e366706c1ed884
   - Fix subject: fix(angular-cm): keep compiled base IO and read signals from declared types
   - File: `code/lib/angular-cm/src/analyzer/analyze-file.ts` (1 matched line(s); example: `return 'class';`)
   - File: `code/lib/angular-cm/src/analyzer/inheritance.ts` (1 matched line(s); example: `if (!declaration.getSourceFile().isDeclarationFile) {`)
   - (1 more file(s) in the same fix)

32. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/f7ba81261e1a9e29692f59e3bb0b39cfa0745e9a
   - Fix subject: Fix hybrid_sliding mapping in LAYER_PATTERN_TO_MASK_FUNCTION_MAPPING (#51231)
   - File: `src/transformers/masking_utils.py` (1 matched line(s); example: `"hybrid_sliding": {"sliding_attention": create_causal_mask, "linear_attention": create_recurrent_attention_mask},`)

33. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68108
   - Fix commit: https://github.com/apache/airflow/commit/86e86bd07d0c3a7a7387195b150137795bb7812e
   - Fix subject: Fix missing _team_name on DagRun before some listener calls (#70760)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (11 matched line(s); example: `if self._multi_team and paused_runs:`)

34. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/69185
   - Fix commit: https://github.com/apache/airflow/commit/05981d3e2aaa2a4ac4aa5c9a5fba350459b5803b
   - Fix subject: Fix task Clear and callback bundles after code-only Dag changes (#73915)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (3 matched line(s); example: `_version_data = _resolve_version_data(ti.dag_version, ti.dag_run.bundle_version)`)
   - File: `airflow-core/src/airflow/models/dag_version.py` (1 matched line(s); example: `if dag_version is not None and bundle_version is not None:`)
   - (1 more file(s) in the same fix)

35. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/66608
   - Fix commit: https://github.com/apache/airflow/commit/609656f7d353b47858bd567efe02065234f62d10
   - Fix subject: Revert "Fetch deadline callback context via Execution API at runtime (#66608)" (#68909)
   - File: `airflow-core/src/airflow/api_fastapi/core_api/datamodels/ui/deadline.py` (25 matched line(s); example: `interval: float | None = Field(`)
   - File: `airflow-core/src/airflow/api_fastapi/core_api/routes/ui/deadlines.py` (1 matched line(s); example: `["id", "created_at", "name"],`)
   - (32 more file(s) in the same fix)

36. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35805
   - Fix commit: https://github.com/storybookjs/storybook/commit/7858a0cb5ea95429eb8d691093f05ae0c503c42a
   - Fix subject: Angular: Harden docgen analyzer review fixes
   - File: `code/lib/angular-cm/src/analyzer/decorators.ts` (7 matched line(s); example: `const { checker, ts } = ctx;`)
   - File: `code/lib/angular-cm/src/analyzer/inheritance.ts` (11 matched line(s); example: `visited: Set<ts.Node> = new Set([classNode])`)
   - (7 more file(s) in the same fix)

37. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46738
   - Fix commit: https://github.com/huggingface/transformers/commit/0f93ffab7ee41073d268062f29385d2cfbdfea73
   - Fix subject: Fix CUDA Graph breaking host to device copy from scalar tensor allocation (#47547)
   - File: `src/transformers/models/prophetnet/modeling_prophetnet.py` (1 matched line(s); example: `neg_inf_t = torch.tensor(neg_inf, dtype=dtype, device=device)`)

38. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/b60605ca76c44b699d4d9153a5bd658c360c8dee
   - Fix subject: fix(browser): preserve pre-transform request defaults (#10748)
   - File: `packages/vitest/src/node/plugins/server.ts` (1 matched line(s); example: `preTransformRequests: false,`)

39. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47452
   - Fix commit: https://github.com/huggingface/transformers/commit/50a952d06c8f593b5a0cea5dc8040fad9761ea67
   - Fix subject: Fix: Add kwargs in LFM2.5 conv layers (#50022)
   - File: `src/transformers/models/lfm2/modeling_lfm2.py` (2 matched line(s); example: `hidden_states = causal_conv1d_fn(`)
   - File: `src/transformers/models/lfm2/modular_lfm2.py` (2 matched line(s); example: `hidden_states = causal_conv1d_fn(`)
   - (1 more file(s) in the same fix)

40. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15239
   - Fix commit: https://github.com/remix-run/react-router/commit/575e6ba3f4c4479af7d24cbde27a95b4a3c6face
   - Fix subject: fix: support windows command shims during the installation process (#15565)
   - File: `packages/create-react-router/index.ts` (1 matched line(s); example: `let child = spawn(command, args, options);`)
