# Aside prompt: blind check of 40 re-judged G1 pairs (labels-check40.csv)

Claude made this prompt from `labels-check40.csv` and `candidates.csv` on 2026-12-07 after re-judging the 389
`bug` pairs with pull-request diff evidence. It is blind: Claude's verdicts are not shown. The pairs are a
seeded random draw (seed 20261207) of 20 re-judged `bug` and 20 re-judged `not`, shuffled, excluding the 10
pairs Aside already judged. Paste everything below the line into Aside.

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
   - Pull request: https://github.com/huggingface/transformers/pull/47181
   - Fix commit: https://github.com/huggingface/transformers/commit/9c36cb9a9b0e3161ee639995cbf36d816a618e90
   - Fix subject: Fix video `smart_resize` to compute the pixel budget with padded frame counts (#51155)
   - File: `src/transformers/models/cosmos3_edge/video_processing_cosmos3_edge.py` (2 matched line(s); example: `beta = math.sqrt((num_frames * height * width) / max_pixels)`)

2. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68175
   - Fix commit: https://github.com/apache/airflow/commit/6877aea6353cd0d54a622a6d7dcb4157888db060
   - Fix subject: Revert airflowctl dependency from airflow-core (#68856)
   - File: `airflow-core/src/airflow/api_fastapi/auth/managers/base_auth_manager.py` (11 matched line(s); example: `def get_cli_user(self) -> T:`)
   - File: `airflow-core/src/airflow/api_fastapi/auth/managers/simple/simple_auth_manager.py` (2 matched line(s); example: `def get_cli_user(self) -> SimpleAuthManagerUser:`)
   - (6 more file(s) in the same fix)

3. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/43838
   - Fix commit: https://github.com/huggingface/transformers/commit/c7f9c8815610d27e41a6b0b0cc9e2d3c49468d1d
   - Fix subject: [Qwen3ASR] Add hotword parsing, and fix language parsing and training. (#47111)
   - File: `src/transformers/models/qwen3_asr/convert_qwen3_asr_to_hf.py` (7 matched line(s); example: `chat_template_file = src_root / "chat_template.json"`)
   - File: `src/transformers/models/qwen3_asr/processing_qwen3_asr.py` (16 matched line(s); example: `labels = model_inputs.pop("mm_token_type_ids")`)
   - (1 more file(s) in the same fix)

4. **sveltejs/svelte**
   - Pull request: https://github.com/sveltejs/svelte/pull/18591
   - Fix commit: https://github.com/sveltejs/svelte/commit/2e8b57bc580b47004e4c48bf7dce11d4696ac785
   - Fix subject: fix: render `selected` options for `<select multiple>` with an array `value` on the server (#18720)
   - File: `packages/svelte/src/internal/server/renderer.js` (8 matched line(s); example: `this.local = parent`)

5. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17391
   - Fix commit: https://github.com/withastro/astro/commit/f61ba9cfb028d9f7448eda3fea2726e179d66391
   - Fix subject: fix(logger): loading at runtime when entrypoint is a URL (#17480)
   - File: `packages/astro/src/core/base-pipeline.ts` (1 matched line(s); example: `destination: await loadLoggerDestination(this.manifest.loggerConfig),`)
   - File: `packages/astro/src/core/logger/load.ts` (5 matched line(s); example: `return nodeLoggerCreator(config.config);`)

6. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68909
   - Fix commit: https://github.com/apache/airflow/commit/57cff7c409c158e1c1d0458db11e4c0d00f79f4c
   - Fix subject: Fix deadline callback data persistence (#69073)
   - File: `airflow-core/src/airflow/models/deadline.py` (7 matched line(s); example: `"deadline": {"id": self.id, "deadline_time": self.deadline_time},`)

7. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68028
   - Fix commit: https://github.com/apache/airflow/commit/9e5b7701f8ded5bca18d665ecc23ae1294a4f1b1
   - Fix subject: Fix asset event scheduling race condition and consistency (#62501)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (2 matched line(s); example: `session=session,`)

8. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10554
   - Fix commit: https://github.com/vitest-dev/vitest/commit/8ff9b9a9efca7c6cfd5243569440de8d7a33aec4
   - Fix subject: fix(mocker): restrict redirect mocks to the fs allowlist (#10972)
   - File: `packages/browser/src/node/index.ts` (1 matched line(s); example: `interceptorPlugin({ registry: mockerRegistry }),`)

9. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22587
   - Fix commit: https://github.com/vitejs/vite/commit/709eb8ee03d3c46269755334f59b7e9a353fc522
   - Fix subject: fix(bundled-dev): avoid stack overflow on `import.meta.hot.invalidate()` (#22797)
   - File: `packages/vite/src/node/server/environment.ts` (1 matched line(s); example: `this.invalidateModule(m, _client)`)

10. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47096
   - Fix commit: https://github.com/huggingface/transformers/commit/924266c478f7defb9841e9a759672b1234d6145c
   - Fix subject: Fix PaddleOCR-VL vision position interpolation alignment (#50384)
   - File: `src/transformers/models/paddleocr_vl/modeling_paddleocr_vl.py` (1 matched line(s); example: `self.interpolation_align_corners = True`)
   - File: `src/transformers/models/paddleocr_vl/modular_paddleocr_vl.py` (1 matched line(s); example: `self.interpolation_align_corners = True`)

11. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68108
   - Fix commit: https://github.com/apache/airflow/commit/f0c13dc5f948f7987728c571a43c0a7eeafbf521
   - Fix subject: Fix task callbacks being skipped when `TriggerDagRunOperator` gets a 404 (#70719)
   - File: `task-sdk/src/airflow/sdk/execution_time/task_runner.py` (1 matched line(s); example: `stats_tags = ti.stats_tags`)

12. **vuejs/core**
   - Pull request: https://github.com/vuejs/core/pull/15347
   - Fix commit: https://github.com/vuejs/core/commit/b8543dcf06eea9b5ca3e4550274d4aa4af21662b
   - Fix subject: Revert "fix(compiler-core): handle invalid static arg in same-name v-bind shorthand" (#15362)
   - File: `packages/compiler-core/src/errors.ts` (3 matched line(s); example: `[ErrorCodes.X_V_BIND_INVALID_SAME_NAME_ARGUMENT]:`)
   - File: `packages/compiler-core/src/transforms/transformVBindShorthand.ts` (5 matched line(s); example: `prop.exp = createSimpleExpression('undefined', false, arg.loc)`)

13. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/66608
   - Fix commit: https://github.com/apache/airflow/commit/07a0c4da099d28b6b387fb1c7ec416b00ba763a4
   - Fix subject: Fix TypeError clearing a DAG run when a queued-at deadline interval is stored as JSON (#70370)
   - File: `airflow-core/src/airflow/serialization/definitions/dag.py` (7 matched line(s); example: `deserialized_deadline_alert = decode_deadline_alert(`)

14. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47347
   - Fix commit: https://github.com/huggingface/transformers/commit/dce39210a56428d5cf5d6a03bbeb12f45c3918d0
   - Fix subject: [fix] inkling: mps + cuda mel spec extraction (#47432)
   - File: `src/transformers/models/inkling/feature_extraction_inkling.py` (1 matched line(s); example: `padded_inputs.audio_lengths + self.hop_length - 1, self.hop_length, rounding_mode="floor"`)
   - File: `src/transformers/models/inkling/processing_inkling.py` (2 matched line(s); example: `self.bin_centers = torch.linspace(dmel_min_value, dmel_max_value, num_dmel_bins, dtype=torch.float64)`)

15. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35214
   - Fix commit: https://github.com/storybookjs/storybook/commit/84002b38a747274b7dfb1ca84e8a201c9a3b3442
   - Fix subject: Fix change detection missing working-tree edits until a commit
   - File: `code/core/src/core-server/change-detection/change-detection-service.ts` (1 matched line(s); example: `this.unsubscribeModuleGraphRevision = moduleGraph.queries.graphRevision.subscribe(`)
   - File: `code/core/src/core-server/change-detection/change-detection.test-helpers.ts` (1 matched line(s); example: `get: () => 0,`)

16. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22587
   - Fix commit: https://github.com/vitejs/vite/commit/810032097079be1a7da0e2b09ec9d92dd07ec13f
   - Fix subject: fix(bundled-dev): avoid duplicated `buildEnd` (#22931)
   - File: `packages/vite/src/node/server/environment.ts` (1 matched line(s); example: `this.bundledDev?.close(),`)

17. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34963
   - Fix commit: https://github.com/storybookjs/storybook/commit/c05728a2e69f0c69bc522aab14101c829f84c110
   - Fix subject: Merge branch 'next' and fix open-service integration regressions.
   - File: `code/core/src/shared/open-service/services/docgen/server.ts` (2 matched line(s); example: `return Array.from(eligible.keys(), (componentId) => ({ componentId }));`)

18. **withastro/astro**
   - Pull request: https://github.com/withastro/astro/pull/17636
   - Fix commit: https://github.com/withastro/astro/commit/1b5a234f5205995ff3a1c7707c093e49f1f601e7
   - Fix subject: Fix trailing-slash redirect body to match the Location header target (#18018)
   - File: `packages/astro/src/core/routing/trailing-slash-handler.ts` (3 matched line(s); example: `relativeLocation: url.pathname,`)

19. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68108
   - Fix commit: https://github.com/apache/airflow/commit/9e5b7701f8ded5bca18d665ecc23ae1294a4f1b1
   - Fix subject: Fix asset event scheduling race condition and consistency (#62501)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (1 matched line(s); example: `if self._multi_team`)

20. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10744
   - Fix commit: https://github.com/vitest-dev/vitest/commit/c3ba16b35847d27fb9f01f38cdcb047c77e121f8
   - Fix subject: fix(vm): fall back to compiling from source when a module's code cache is rejected (#11031)
   - File: `packages/vitest/src/runtime/vm/esm-executor.ts` (3 matched line(s); example: `const cachedData = codeCache?.get(fileURL, code)`)

21. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/43838
   - Fix commit: https://github.com/huggingface/transformers/commit/b9320048e318bc71e3194a2638cfdcff2623e8a7
   - Fix subject: [AudioFlamingo3] Fix bfloat16 dtype mismatch in audio encoder positional embedding (#47258)
   - File: `src/transformers/models/qwen3_asr/modular_qwen3_asr.py` (1 matched line(s); example: `_keep_in_fp32_modules_strict = AttributeError()`)

22. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/64571
   - Fix commit: https://github.com/apache/airflow/commit/9e5b7701f8ded5bca18d665ecc23ae1294a4f1b1
   - Fix subject: Fix asset event scheduling race condition and consistency (#62501)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (2 matched line(s); example: `session=session,`)

23. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/35516
   - Fix commit: https://github.com/storybookjs/storybook/commit/3633ad64fb87a894a79b3b04241438315c2e9bc4
   - Fix subject: fix(core): render full union for named-alias enums in docgen manifests
   - File: `code/core/src/shared/open-service/toolsets/docs/manifest-formatter/parse-react-docgen.ts` (2 matched line(s); example: `type?: { name?: string; raw?: string };`)

24. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47867
   - Fix commit: https://github.com/huggingface/transformers/commit/899f55f8e41654a106a414e93a6f5fd8f3b8bf37
   - Fix subject: Add TP-plan for muse_glimmer and fix dflash for sharded embedding (#47913)
   - File: `src/transformers/generation/candidate_generator.py` (1 matched line(s); example: `noise_embeds = torch.nn.functional.embedding(noise_ids, self.main_model_input_embeddings.weight)`)

25. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47630
   - Fix commit: https://github.com/huggingface/transformers/commit/ba5cb08de01e1b826256005b0cb8367bfdeb2ae0
   - Fix subject: Fix kernel commit and repo paths for ESMFold2 (#48186)
   - File: `src/transformers/integrations/hub_kernels.py` (1 matched line(s); example: `version=1,`)

26. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22415
   - Fix commit: https://github.com/vitejs/vite/commit/efb98cce73f3f89c4f03936ab7741cd5b0636f5c
   - Fix subject: fix: restore, "fix: resolve pnpm .modules.yaml from workspace root instead of cwd (#22757)" (#22825)
   - File: `packages/vite/src/node/server/index.ts` (2 matched line(s); example: `const pnpmModulesYaml = path.join(cwd, 'node_modules', '.modules.yaml')`)

27. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/22909
   - Fix commit: https://github.com/vitejs/vite/commit/a7d56967ef0050a09c0507e63a18164bc7a0d486
   - Fix subject: fix(optimizer): skip patches dir hash for nub lockfile (#23761)
   - File: `packages/vite/src/node/optimizer/index.ts` (1 matched line(s); example: `checkPatchesDir: 'patches',`)

28. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/46434
   - Fix commit: https://github.com/huggingface/transformers/commit/08a7ef05bcf9723cb2e58855afb8dc2c799323ff
   - Fix subject: [CB] Fix seqlens and use TypedDict (#46593)
   - File: `src/transformers/generation/continuous_batching/input_outputs.py` (5 matched line(s); example: `new_tokens = self.output_ids[0, : self.true_batch_size].tolist()`)

29. **langchain-ai/langchain**
   - Pull request: https://github.com/langchain-ai/langchain/pull/39101
   - Fix commit: https://github.com/langchain-ai/langchain/commit/313223347f842274432d8a2968b4be407e2722d8
   - Fix subject: fix(anthropic): preserve empty thinking field in signature_delta streaming (#38765)
   - File: `libs/partners/anthropic/langchain_anthropic/chat_models.py` (1 matched line(s); example: `for k, v in block.items()`)

30. **storybookjs/storybook**
   - Pull request: https://github.com/storybookjs/storybook/pull/34837
   - Fix commit: https://github.com/storybookjs/storybook/commit/b4b68dff83cfb75237061c8154974145742dc8f7
   - Fix subject: Fix review exit remounts, false notifications, and re-entry loop.
   - File: `code/core/src/manager/components/review/review-actions.ts` (7 matched line(s); example: `type ReviewNavEntry,`)
   - File: `code/core/src/manager/components/review/review-navigation.ts` (3 matched line(s); example: `const path =`)
   - (1 more file(s) in the same fix)

31. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10516
   - Fix commit: https://github.com/vitest-dev/vitest/commit/3545fe78fa1feba27169d51d477b37e0850cc33d
   - Fix subject: fix: add handshake timeout to iframe communication (#10656)
   - File: `packages/browser/src/client/tester/tester.ts` (5 matched line(s); example: `const { method, files, context, concurrencyId, workerId } = data`)

32. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/48337
   - Fix commit: https://github.com/huggingface/transformers/commit/23ab86437c7d19451d3de618dcafaac9bc178c74
   - Fix subject: Fix Qwen4-Exp eager attention NaNs with left padding (#49923)
   - File: `src/transformers/models/qwen4_exp/modular_qwen4_exp.py` (4 matched line(s); example: `if attention_mask.is_floating_point():`)

33. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/66608
   - Fix commit: https://github.com/apache/airflow/commit/78b88db5aba7e0eb972680bc503df04e52e42d3a
   - Fix subject: Regenerate UI client and fix deadline alerts with no fixed interval (#70637)
   - File: `airflow-core/src/airflow/ui/src/pages/Run/DeadlineStatusModal.tsx` (3 matched line(s); example: `interval: dayjs.duration(alert.interval, "seconds").humanize(),`)

34. **vitejs/vite**
   - Pull request: https://github.com/vitejs/vite/pull/21580
   - Fix commit: https://github.com/vitejs/vite/commit/f1f90ed4742b3cf453428c7e581a6016a4d47321
   - Fix subject: fix(build): keep `import.meta.url` in preload function as-is (#22839)
   - File: `packages/vite/src/node/plugins/importAnalysisBuild.ts` (1 matched line(s); example: `return new URL(specifier, import.meta.url).href`)

35. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47452
   - Fix commit: https://github.com/huggingface/transformers/commit/9a223f1573cc39eeb95f72c59e9c3ac02ac22208
   - Fix subject: Fix mamba2 family decode and simplify all reshape ops (#47569)
   - File: `src/transformers/models/nemotron_h/modeling_nemotron_h.py` (3 matched line(s); example: `out = self.out_proj(hidden_states)[:, None, ...]`)
   - File: `src/transformers/models/zamba2/modeling_zamba2.py` (3 matched line(s); example: `out = self.out_proj(hidden_states)[:, None, ...]`)

36. **prisma/prisma**
   - Pull request: https://github.com/prisma/prisma/pull/30067
   - Fix commit: https://github.com/prisma/prisma/commit/08bf2290a3e52a8d239f8393bc5996d33e308e5c
   - Fix subject: Fix: groupBy() ignored the chain before it, and couldn't page the groups after it (#30092)
   - File: `packages/3-extensions/sql-orm-client/src/query-plan-aggregate.ts` (1 matched line(s); example: `const columns = new Set<string>();`)

37. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10854
   - Fix commit: https://github.com/vitest-dev/vitest/commit/a57b4d8a320e7ef5fff8e74344553083f41d36b9
   - Fix subject: fix(vm): keep node globals after teardown (fix #11380) (#11681)
   - File: `packages/vitest/src/runtime/workers/vm.ts` (1 matched line(s); example: `const initialContextKeys = captureContextKeys(context)`)

38. **huggingface/transformers**
   - Pull request: https://github.com/huggingface/transformers/pull/47181
   - Fix commit: https://github.com/huggingface/transformers/commit/bd15bc95a89e728bbc1224084eb3b5829428c353
   - Fix subject: Fix Qwen2.5-VL temporal RoPE for fractional video intervals (#48669)
   - File: `src/transformers/models/cosmos3_edge/modeling_cosmos3_edge.py` (4 matched line(s); example: `time_interval: int = 1,`)

39. **apache/airflow**
   - Pull request: https://github.com/apache/airflow/pull/68028
   - Fix commit: https://github.com/apache/airflow/commit/d4a4d853e9d6f32b212d85d514666bd5848927cb
   - Fix subject: Fix duplicate heartbeat-timeout task callbacks (#68008)
   - File: `airflow-core/src/airflow/jobs/scheduler_job_runner.py` (1 matched line(s); example: `select(TI)`)

40. **vitest-dev/vitest**
   - Pull request: https://github.com/vitest-dev/vitest/pull/10731
   - Fix commit: https://github.com/vitest-dev/vitest/commit/b60605ca76c44b699d4d9153a5bd658c360c8dee
   - Fix subject: fix(browser): preserve pre-transform request defaults (#10748)
   - File: `packages/vitest/src/node/plugins/server.ts` (1 matched line(s); example: `preTransformRequests: false,`)
