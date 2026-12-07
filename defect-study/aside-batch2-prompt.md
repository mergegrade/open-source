# Aside prompt: G1 pairs batch 2/5 (labels-aside-batches.csv)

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

1. **pandas-dev/pandas**
   - Pull request: https://github.com/pandas-dev/pandas/pull/64347
   - Fix commit: https://github.com/pandas-dev/pandas/commit/6029136003e9bf58b87f09cd6a5423192905009d
   - Fix subject: BUG: parallel read_csv raised on huge ints with dtype_backend="pyarrow" (GH#66259) (#66710)
   - File: `pandas/io/parsers/readers.py` (2 matched line(s); example: `except (ParserError, UnicodeDecodeError):`)

2. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/7d8ed3e9b70f23eb9c05b3693f19c528799d78cc
   - Fix subject: fix(browser): delay server `listen` until tests start running (#11366)
   - File: `packages/vitest/src/node/plugins/browserLoader.ts` (1 matched line(s); example: `await server.listen(config.api.port)`)

3. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10917
   - Fix commit: https://github.com/vitest-dev/vitest/commit/a5022655de04ec3581026dac16b11251e4b6d40d
   - Fix subject: fix(browser): keep failure screenshot per attempt (#11694)
   - File: `packages/browser/src/client/tester/runner.ts` (1 matched line(s); example: `'${task.fullTestName.replace(/\W/g, '-')}.png',`)

4. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21580
   - Fix commit: https://github.com/vitejs/vite/commit/2a8c0f05c76e35c43ab3560984a5103c8db8dbcd
   - Fix subject: fix(build): correct preloads when chunkImportMap is enabled with non-root base (#23698)
   - File: `packages/vite/src/node/plugins/html.ts` (1 matched line(s); example: `const chunkImportMap =`)

5. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15185
   - Fix commit: https://github.com/remix-run/react-router/commit/2c162ec973b75dc176908a512274b58f76113085
   - Fix subject: fix(express): don't apply the Host port to a forwarded host without a port (#15760)
   - File: `packages/react-router-express/server.ts` (3 matched line(s); example: `let [, hostnamePortStr] = req.app?.enabled("trust proxy")`)

6. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47573
   - Fix commit: https://github.com/huggingface/transformers/commit/d53e587669ec639a422ca33f3711b48f24cdf135
   - Fix subject: Fix image processor class-level size mutation and min_pixels handling (#48916)
   - File: `src/transformers/models/minimax_m3_vl/image_processing_minimax_m3_vl.py` (3 matched line(s); example: `size = self.size if size is None else size`)
   - File: `src/transformers/models/minimax_m3_vl/modular_minimax_m3_vl.py` (1 matched line(s); example: `size = self.size if size is None else size`)

7. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/48342
   - Fix commit: https://github.com/huggingface/transformers/commit/3197876523ebee6adc7877b1853fc4932bef0f9f
   - Fix subject: fix failed test cases for glm5_next (#48497)
   - File: `src/transformers/models/glm5_next/modular_glm5_next.py` (1 matched line(s); example: `_no_split_modules = ["Glm5NextTextDecoderLayer", "Glm5NextVisionBlock"]`)

8. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47452
   - Fix commit: https://github.com/huggingface/transformers/commit/2f6f6912aff24e5d31b20a129a19b6c1819bca60
   - Fix subject: :red-circle: fix(nemotron_h): honor configured Mamba time-step limits (#48989)
   - File: `src/transformers/models/nemotron_h/modeling_nemotron_h.py` (1 matched line(s); example: `self.time_step_limit = (config.time_step_min, float("inf"))`)

9. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47186
   - Fix commit: https://github.com/huggingface/transformers/commit/279dbcf4d66051c6e184d8d6960e96294d830f11
   - Fix subject: Fix Qwen2.5-Omni / Qwen3-Omni-MoE generation with a compilable cache (#47872)
   - File: `src/transformers/models/qwen2_5_omni/modeling_qwen2_5_omni.py` (3 matched line(s); example: `delta0 = (1 - attention_mask).sum(dim=-1).unsqueeze(1)`)
   - File: `src/transformers/models/qwen2_5_omni/modular_qwen2_5_omni.py` (3 matched line(s); example: `delta0 = (1 - attention_mask).sum(dim=-1).unsqueeze(1)`)
   - (1 more file(s) in the same fix)

10. **sveltejs/svelte**
   - Pull request: https://github.com/sveltejs/svelte/pull/18694
   - Fix commit: https://github.com/sveltejs/svelte/commit/890f873322a4bf34c1083c72f6890d2300d3db61
   - Fix subject: fix: preserve caller context when nested async helpers suspend (#19181)
   - File: `packages/svelte/src/internal/client/reactivity/async.js` (1 matched line(s); example: `unsave();`)

11. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/870024d9c4bcf239a94b7212455930da8e59af55
   - Fix subject: Fix the SDPA position bias mask overflowing under autocast (#51481)
   - File: `src/transformers/integrations/sdpa_attention.py` (1 matched line(s); example: `min_dtype = torch.finfo(key.dtype).min`)

12. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47867
   - Fix commit: https://github.com/huggingface/transformers/commit/af739912e42eae2aaa904b07ffb770bd5b099582
   - Fix subject: Fix DFlash sampled candidates losing the batch dimension (#48281)
   - File: `src/transformers/generation/candidate_generator.py` (1 matched line(s); example: `candidate_ids = torch.multinomial(probs.squeeze(0), num_samples=1)`)

13. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35048
   - Fix commit: https://github.com/storybookjs/storybook/commit/23a78efcbf4c1b4116ddbfbb97734b5a5e3c9c6f
   - Fix subject: Fix docgen hot update controls refresh
   - File: `code/core/src/shared/open-service/services/docgen/server.ts` (1 matched line(s); example: `return runtime.queries.getDocgen({ id }) !== undefined;`)

14. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46092
   - Fix commit: https://github.com/huggingface/transformers/commit/bc0e71ffef22474fc14fcaa4b399d824eebc0e50
   - Fix subject: Fix stack_frames > 1 wiring bug in MiniCPMV4_6VideoProcessor (#49752)
   - File: `src/transformers/models/minicpmv4_6/video_processing_minicpmv4_6.py` (1 matched line(s); example: `grouped_videos, grouped_videos_index = group_videos_by_shape(videos)`)

15. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47867
   - Fix commit: https://github.com/huggingface/transformers/commit/18388f3b684f6e80ba21e25be5b27bf7b342b7ec
   - Fix subject: Fix DFlash candidate token device mismatch with device_map="auto" (#47877)
   - File: `src/transformers/generation/candidate_generator.py` (7 matched line(s); example: `[model_outputs.hidden_states[i + 1][:, :num_last_main_model_tokens] for i in self.target_layer_ids], dim=-1`)

16. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10972
   - Fix commit: https://github.com/vitest-dev/vitest/commit/15cc006aa9f8683dc5f7e895d011fa7dc751ce35
   - Fix subject: fix: don't print an interceptor warning in browser mode (#11377)
   - File: `packages/browser/src/node/rpc.ts` (1 matched line(s); example: `checkFileAccess(module.redirect)`)
   - File: `packages/mocker/src/node/interceptorPlugin.ts` (2 matched line(s); example: `if (options.registerWebSocketEvents === false) {`)

17. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/37c24015846c98abab4529a17e924cb4a476635f
   - Fix subject: fix(browser): prebundle vite module runner with vitest (fix #10836) (#10856)
   - File: `packages/browser/src/node/index.ts` (1 matched line(s); example: `'vite/module-runner',`)

18. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/5e69aba6540019bce86201ceb34311d45d909e94
   - Fix subject: fix: own the post-restart rerun, keep `process.exit` disabled in workers (#10963)
   - File: `packages/vitest/src/node/core.ts` (1 matched line(s); example: `await this._restart('config')`)

19. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/16335
   - Fix commit: https://github.com/withastro/astro/commit/0216368c621dd033223ca91d670801fe423d631d
   - Fix subject: fix(cloudflare): respect explicit `cache.enabled: false` in wrangler config (#17376)
   - File: `packages/integrations/cloudflare/src/wrangler.ts` (1 matched line(s); example: `cache: needsWorkerCache && !config.cache?.enabled ? { enabled: true } : undefined,`)

20. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/48337
   - Fix commit: https://github.com/huggingface/transformers/commit/5c65f7c651a646bca8a6f85ae3cfa866ee6a606f
   - Fix subject: Fix Qwen4-Exp indexer position cache lifecycle (#49840)
   - File: `src/transformers/models/qwen4_exp/modular_qwen4_exp.py` (5 matched line(s); example: `if past_key_values is not None:`)

21. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35063
   - Fix commit: https://github.com/storybookjs/storybook/commit/d2ae6b21968811d762af1fb39b98a538bbb6153b
   - Fix subject: Fix manifest story shape gating
   - File: `code/core/src/core-server/utils/manifests/manifests.ts` (1 matched line(s); example: `): ComponentsManifest {`)
   - File: `code/core/src/types/modules/core-common.ts` (1 matched line(s); example: `id: string;`)

22. **scikit-learn/scikit-learn**
   - Pull request: https://github.com/scikit-learn/scikit-learn/pull/33959
   - Fix commit: https://github.com/scikit-learn/scikit-learn/commit/4347a16712cb2bfe51c376ff60ad9c033a689abf
   - Fix subject: FIX indexable with dataframes (#34605)
   - File: `sklearn/utils/validation.py` (1 matched line(s); example: `return nw.from_native(iterable, allow_series=True)`)

23. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15318
   - Fix commit: https://github.com/remix-run/react-router/commit/16b49a49c06f70303ea775002b2e3d338e690567
   - Fix subject: fix: prevent stale discovery after manifest mismatch (#15489)
   - File: `integration/rsc-client-version-test.ts` (10 matched line(s); example: `<Link to="/other?token=abc123&ref=campaign#section1">`)
   - File: `packages/react-router/lib/dom/ssr/fog-of-war.ts` (8 matched line(s); example: `if (sessionStorage.getItem(MANIFEST_VERSION_STORAGE_KEY) === version) {`)

24. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/e689752d56e78e47dc72d0bd368e239247c45a5b
   - Fix subject: A11y: Fix SummaryScreen region nesting
   - File: `code/core/src/manager/components/review/screens/SummaryScreen.tsx` (2 matched line(s); example: `const Footer = styled.div(({ theme }) => ({`)

25. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46738
   - Fix commit: https://github.com/huggingface/transformers/commit/9ad4b85842a59fe6813395849d77dcd19bdc1015
   - Fix subject: fix bugs for clvp model (#47127)
   - File: `src/transformers/models/clvp/modeling_clvp.py` (1 matched line(s); example: `filler[-3:] = torch.tensor(decoder_fixing_codes[1:], device=speech_ids.device, dtype=speech_ids.dtype)`)

26. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/5e7b03849046da883a8c6faf818417e1f7e2697b
   - Fix subject: Fix review state synchronization races
   - File: `code/core/src/core-server/server-channel/review-channel.ts` (2 matched line(s); example: `subscribeToModuleGraphChanges(() => {`)
   - File: `code/core/src/manager/components/review/ReviewPage.stories.tsx` (2 matched line(s); example: `const applyReviewState = () => {`)
   - (2 more file(s) in the same fix)

27. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/9f710d304579f8af08c2ba29018ab492f06aff91
   - Fix subject: fix(browser): don't hang when `ui: true` in projects (#10994)
   - File: `packages/vitest/src/node/core.ts` (2 matched line(s); example: `if (resolved.api && resolved.watch && apiNeeded) {`)

28. **remix-run/react-router**
   - Pull request: https://github.com/remix-run/react-router/pull/15291
   - Fix commit: https://github.com/remix-run/react-router/commit/c8b6961693b27050ec32a79efaaa762107562199
   - Fix subject: fix: pass --conditions as argv when relaunching the dev CLI (#15435)
   - File: `integration/cli-test.ts` (2 matched line(s); example: `return (`)
   - File: `packages/react-router-dev/restart-with-conditions.ts` (10 matched line(s); example: `const mergedOptions = [process.env.NODE_OPTIONS, nodeOptions]`)

29. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/3384908511545a9c146de65f01f3d29b90b2add6
   - Fix subject: Fix inkling embedding norm (#48786)
   - File: `src/transformers/conversion_mapping.py` (1 matched line(s); example: `target_patterns=r"model.language_model.embed_norm.weight",`)
   - File: `src/transformers/models/inkling/modeling_inkling.py` (2 matched line(s); example: `self.embed_tokens = nn.Embedding(config.vocab_size, config.hidden_size, self.padding_idx)`)
   - (1 more file(s) in the same fix)

30. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17175
   - Fix commit: https://github.com/withastro/astro/commit/7c541a70c5c3688e7f159d8e1b39888a54f1bee4
   - Fix subject: Fix @astrojs/cloudflare frontmatter dep-scan breaking on regex literals with quote characters (#17789)
   - File: `packages/integrations/cloudflare/src/rolldown-plugin-astro-frontmatter.ts` (7 matched line(s); example: `const RETURN_REPLACE_RE =`)

31. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47630
   - Fix commit: https://github.com/huggingface/transformers/commit/047de769ac3722d0e5acc52a996f9a7faf40a4bd
   - Fix subject: [Zamba] Fix associative scan breaking ONNX export and OOM in integration test (#49092)
   - File: `src/transformers/models/zamba/modeling_zamba.py` (2 matched line(s); example: `is_tracing,`)

32. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35923
   - Fix commit: https://github.com/storybookjs/storybook/commit/ea0519a18b027f8afc44dd9ccce30dacc73672a1
   - Fix subject: Angular: Fix snippet drops, factory overrides, spurious fields, and String.raw
   - File: `code/frameworks/angular-vite/src/docgen/story-docs-build.ts` (2 matched line(s); example: `const shape = storyShape(exportName, deps);`)

33. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/41992
   - Fix commit: https://github.com/huggingface/transformers/commit/6d50f25486e1694f7611d2ead692a2da7a30bf0f
   - Fix subject: Executorch exporter fixes (#47243)
   - File: `src/transformers/exporters/base.py` (1 matched line(s); example: `components = decompose_for_generation(model, sample_inputs)`)
   - File: `src/transformers/exporters/exporter_dynamo.py` (13 matched line(s); example: `"transformers.models.glm_image.modeling_glm_image.GlmImageVisionAttention.forward",`)
   - (2 more file(s) in the same fix)

34. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10846
   - Fix commit: https://github.com/vitest-dev/vitest/commit/210ba00cbb399bbc15791ab43e7826990df86aa9
   - Fix subject:  fix: preserve correct root during resolve config (#10909)
   - File: `packages/vitest/src/node/projects/resolveProjects.ts` (2 matched line(s); example: `parentViteConfig,`)

35. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68078
   - Fix commit: https://github.com/apache/airflow/commit/f0684b04ccc90154e906c50071579b71cdbeb0c4
   - Fix subject: Revert "Explicitly initialize Task SDK Stats in API server lifespan (hardenin…" (#68481)
   - File: `airflow-core/src/airflow/api_fastapi/app.py` (12 matched line(s); example: `def _initialize_task_sdk_stats() -> None:`)

36. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/d7d894cf917562d62c61497588ab64e4ae2c699d
   - Fix subject: Fix inkling feature extractor (#47349)
   - File: `src/transformers/models/inkling/image_processing_inkling.py` (1 matched line(s); example: `do_resize = True`)
   - File: `src/transformers/models/inkling/modeling_inkling.py` (1 matched line(s); example: `def forward(self, audio_input_ids: torch.Tensor) -> torch.Tensor:`)
   - (2 more file(s) in the same fix)

37. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/45847
   - Fix commit: https://github.com/huggingface/transformers/commit/7a87b4f52040b5540aadff76d44b902c1a3b6042
   - Fix subject: Fix three chat parsing bugs (#50655)
   - File: `src/transformers/utils/chat_parsing/content_parsers.py` (1 matched line(s); example: `working = re.sub(r"(?<=[{,])(\w+):", r'"\1":', working)`)
   - File: `src/transformers/utils/chat_parsing/response_parser.py` (10 matched line(s); example: `else:  # "close" (always the implicit region's close here,`)

38. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46556
   - Fix commit: https://github.com/huggingface/transformers/commit/e6f44c33fe6f817411c98aa5d3b0e567a6bb6bdb
   - Fix subject: Fix PaliGemma labels for unpadded batches (#51222)
   - File: `src/transformers/models/paligemma/processing_paligemma.py` (3 matched line(s); example: `labels = np.array(result["input_ids"])`)

39. **vuejs/core**
   - Pull request: https://github.com/vuejs/core/pull/11682
   - Fix commit: https://github.com/vuejs/core/commit/1fdc4382c27e3180d428264df7b67046594bbe10
   - Fix subject: fix(compiler-core): keep svg, math and foreignObject as blocks in stable v-for (#15894)
   - File: `packages/compiler-core/src/transforms/transformElement.ts` (2 matched line(s); example: `let isBlockRequired = false`)

40. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46883
   - Fix commit: https://github.com/huggingface/transformers/commit/bf017e36f130188837bfd97d153103e430924886
   - Fix subject: [Fix] Fix multi-head latent attention (MLA) (#47761)
   - File: `src/transformers/models/axk1/modeling_axk1.py` (1 matched line(s); example: `@use_kernel_forward_from_hub("rotary_pos_emb")`)
   - File: `src/transformers/models/deepseek_v3/modeling_deepseek_v3.py` (1 matched line(s); example: `@use_kernel_forward_from_hub("rotary_pos_emb")`)
   - (2 more file(s) in the same fix)
