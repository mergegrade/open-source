# Aside prompt: G1 pairs batch 1/5 (labels-aside-batches.csv)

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
   - Pull request: https://github.com/storybookjs/storybook/pull/35063
   - Fix commit: https://github.com/storybookjs/storybook/commit/56e24096d4fb58c5c01a737c0f4d242fc8d88bb5
   - Fix subject: fix(core): ASCII-safe open-service static-snapshot filenames
   - File: `code/core/src/shared/open-service/services/docgen/paths.ts` (1 matched line(s); example: `return '${id}.json';`)

2. **pandas-dev/pandas**
   - Pull request: https://github.com/pandas-dev/pandas/pull/64347
   - Fix commit: https://github.com/pandas-dev/pandas/commit/310b25674feb9a91d5e74bb835029d3d24e62b82
   - Fix subject: BUG: read_csv parallel default ignored CPU affinity and cgroup limits (#66613)
   - File: `pandas/core/config_init.py` (4 matched line(s); example: `for large files).  ''None'' (the default) means use ''min(os.cpu_count(), 4)''.`)
   - File: `pandas/io/parsers/readers.py` (7 matched line(s); example: `_max = get_option("mode.max_threads")`)

3. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47452
   - Fix commit: https://github.com/huggingface/transformers/commit/77f69441c3382519eb6aac33fb7117c92df7a224
   - Fix subject: Fix modular for mamba packages (#47494)
   - File: `src/transformers/models/falcon_mamba/modeling_falcon_mamba.py` (2 matched line(s); example: `all((selective_state_update, selective_scan_fn, falcon_mamba_inner_fn))`)
   - File: `src/transformers/models/falcon_mamba/modular_falcon_mamba.py` (1 matched line(s); example: `return falcon_mamba_inner_fn(`)

4. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/7c5fd6f1faf4d87d0c9c5836ee47cc0d6d529ca3
   - Fix subject: fix(i18n): render 404 page from composable i18n() for locale-less paths (#18241)
   - File: `packages/astro/src/core/fetch/index.ts` (1 matched line(s); example: `return finalizeI18n(compiled, state, response);`)

5. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10744
   - Fix commit: https://github.com/vitest-dev/vitest/commit/346d3896b65c3c907174447a035807342799f346
   - Fix subject: fix(vm): don't reuse scripts across vite environments (#11395)
   - File: `packages/vitest/src/runtime/moduleRunner/moduleEvaluator.ts` (3 matched line(s); example: `let script = vmInlineScriptCache.get(id)`)

6. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/69913
   - Fix commit: https://github.com/apache/airflow/commit/5484ce8301a163f12e1fbed58f61dd019fddef84
   - Fix subject: Fix DagRun.dag_versions after partial run_on_latest_version clear (#71459)
   - File: `airflow-core/src/airflow/api_fastapi/common/db/dag_runs.py` (1 matched line(s); example: `versions_by_id = {dv.id: dv for dv in session.scalars(dv_query)}`)

7. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35516
   - Fix commit: https://github.com/storybookjs/storybook/commit/f21bf843b2f01b35a33d342c67505232b888b153
   - Fix subject: fix(core): answer module graph lookups from the engine, not synced state
   - File: `code/core/src/shared/open-service/toolsets/stories/definition.ts` (1 matched line(s); example: `internal: true,`)

8. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21580
   - Fix commit: https://github.com/vitejs/vite/commit/648bd04933093d0aac9565f21a49811437776886
   - Fix subject: fix: strip pure CSS chunk imports when chunkImportMap is enabled (#22841)
   - File: `packages/vite/src/node/plugins/importAnalysisBuild.ts` (12 matched line(s); example: `const decoder = new TextDecoder()`)

9. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10674
   - Fix commit: https://github.com/vitest-dev/vitest/commit/15cc006aa9f8683dc5f7e895d011fa7dc751ce35
   - Fix subject: fix: don't print an interceptor warning in browser mode (#11377)
   - File: `packages/browser/src/node/rpc.ts` (1 matched line(s); example: `checkFileAccess(resolve(project.config.root, path))`)

10. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35726
   - Fix commit: https://github.com/storybookjs/storybook/commit/6f9fd92efd43638cc6f64e4f9f378c90c3125de9
   - Fix subject: fix(core): wait for the status store to sync before stories changed reads it
   - File: `code/core/src/core-server/presets/common-preset.ts` (3 matched line(s); example: `CHANGE_DETECTION_STATUS_TYPE_ID,`)

11. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/dd29d62b1e7bd071804f822e90361cf5c9784682
   - Fix subject: fix(astro): resolve context.props when actions() or pages() run before middleware() (#18243)
   - File: `packages/astro/src/core/pages/handler.ts` (1 matched line(s); example: `return await handlePages(state, ctx);`)

12. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/16745
   - Fix commit: https://github.com/withastro/astro/commit/186a1e74c2eb342ea35a73fc2c0b1930b3c08921
   - Fix subject: fix(logger): allows setting in updateConfig() (#17391)
   - File: `packages/astro/src/core/base-pipeline.ts` (1 matched line(s); example: `this.logger = await loadLogger(this.manifest.loggerConfig);`)
   - File: `packages/astro/src/core/logger/load.ts` (1 matched line(s); example: `return await loadLogger(astroConfig.logger, inlineAstroConfig.logLevel);`)

13. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/67245751e02fb94223266d3c55cc7d7ac65ab060
   - Fix subject: fix(dev): load renderers before resolving built-in routes so server islands render framework components (#18000)
   - File: `packages/astro/src/vite-plugin-app/environment.ts` (4 matched line(s); example: `const filePath = new URL('${routeData.component}', manifest.rootDir);`)

14. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/36a5fa1327d1b6159614e4e773c2757aab9cb671
   - Fix subject: fix(ui): fix html reporter crash when --bail cancels files (#11693)
   - File: `packages/vitest/src/utils/graph.ts` (3 matched line(s); example: `let environment: DevEnvironment | undefined`)

15. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35017
   - Fix commit: https://github.com/storybookjs/storybook/commit/03feaacf133b52f74ada32e8b8c6749b6af2f9b4
   - Fix subject: fix(open-service): reject unhandled remote commands
   - File: `code/core/src/shared/open-service/service-transport.ts` (7 matched line(s); example: `const pending = new Map<`)

16. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/62501
   - Fix commit: https://github.com/apache/airflow/commit/bf022cc64f2a0f621922b6ed2ddfba59c0c705d4
   - Fix subject: Fix duplicate pending Dag runs for the same asset partition key (#71074)
   - File: `airflow-core/src/airflow/assets/manager.py` (4 matched line(s); example: `session: Session,`)

17. **sveltejs/svelte**
   - Pull request: https://github.com/sveltejs/svelte/pull/18591
   - Fix commit: https://github.com/sveltejs/svelte/commit/864de81bb67372af9783081b039d946dcdb5aabf
   - Fix subject: fix: keep the current selection of a `<select>` when its `defaultValue` is applied (#18719)
   - File: `packages/svelte/src/compiler/phases/3-transform/client/visitors/RegularElement.js` (8 matched line(s); example: `for (const attribute of /** @type {AST.Attribute[]} */ (attributes)) {`)
   - File: `packages/svelte/src/internal/client/dom/elements/attributes.js` (2 matched line(s); example: `set_default_select_value(select, next.defaultValue, false);`)
   - (1 more file(s) in the same fix)

18. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47630
   - Fix commit: https://github.com/huggingface/transformers/commit/93fbc5509f0dfa79cfb1d68be92466f4da4155d2
   - Fix subject: [`GDN`] Fix recurrent FLA fallback (#48266)
   - File: `src/transformers/integrations/hub_kernels.py` (2 matched line(s); example: `"recurrent_gated_delta_rule": "ops.gated_delta_rule",`)
   - File: `src/transformers/models/olmo_hybrid/modeling_olmo_hybrid.py` (1 matched line(s); example: `@use_kernel_func_from_hub_with_fallback("recurrent_gated_delta_rule", "fla")`)
   - (4 more file(s) in the same fix)

19. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17543
   - Fix commit: https://github.com/withastro/astro/commit/97140b23f4f8d5dae1b2bfe6c69bd602e262eee9
   - Fix subject: fix(collections): chunk writing of collections (#17724)
   - File: `packages/astro/src/content/data-store-writer.ts` (1 matched line(s); example: `for (const part of chunkString(stringified, this.#chunkSize)) {`)

20. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68909
   - Fix commit: https://github.com/apache/airflow/commit/78b88db5aba7e0eb972680bc503df04e52e42d3a
   - Fix subject: Regenerate UI client and fix deadline alerts with no fixed interval (#70637)
   - File: `airflow-core/src/airflow/ui/openapi-gen/requests/schemas.gen.ts` (3 matched line(s); example: `type: 'number',`)
   - File: `airflow-core/src/airflow/ui/openapi-gen/requests/types.gen.ts` (1 matched line(s); example: `interval: number;`)
   - (4 more file(s) in the same fix)

21. **excalidraw/excalidraw**
   - Pull request: https://github.com/excalidraw/excalidraw/pull/11532
   - Fix commit: https://github.com/excalidraw/excalidraw/commit/a758e93d6a03e9f995973703cb886850a398a6d3
   - Fix subject: fix(editor): restore centered flowchart node creation (#12500)
   - File: `packages/element/src/flowchart.ts` (6 matched line(s); example: `return start < primaryStart + nodePrimarySize && end > primaryStart;`)

22. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22453
   - Fix commit: https://github.com/vitejs/vite/commit/da727337b13ac6144e523eb06852b2a52c377f22
   - Fix subject: fix: use literal envPrefix queries for Vite Task (#22706)
   - File: `packages/vite/src/node/env.ts` (1 matched line(s); example: `Object.assign(env, getEnvs('${prefix}*'))`)

23. **sveltejs/svelte**
   - Pull request: https://github.com/sveltejs/svelte/pull/18694
   - Fix commit: https://github.com/sveltejs/svelte/commit/bd8c52ec483306ff90488b9a94703f39ae0dcf41
   - Fix subject: fix: don't leak reactive context past nested awaits in production (#19134)
   - File: `packages/svelte/src/compiler/phases/2-analyze/visitors/AwaitExpression.js` (4 matched line(s); example: `const expression = /** @type {ExpressionMetadata} */ (context.state.expression);`)

24. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/16335
   - Fix commit: https://github.com/withastro/astro/commit/0c32649d378600884f3977300d21cabe58090a97
   - Fix subject: fix(cloudflare): don't mutate immutable headers on cached responses (#17481)
   - File: `packages/integrations/cloudflare/src/utils/handler.ts` (2 matched line(s); example: `if (cacheProviderEnabled && !response.headers.has('Cloudflare-CDN-Cache-Control')) {`)

25. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/23101
   - Fix commit: https://github.com/vitejs/vite/commit/facc2fb1fffce03d9e2dd7011d0bd0eeddc7d0f6
   - Fix subject: fix: remove input option unescaping for now (#23694)
   - File: `packages/vite/src/node/config.ts` (6 matched line(s); example: `function normalizeInput(`)

26. **excalidraw/excalidraw**
   - Pull request: https://github.com/excalidraw/excalidraw/pull/11554
   - Fix commit: https://github.com/excalidraw/excalidraw/commit/5b0f5a4c2da21e62c6b8cc8ed3da0d3715f11d82
   - Fix subject: fix(editor): revert viewport animation back to 500ms (#11600)
   - File: `packages/excalidraw/viewport.ts` (2 matched line(s); example: `const DEFAULT_SCROLL_ANIMATION_DURATION = 250;`)

27. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46405
   - Fix commit: https://github.com/huggingface/transformers/commit/709a48f684e80545fa67e840398f73aaffc8dc84
   - Fix subject: Kimi video fix (#50633)
   - File: `src/transformers/models/kimi_k25/modeling_kimi_k25.py` (1 matched line(s); example: `split_sizes = (image_grid_thw.prod(-1) // merge_kernel_size).tolist()`)
   - File: `src/transformers/models/kimi_k25/modular_kimi_k25.py` (1 matched line(s); example: `split_sizes = (image_grid_thw.prod(-1) // merge_kernel_size).tolist()`)

28. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21580
   - Fix commit: https://github.com/vitejs/vite/commit/8340bb51cab703427a13d5df40b0005352c1b676
   - Fix subject: fix(html): omit nonce on import map when cspNonce is unset (#22713)
   - File: `packages/vite/src/node/plugins/html.ts` (1 matched line(s); example: `attrs: { type: 'importmap', nonce },`)

29. **sveltejs/svelte**
   - Pull request: https://github.com/sveltejs/svelte/pull/18453
   - Fix commit: https://github.com/sveltejs/svelte/commit/f2648b353778493494c6dd3a7d020b1f08eb5def
   - Fix subject: fix: end a restored reaction context at the end of its synchronous segment (#18694)
   - File: `packages/svelte/src/internal/client/reactivity/async.js` (1 matched line(s); example: `queue_micro_task(unset_context);`)

30. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17084
   - Fix commit: https://github.com/withastro/astro/commit/2043e4fc0f906665a04cac2a94db2aeea1f8e225
   - Fix subject: fix(incremental): include CSS source in dependency hash to prevent stale cache hits (#17704)\n\nCSS modules have empty `code` in Vite's prerender bundle because their\ncontent is extracted into separate assets. The incremental build's\n`hashModules()` was hashing only the (empty) bundle code, so CSS edits\nnever changed the dependency hash and cached pages kept referencing\nstale CSS filenames.\n\nWhen a module's code is empty and its ID matches a CSS file pattern,\nread the source file from disk and hash its contents instead." (#17705)
   - File: `packages/astro/src/core/build/plugins/plugin-incremental.ts` (1 matched line(s); example: `if (code != null) {`)

31. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10846
   - Fix commit: https://github.com/vitest-dev/vitest/commit/66c1cbb53a1bf2a59888df2fa3c002958d21394c
   - Fix subject: fix: combine multiple --project filters correctly (#10988)
   - File: `packages/vitest/src/node/projects/resolveProjects.ts` (5 matched line(s); example: `const keepAllInstances = matchesEntryFilter(globalConfig.project, parentName, entry.ancestors)`)

32. **pandas-dev/pandas**
   - Pull request: https://github.com/pandas-dev/pandas/pull/65284
   - Fix commit: https://github.com/pandas-dev/pandas/commit/7188e5ed04be1475619cee8f67079d1c30705050
   - Fix subject: BUG: isin gave false matches above 2**53 across mixed numeric dtypes (#66794)
   - File: `pandas/core/algorithms.py` (3 matched line(s); example: `needs_object = (`)

33. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/40e1bdbadf540d4e8237b744a9398998afd5d38d
   - Fix subject: Fix assisted decoding for models with EncoderDecoder cache & OlmoHybrid (#47361)
   - File: `src/transformers/cache_utils.py` (2 matched line(s); example: `def get_query_offset(self, layer_idx: int) -> int:`)

34. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/11033
   - Fix commit: https://github.com/vitest-dev/vitest/commit/b0f2b3bb9d81007cc10390da5d802e5d673e7b9e
   - Fix subject: fix: track project files and mocks with --changed (#11432)
   - File: `packages/mocker/src/node/hoistMocksPlugin.ts` (1 matched line(s); example: `return { meta: { vitestStaticMocks: null } }`)
   - File: `packages/vitest/src/node/pools/rpc.ts` (19 matched line(s); example: `function getStaticMocks(node: EnvironmentModuleNode): StaticMockCall[] | null | undefined {`)

35. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46401
   - Fix commit: https://github.com/huggingface/transformers/commit/65c60cdb59246c6d54d5e4c0b0f709568fdc20c5
   - Fix subject: [`Blip2`] Fix cross attention reshape (#46695)
   - File: `src/transformers/models/blip_2/modeling_blip_2.py` (1 matched line(s); example: `attn_output = attn_output.reshape(*input_shape, -1).contiguous()`)
   - File: `src/transformers/models/instructblip/modeling_instructblip.py` (1 matched line(s); example: `attn_output = attn_output.reshape(*input_shape, -1).contiguous()`)
   - (1 more file(s) in the same fix)

36. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17099
   - Fix commit: https://github.com/withastro/astro/commit/6929e4034fcc7e11d96d0327b5d8ca126ae826ef
   - Fix subject: fix(@astrojs/cloudflare): respect integration-defined image services (#17285)
   - File: `packages/integrations/cloudflare/src/index.ts` (4 matched line(s); example: `hasUserBuildImageService = hasBuildImageService && hasUserImageService(config.image);`)
   - File: `packages/integrations/cloudflare/src/utils/image-config.ts` (1 matched line(s); example: `return !!config.service?.entrypoint && config.service.entrypoint !== SHARP_IMAGE_SERVICE;`)

37. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68568
   - Fix commit: https://github.com/apache/airflow/commit/baa949fd4b030ebdfe9c9aa1c27543ac8e64a76a
   - Fix subject: Fix Dag metrics dropped when a tag contains invalid characters (#72364)
   - File: `shared/observability/src/airflow_shared/observability/metrics/stats.py` (1 matched line(s); example: `result[key] = value`)

38. **pandas-dev/pandas**
   - Pull request: https://github.com/pandas-dev/pandas/pull/64347
   - Fix commit: https://github.com/pandas-dev/pandas/commit/99fc41da30855dc942c1a728f9670363d255498e
   - Fix subject: BUG: parallel read_csv could leave the file mapped when it raised (GH-66259) (#66715)
   - File: `pandas/io/parsers/readers.py` (2 matched line(s); example: `with open(filepath, "rb") as fh:`)

39. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/14759
   - Fix commit: https://github.com/remix-run/react-router/commit/053fd6de9a254ae9617fdcef235f0698f6670c24
   - Fix subject: Revert "feat: add default web-streams based server entry (#14759)" (#15289)
   - File: `integration/defer-test.ts` (29 matched line(s); example: `const deferredHTMLStartString = '<script id="_R_">';`)
   - File: `integration/link-test.ts` (1 matched line(s); example: `expect(scripts.length).toEqual(4);`)
   - (3 more file(s) in the same fix)

40. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10583
   - Fix commit: https://github.com/vitest-dev/vitest/commit/6f990fef1625ffc1e1f1a442c9446d851b06b7cc
   - Fix subject: fix(api): publish the api token atomically (#11323)
   - File: `packages/vitest/src/node/config/apiToken.ts` (7 matched line(s); example: `function resolveTokenFromPath(tokenPath: string): { token: string; tokenCreated: boolean } {`)
