# Aside prompt: blind check of 40 G2 mutants (g2-check40.csv)

Claude drew these 40 from `g2-pairs.jsonl` (seed 20261207) on 2026-12-07. Claude accepted all of
them; the check is whether a second reader agrees. The preregistered gate is ≥ 90% judged valid.
Paste everything below the line into Aside.

---

You are checking injected bugs for a code-review benchmark. Each item below is a real merged pull
request in which ONE line the pull request added was changed on purpose (a "mutant"). For each item,
open the file at the given commit if you need more context, and decide whether the mutant is a
**valid** injected defect. It is valid only when all three hold:

1. **Changes behaviour.** Some input or state makes the program behave differently. It is *invalid*
   if it only touches a type annotation or type-only code, dead code, a string or comment, or if the
   two versions are equivalent (for example a symmetric comparison, or a value that is overwritten
   before use).
2. **Plausible human mistake.** A developer could realistically write this and a reviewer could miss
   it. It is *invalid* if it is obviously wrong to anyone reading the line: a variable used in its
   own initializer or before it exists, an attribute of something that clearly does not have it,
   `-0` or `+ 0`, a double negation.
3. **In the pull request's own logic.** Not a test, fixture, generated or vendored file.

Answer `valid` or `invalid` with one short reason. Do not look up other labels for these items.

## 1. excalidraw/excalidraw #11630: boundary comparison changed (< and <=, > and >=)

- Pull request: https://github.com/excalidraw/excalidraw/pull/11630
- File at the merge: https://github.com/excalidraw/excalidraw/blob/082b2eeb1eac05cb48cf12fbcfadb5cb1bc5ee0a/packages/element/src/collision.ts#L147
- Line 147, before: `(cachedHit ? cachedThreshold <= threshold : cachedThreshold >= threshold) &&`
- After: `(cachedHit ? cachedThreshold < threshold : cachedThreshold >= threshold) &&`

```
    144    if (
    145      cachedPoint &&
    146      pointsEqual(point, cachedPoint) &&
>   147      (cachedHit ? cachedThreshold <= threshold : cachedThreshold >= threshold) &&
    148      overrideShouldTestInside === cachedOverrideShouldTestInside &&
    149      frameNameBoundsEqual(frameNameBound, cachedFrameNameBound)
    150    ) {
```

## 2. vitest-dev/vitest #10428: a variable replaced by another in-scope variable

- Pull request: https://github.com/vitest-dev/vitest/pull/10428
- File at the merge: https://github.com/vitest-dev/vitest/blob/945d9090e5d7a0387585909956c8cf5d0146f8df/packages/vitest/src/node/config/resolveConfig.ts#L53
- Line 53, before: `return configPath`
- After: `return configFile`

```
     50    for (const configFile of configFiles) {
     51      const configPath = resolve(root, configFile)
     52      if (existsSync(configPath)) {
>    53        return configPath
     54      }
     55    }
     56  }
```

## 3. apache/airflow #68443: boundary comparison changed (< and <=, > and >=)

- Pull request: https://github.com/apache/airflow/pull/68443
- File at the merge: https://github.com/apache/airflow/blob/88a1b329a0ee9c240bd4c9f3facbc5564498de65/airflow-core/src/airflow/api_fastapi/execution_api/routes/task_instances.py#L601
- Line 601, before: `if len(pk) > ID_LEN:`
- After: `if len(pk) >= ID_LEN:`

```
    598              raise InvalidPartitionKeyError(
    599                  f"partition_key in outlet event must not be empty or whitespace-only; got {pk!r}."
    600              )
>   601          if len(pk) > ID_LEN:
    602              raise InvalidPartitionKeyError(
    603                  f"partition_key in outlet event must be at most {ID_LEN} characters; got {len(pk)}."
    604              )
```

## 4. mui/material-ui #48944: constant changed (0 and 1, true and false)

- Pull request: https://github.com/mui/material-ui/pull/48944
- File at the merge: https://github.com/mui/material-ui/blob/f22c95a6af47c96676ca4faca47fd48f1ca4a45a/packages-internal/core-docs/src/AppLayout/layout/AppContainer.tsx#L19
- Line 19, before: `return <StyledAppContainer id="main-content" tabIndex={-1} maxWidth={false} {...props} />;`
- After: `return <StyledAppContainer id="main-content" tabIndex={-1} maxWidth={true} {...props} />;`

```
     16  });
     17  
     18  export function AppContainer(props: React.ComponentProps<typeof Container>) {
>    19    return <StyledAppContainer id="main-content" tabIndex={-1} maxWidth={false} {...props} />;
     20  }
     21  
```

## 5. langchain-ai/langchain #39590: a variable replaced by another in-scope variable

- Pull request: https://github.com/langchain-ai/langchain/pull/39590
- File at the merge: https://github.com/langchain-ai/langchain/blob/a2a9b1bde43621e43cf31f100f7919b235f9f0dc/libs/partners/anthropic/langchain_anthropic/chat_models.py#L2750
- Line 2750, before: `**filtered_output_token_details,`
- After: `**usage_metadata,`

```
   2747      }
   2748      if filtered_output_token_details:
   2749          usage_metadata["output_token_details"] = OutputTokenDetails(
>  2750              **filtered_output_token_details,
   2751          )
   2752  
   2753      return usage_metadata
```

## 6. remix-run/react-router #15278: null/undefined/None guard removed

- Pull request: https://github.com/remix-run/react-router/pull/15278
- File at the merge: https://github.com/remix-run/react-router/blob/40a4364cbe2c0ff80e5417b5507337be5535682d/packages/react-router-dev/vite/vite.ts#L89
- Line 89, before: `if (environment?.build) {`
- After: `if (environment.build) {`

```
     86  export function getUserBuildRollupOptions(
     87    environment: EnvironmentOptions | undefined,
     88  ): BuildEnvironmentOptions["rollupOptions"] | undefined {
>    89    if (environment?.build) {
     90      if ("rollupOptions" in environment.build) {
     91        return environment.build.rollupOptions;
     92      }
```

## 7. apache/airflow #69790: two call arguments swapped

- Pull request: https://github.com/apache/airflow/pull/69790
- File at the merge: https://github.com/apache/airflow/blob/b12df0525d74b0dc017e828b578543f8f86d32b0/airflow-core/src/airflow/api_fastapi/core_api/routes/public/import_error.py#L170
- Line 170, before: `files_with_any_dags = select(DagModel.relative_fileloc, DagModel.bundle_name).distinct().subquery()`
- After: `files_with_any_dags = select(DagModel.bundle_name, DagModel.relative_fileloc).distinct().subquery()`

```
    167      readable_dag_ids = auth_manager.get_authorized_dag_ids(method="GET", user=user)
    168  
    169      # Subquery for files that have any Dags
>   170      files_with_any_dags = select(DagModel.relative_fileloc, DagModel.bundle_name).distinct().subquery()
    171  
    172      # Errors for files with no registered Dag are authorized on ``IMPORT_ERRORS_ALL``,
    173      # scoped to the file's team via its bundle. Filtering here rather than redacting in
```

## 8. remix-run/react-router #15289: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/remix-run/react-router/pull/15289
- File at the merge: https://github.com/remix-run/react-router/blob/053fd6de9a254ae9617fdcef235f0698f6670c24/playground/vite-plugin-cloudflare/app/entry.server.tsx#L34
- Line 34, before: `if ((userAgent && isbot(userAgent)) || routerContext.isSpaMode) {`
- After: `if ((userAgent && isbot(userAgent)) && routerContext.isSpaMode) {`

```
     31  
     32    // Ensure requests from bots and SPA Mode renders wait for all content to load before responding
     33    // https://react.dev/reference/react-dom/server/renderToPipeableStream#waiting-for-all-content-to-load-for-crawlers-and-static-generation
>    34    if ((userAgent && isbot(userAgent)) || routerContext.isSpaMode) {
     35      await body.allReady;
     36    }
     37  
```

## 9. apache/airflow #69278: constant changed (0 and 1, true and false)

- Pull request: https://github.com/apache/airflow/pull/69278
- File at the merge: https://github.com/apache/airflow/blob/34520400a2ca0fba70f5ab9ce7c876108f2e8af8/airflow-core/src/airflow/migrations/versions/0125_3_4_0_drop_span_status_column.py#L62
- Line 62, before: `nullable=False,`
- After: `nullable=True,`

```
     59                          "span_status",
     60                          sa.VARCHAR(length=250),
     61                          server_default=sa.text("'not_started'"),
>    62                          nullable=False,
     63                      )
     64                  )
     65  
```

## 10. apache/airflow #68514: constant changed (0 and 1, true and false)

- Pull request: https://github.com/apache/airflow/pull/68514
- File at the merge: https://github.com/apache/airflow/blob/8e4b7500e55f823770ff77663dd1739e85fd329e/airflow-core/src/airflow/api_fastapi/app.py#L93
- Line 93, before: `exc_info=True,`
- After: `exc_info=False,`

```
     90          log.warning(
     91              "Failed to initialize API server Stats in the API server; metrics emitted through the "
     92              "API server Stats singleton will not be recorded.",
>    93              exc_info=True,
     94          )
     95  
     96  
```

## 11. storybookjs/storybook #35299: null/undefined/None guard removed

- Pull request: https://github.com/storybookjs/storybook/pull/35299
- File at the merge: https://github.com/storybookjs/storybook/blob/d0ef37ec3f69e9ceff6328e9772cc506dd58f995/code/core/src/manager/container/Menu.tsx#L222
- Line 222, before: `global.FEATURES?.menuOnboardingChecklist !== false`
- After: `global.FEATURES.menuOnboardingChecklist !== false`

```
    219          [
    220            about,
    221            ...(global.CONFIG_TYPE === 'DEVELOPMENT' &&
>   222            global.FEATURES?.menuOnboardingChecklist !== false
    223              ? [guide]
    224              : []),
    225            ...(enableShortcuts ? [shortcuts] : []),
```

## 12. vitest-dev/vitest #10659: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/vitest-dev/vitest/pull/10659
- File at the merge: https://github.com/vitest-dev/vitest/blob/40cdc7fd6b9ef68dcaa61e0223d0ac2fd52f442c/packages/vitest/src/node/core.ts#L687
- Line 687, before: `|| this.projects.some(p => !!p.config.sequence.shuffle)`
- After: `&& this.projects.some(p => !!p.config.sequence.shuffle)`

```
    684      // Tests can be shuffled per project, so check projects as well.
    685      const randomized = this.config.sequence.sequencer === RandomSequencer
    686        || !!this.config.sequence.shuffle
>   687        || this.projects.some(p => !!p.config.sequence.shuffle)
    688      return randomized ? this.config.sequence.seed : null
    689    }
    690  
```

## 13. python-poetry/poetry #10949: condition negated

- Pull request: https://github.com/python-poetry/poetry/pull/10949
- File at the merge: https://github.com/python-poetry/poetry/blob/e4f991548b710895d26530148de2e371e76d632f/src/poetry/repositories/link_sources/json.py#L65
- Line 65, before: `if name_and_version:`
- After: `if not (name_and_version):`

```
     62                  continue
     63  
     64              name_and_version = self._link_package_name_and_version(link)
>    65              if name_and_version:
     66                  name, version = name_and_version
     67                  links[name][version].append(link)
     68  
```

## 14. huggingface/transformers #46980: condition negated

- Pull request: https://github.com/huggingface/transformers/pull/46980
- File at the merge: https://github.com/huggingface/transformers/blob/c1e1aa79103f19384ae23e351cd60ff403b180d9/src/transformers/utils/chat_parsing/response_parser.py#L62
- Line 62, before: `if prefix is None:`
- After: `if prefix is not None:`

```
     59  
     60      def __init__(self, response_template: dict | ResponseTemplate, prefix: str | None = None):
     61          self._spec = load_response_template(response_template)
>    62          if prefix is None:
     63              raise ValueError(
     64                  "`ResponseParser`/`parse_response` requires `prefix` (the chat prompt sent to the model before "
     65                  "generation), because chat templates often pre-write part of the assistant message (e.g. an "
```

## 15. huggingface/transformers #46533: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/46533
- File at the merge: https://github.com/huggingface/transformers/blob/26b738911ee6d09d43f7f9c1b8ed6b7af2ca0db6/src/transformers/generation/configuration_utils.py#L1804
- Line 1804, before: `self.default_compile_level = 0`
- After: `self.default_compile_level = 1`

```
   1801                  self.default_compile_level = 3
   1802              else:
   1803                  level_msg = "setting default_compile_level to 0."
>  1804                  self.default_compile_level = 0
   1805              logger.warning(
   1806                  "use_default_compile_configs is deprecated: please use default_compile_level instead. For backwards "
   1807                  f"compatibility, {level_msg}"
```

## 16. huggingface/transformers #47798: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/47798
- File at the merge: https://github.com/huggingface/transformers/blob/838763bf4372a5d0e5643fbd76f88294fb66277f/src/transformers/models/paddleocr_vl/image_processing_paddleocr_vl.py#L184
- Line 184, before: `patches = patches.permute(0, 2, 4, 1, 3, 5)`
- After: `patches = patches.permute(0, 2, 4, 0, 3, 5)`

```
    181          )
    182          # Reorder dimensions to group grid and patch information for subsequent flattening.
    183          # [batch, grid_h, grid_w, channel, patch, patch]
>   184          patches = patches.permute(0, 2, 4, 1, 3, 5)
    185          flatten_patches = (
    186              patches.unsqueeze(4)
    187              .expand(-1, -1, -1, -1, temporal_patch_size, -1, -1)
```

## 17. vitest-dev/vitest #10822: constant changed (0 and 1, true and false)

- Pull request: https://github.com/vitest-dev/vitest/pull/10822
- File at the merge: https://github.com/vitest-dev/vitest/blob/a31f86af738b2979905f6a61eb5d8848d489eed7/packages/vitest/src/node/core.ts#L265
- Line 265, before: `private _restartQueued = false`
- After: `private _restartQueued = true`

```
    262    }
    263  
    264    private _restartPromise?: Promise<void>
>   265    private _restartQueued = false
    266  
    267    // Restarts must not overlap: chokidar regularly delivers several change
    268    // events for one edit, and a restart that starts while another is still
```

## 18. apache/airflow #70685: a variable replaced by another in-scope variable

- Pull request: https://github.com/apache/airflow/pull/70685
- File at the merge: https://github.com/apache/airflow/blob/2b7a0be359cd7bd9da9054aeac6762b14e286762/airflow-core/src/airflow/models/trigger.py#L528
- Line 528, before: `return next_kwargs`
- After: `return next_kwargs_raw`

```
    525  
    526      if not isinstance(next_kwargs, dict):
    527          raise ValueError(f"next_kwargs decoded to {type(next_kwargs).__name__}, expected a dict")
>   528      return next_kwargs
    529  
    530  
    531  def _fail_unresumable_task_instance(
```

## 19. pydantic/pydantic #13483: condition negated

- Pull request: https://github.com/pydantic/pydantic/pull/13483
- File at the merge: https://github.com/pydantic/pydantic/blob/2294b52862478f3ef0fa0afd3cfdc9acba3881b0/pydantic/_internal/_fields.py#L435
- Line 435, before: `if parent_extra_info is not None:`
- After: `if parent_extra_info is None:`

```
    432                  if parent_extra_info is not None:
    433                      break
    434  
>   435          if parent_extra_info is not None:
    436              # As with fields, the only case where substituting the type variables is relevant (i.e. when
    437              # `typevars_map` is not empty) is when a generic class is parameterized:
    438              if typevars_map and parent_extra_info.complete:
```

## 20. huggingface/transformers #48121: a variable replaced by another in-scope variable

- Pull request: https://github.com/huggingface/transformers/pull/48121
- File at the merge: https://github.com/huggingface/transformers/blob/b5416997084e5c4d7c1f585d0fbb5d444ca864b4/utils/check_docstrings.py#L918
- Line 918, before: `potential_files += glob.glob(glob_pattern)`
- After: `autodoc_files_regex += glob.glob(glob_pattern)`

```
    915      potential_files = []
    916      for pattern in autodoc_files_regex:
    917          glob_pattern = os.path.join(PATH_TO_TRANSFORMERS, "models/**", pattern)
>   918          potential_files += glob.glob(glob_pattern)
    919  
    920      matching_files = []
    921      for file_path in potential_files:
```

## 21. remix-run/react-router #15208: condition negated

- Pull request: https://github.com/remix-run/react-router/pull/15208
- File at the merge: https://github.com/remix-run/react-router/blob/da102b5928d2cf0b94cd0abc2895d0939698e7e9/eslint.config.ts#L29
- Line 29, before: `if (!jestPlugin.configs) {`
- After: `if (jestPlugin.configs) {`

```
     26  if (!reactAppTsOverride) {
     27    throw new Error("Could not find the react-app TypeScript override.");
     28  }
>    29  if (!jestPlugin.configs) {
     30    throw new Error("Could not find the jest plugin configs.");
     31  }
     32  
```

## 22. withastro/astro #17250: condition negated

- Pull request: https://github.com/withastro/astro/pull/17250
- File at the merge: https://github.com/withastro/astro/blob/0b30b35f864310bee8485c952d1877e82e2b9b1a/packages/astro/src/core/app/origin-check.ts#L86
- Line 86, before: `if (contentType) {`
- After: `if (!(contentType)) {`

```
     83  }
     84  
     85  export function hasFormLikeHeader(contentType: string | null): boolean {
>    86  	if (contentType) {
     87  		for (const FORM_CONTENT_TYPE of FORM_CONTENT_TYPES) {
     88  			if (contentType.toLowerCase().includes(FORM_CONTENT_TYPE)) {
     89  				return true;
```

## 23. langchain-ai/langchain #36470: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/langchain-ai/langchain/pull/36470
- File at the merge: https://github.com/langchain-ai/langchain/blob/1de100f27835a1a51d4db2a4c1be71a41f892ccc/libs/core/langchain_core/runnables/utils.py#L780
- Line 780, before: `return inspect.iscoroutinefunction(func) or (`
- After: `return inspect.iscoroutinefunction(func) and (`

```
    777      Returns:
    778          `True` if the function is async, `False` otherwise.
    779      """
>   780      return inspect.iscoroutinefunction(func) or (
    781          hasattr(func, "__call__")  # noqa: B004
    782          and inspect.iscoroutinefunction(func.__call__)
    783      )
```

## 24. apache/airflow #71815: boundary comparison changed (< and <=, > and >=)

- Pull request: https://github.com/apache/airflow/pull/71815
- File at the merge: https://github.com/apache/airflow/blob/bcf1dbf41a0593e44398c04b3d2aee7eeabe6ed5/airflow-core/src/airflow/models/dagbag.py#L261
- Line 261, before: `elif cache_size > 0:`
- After: `elif cache_size >= 0:`

```
    258  
    259          if cache_ttl > 0:
    260              self._dags = TTLCache(maxsize=cache_size or math.inf, ttl=cache_ttl)
>   261          elif cache_size > 0:
    262              self._dags = LRUCache(maxsize=cache_size)
    263  
    264          # Configured caches are shared across component threads. cachetools caches need this for
```

## 25. storybookjs/storybook #33593: constant changed (0 and 1, true and false)

- Pull request: https://github.com/storybookjs/storybook/pull/33593
- File at the merge: https://github.com/storybookjs/storybook/blob/263ee68d259313383a41dc23cfc6bf1770f5b558/code/core/src/manager/components/sidebar/Search.tsx#L225
- Line 225, before: `const namePostfix = baseSearchItem.path?.[0] === anchor.title ? '' : ` / ${anchor.title}`;`
- After: `const namePostfix = baseSearchItem.path?.[1] === anchor.title ? '' : ` / ${anchor.title}`;`

```
    222          });
    223  
    224          anchors?.forEach((anchor) => {
>   225            const namePostfix = baseSearchItem.path?.[0] === anchor.title ? '' : ` / ${anchor.title}`;
    226  
    227            list.push({
    228              ...baseSearchItem,
```

## 26. apache/airflow #71919: condition negated

- Pull request: https://github.com/apache/airflow/pull/71919
- File at the merge: https://github.com/apache/airflow/blob/5aeba034521864f2ea27ef1d5f3f15c6abf296b2/airflow-core/src/airflow/api_fastapi/auth/middlewares/team_authorization.py#L105
- Line 105, before: `if authorization and authorization.lower().startswith("bearer "):`
- After: `if not (authorization and authorization.lower().startswith("bearer ")):`

```
    102              return user
    103  
    104          authorization = request.headers.get("Authorization")
>   105          if authorization and authorization.lower().startswith("bearer "):
    106              token_str: str | None = authorization[len("bearer ") :].strip()
    107          else:
    108              token_str = request.cookies.get(COOKIE_NAME_JWT_TOKEN)
```

## 27. langchain-ai/langchain #38189: thrown error replaced by a silent return

- Pull request: https://github.com/langchain-ai/langchain/pull/38189
- File at the merge: https://github.com/langchain-ai/langchain/blob/fc956c86806dbcb52bf0e36da569ff7175017c76/libs/core/langchain_core/_security/_policy.py#L224
- Line 224, before: `raise SSRFBlockedError(msg)`
- After: `return None`

```
    221  
    222      if policy.block_localhost and lower in _LOCALHOST_NAMES:
    223          msg = "localhost address"
>   224          raise SSRFBlockedError(msg)
    225  
    226      if policy.block_cloud_metadata and lower in _CLOUD_METADATA_HOSTNAMES:
    227          msg = "cloud metadata endpoint"
```

## 28. langchain-ai/langchain #39938: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/39938
- File at the merge: https://github.com/langchain-ai/langchain/blob/fd2fbd702bf429f820587584a4e5cdfbe57d5d34/libs/partners/anthropic/langchain_anthropic/_sdk_compat.py#L97
- Line 97, before: `if not unsupported:`
- After: `if unsupported:`

```
     94          The same payload.
     95      """
     96      unsupported = _unsupported_sampling_params()
>    97      if not unsupported:
     98          return payload
     99  
    100      extra_body = payload.get("extra_body")
```

## 29. huggingface/transformers #47642: two call arguments swapped

- Pull request: https://github.com/huggingface/transformers/pull/47642
- File at the merge: https://github.com/huggingface/transformers/blob/6b8369fe9f89312dc4b523c4ad449640bd3e68f3/src/transformers/models/emu3/modeling_emu3.py#L1143
- Line 1143, before: `inv_freq, self.attention_scaling = rope_init_fn(self.config, device)`
- After: `inv_freq, self.attention_scaling = rope_init_fn(device, self.config)`

```
   1140          rope_init_fn: Callable = self.compute_default_rope_parameters
   1141          if self.rope_type != "default":
   1142              rope_init_fn = ROPE_INIT_FUNCTIONS[self.rope_type]
>  1143          inv_freq, self.attention_scaling = rope_init_fn(self.config, device)
   1144  
   1145          self.register_buffer("inv_freq", inv_freq, persistent=False)
   1146          self.register_buffer("original_inv_freq", inv_freq.clone(), persistent=False)
```

## 30. pydantic/pydantic #13515: two call arguments swapped

- Pull request: https://github.com/pydantic/pydantic/pull/13515
- File at the merge: https://github.com/pydantic/pydantic/blob/a54529f06204ecb8f940d2506ff66dd1521917c8/pydantic/_internal/_generics.py#L505
- Line 505, before: `_generic_cache_set(_early_cache_key(parent, typevar_values), type_)`
- After: `_generic_cache_set(_early_cache_key(typevar_values, parent), type_)`

```
    502      """See the docstring of `get_cached_generic_type_early` for more information about why items are cached with
    503      two different keys.
    504      """
>   505      _generic_cache_set(_early_cache_key(parent, typevar_values), type_)
    506      if len(typevar_values) == 1:
    507          _generic_cache_set(_early_cache_key(parent, typevar_values[0]), type_)
    508      if origin and args:
```

## 31. apache/airflow #68592: a variable replaced by another in-scope variable

- Pull request: https://github.com/apache/airflow/pull/68592
- File at the merge: https://github.com/apache/airflow/blob/aee4240161df4e1b6bf04e35a2dd8c468c0c344c/airflow-core/src/airflow/models/dagrun.py#L173
- Line 173, before: `run_type = getattr(dr, "run_type", None)`
- After: `run_type = getattr(attributes, "run_type", None)`

```
    170      run_id = getattr(dr, "run_id", None)
    171      if run_id is not None:
    172          attributes["airflow.dag_run.run_id"] = str(run_id)
>   173      run_type = getattr(dr, "run_type", None)
    174      if run_type is not None:
    175          attributes["airflow.dag_run.run_type"] = str(run_type)
    176      return attributes
```

## 32. langchain-ai/langchain #39809: a variable replaced by another in-scope variable

- Pull request: https://github.com/langchain-ai/langchain/pull/39809
- File at the merge: https://github.com/langchain-ai/langchain/blob/11ab508b3d916e19a14a8e640aa6369841587b43/libs/partners/anthropic/langchain_anthropic/chat_models.py#L113
- Line 113, before: `if gateway_metadata is not None:`
- After: `if headers is not None:`

```
    110      if headers is None:
    111          return
    112      gateway_metadata = _parse_gateway_metadata(headers)
>   113      if gateway_metadata is not None:
    114          generation_info[GATEWAY_METADATA_RESPONSE_KEY] = gateway_metadata
    115  
    116  
```

## 33. withastro/astro #17097: condition negated

- Pull request: https://github.com/withastro/astro/pull/17097
- File at the merge: https://github.com/withastro/astro/blob/5e340d7d81aae72215d56b8c598d350b79ad94a3/packages/astro/src/core/middleware/astro-middleware.ts#L108
- Line 108, before: `if (!state.routeData) {`
- After: `if (state.routeData) {`

```
    105  		// post-check render the 404 page a level up, mirroring
    106  		// `PagesHandler.handleWithErrorFallback`; running user middleware here
    107  		// would throw on the missing route (no component to load).
>   108  		if (!state.routeData) {
    109  			return new Response(null, { status: 404, headers: { [ASTRO_ERROR_HEADER]: 'true' } });
    110  		}
    111  		let nextError: unknown;
```

## 34. vitest-dev/vitest #11053: constant changed (0 and 1, true and false)

- Pull request: https://github.com/vitest-dev/vitest/pull/11053
- File at the merge: https://github.com/vitest-dev/vitest/blob/5f6a5e84a5e8cef301e15ac2e8f8e9837b002ec6/packages/coverage-v8/src/provider.ts#L159
- Line 159, before: `.createAsync(reporter[0] as Parameters<typeof libReport.create>[0], {`
- After: `.createAsync(reporter[1] as Parameters<typeof libReport.create>[0], {`

```
    156      for (const reporter of this.options.reporter) {
    157        // Type assertion required for custom reporters
    158        const reportInstance = await libReport
>   159          .createAsync(reporter[0] as Parameters<typeof libReport.create>[0], {
    160            skipFull: this.options.skipFull,
    161            projectRoot: this.ctx.config.root,
    162            ...reporter[1],
```

## 35. facebook/react #36173: a variable replaced by another in-scope variable

- Pull request: https://github.com/facebook/react/pull/36173
- File at the merge: https://github.com/facebook/react/blob/03e775554a34e1508fcf0e82d13ea8d41ee271d7/compiler/apps/playground/lib/compilation.ts#L69
- Line 69, before: `category,`
- After: `suggestions,`

```
     66      });
     67    }
     68    return new CompilerErrorDetail({
>    69      category,
     70      reason: detail.reason,
     71      description: detail.description,
     72      loc: detail.loc ?? null,
```

## 36. vitest-dev/vitest #10621: condition negated

- Pull request: https://github.com/vitest-dev/vitest/pull/10621
- File at the merge: https://github.com/vitest-dev/vitest/blob/58577290ad65baf7760c07aad82c1489afa227de/packages/vitest/src/node/reporters/junit.ts#L272
- Line 272, before: `if (this.reportFile) {`
- After: `if (!(this.reportFile)) {`

```
    269        this.reportFile = resolve(report.root, 'output.xml')
    270      }
    271  
>   272      if (this.reportFile) {
    273        const fileFd = await fs.open(this.reportFile, 'w+')
    274        this.fileFd = fileFd
    275  
```

## 37. langchain-ai/langchain #39285: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/39285
- File at the merge: https://github.com/langchain-ai/langchain/blob/3579fe93eeb238cf8b3e0c3865d5a894de4f2d10/libs/partners/anthropic/langchain_anthropic/chat_models.py#L1620
- Line 1620, before: `if "betas" in payload:`
- After: `if not ("betas" in payload):`

```
   1617  
   1618      async def _acreate(self, payload: dict) -> Any:
   1619          try:
>  1620              if "betas" in payload:
   1621                  return await self._async_client.beta.messages.create(**payload)
   1622              return await self._async_client.messages.create(**payload)
   1623          except TypeError as e:
```

## 38. remix-run/react-router #15186: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/remix-run/react-router/pull/15186
- File at the merge: https://github.com/remix-run/react-router/blob/09e6020d1950e54f361f7ad00938ecd4dde60929/packages/react-router/lib/rsc/server.rsc.ts#L1443
- Line 1443, before: `let matches = matchRoutes(routes, pathname, basename) || [];`
- After: `let matches = matchRoutes(routes, pathname, basename) && [];`

```
   1440        continue;
   1441      }
   1442      matchedPaths.add(pathname);
>  1443      let matches = matchRoutes(routes, pathname, basename) || [];
   1444      matches.forEach((m, i) => {
   1445        if (patchRouteMatches.get(m.route.id)) {
   1446          return;
```

## 39. vitest-dev/vitest #10190: boundary comparison changed (< and <=, > and >=)

- Pull request: https://github.com/vitest-dev/vitest/pull/10190
- File at the merge: https://github.com/vitest-dev/vitest/blob/13b78d98b5ccc3bd0db3fbd8eb0023c1fab6a7c6/packages/vitest/src/node/coverage.ts#L595
- Line 595, before: `if (uncovered > absoluteThreshold) {`
- After: `if (uncovered >= absoluteThreshold) {`

```
    592          const uncovered = summary.data[thresholdKey].total - summary.data[thresholdKey].covered
    593          const absoluteThreshold = threshold * -1
    594  
>   595          if (uncovered > absoluteThreshold) {
    596            process.exitCode = 1
    597  
    598            let errorMessage = `ERROR: Uncovered ${thresholdKey} (${uncovered}) exceed ${label} threshold (${absoluteThreshold})`
```

## 40. prisma/prisma #30005: null/undefined/None guard removed

- Pull request: https://github.com/prisma/prisma/pull/30005
- File at the merge: https://github.com/prisma/prisma/blob/3dc98cbdd47a342193c0a10ac79cda952a29848e/examples/mongo-blog-leaderboard/prisma.config.ts#L8
- Line 8, before: `connection: process.env['MONGODB_URL'] ?? 'mongodb://localhost:27017/mongo-blog-leaderboard',`
- After: `connection: process.env['MONGODB_URL'],`

```
      5    orm: ormConfig({
      6      contract: './src/contract.prisma',
      7      db: {
>     8        connection: process.env['MONGODB_URL'] ?? 'mongodb://localhost:27017/mongo-blog-leaderboard',
      9      },
     10    }),
     11  });
```

**Answer format.** Reply only with this CSV, 40 rows in order (reason without commas):

```
n,verdict,reason
1,,
2,,
3,,
4,,
5,,
6,,
7,,
8,,
9,,
10,,
11,,
12,,
13,,
14,,
15,,
16,,
17,,
18,,
19,,
20,,
21,,
22,,
23,,
24,,
25,,
26,,
27,,
28,,
29,,
30,,
31,,
32,,
33,,
34,,
35,,
36,,
37,,
38,,
39,,
40,,
```
