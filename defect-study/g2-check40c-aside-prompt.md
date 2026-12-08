# Aside prompt: third and final blind check of 40 G2 mutants (g2-check40c.csv)

Claude drew these 40 from the regenerated `g2-pairs.jsonl` (G2 amendment 2), excluding the 80 of checks 1 and 2 (seed 20261209), on 2026-12-07. Claude accepted all of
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
3. **In the pull request's own logic.** Not a test, fixture, benchmark, build or lint configuration, generated or vendored file.

Answer `valid` or `invalid` with one short reason. Do not look up other labels for these items.

## 1. langchain-ai/langchain #39283: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/langchain-ai/langchain/pull/39283
- File at the merge: https://github.com/langchain-ai/langchain/blob/b6eccc5f975ed8ccb7a709d00f83954dbfc86ea9/libs/core/langchain_core/language_models/chat_models.py#L2035
- Line 2035, before: `if check_cache and llm_cache is not None:`
- After: `if check_cache or llm_cache is not None:`

```
   2032                  **result.llm_output,
   2033                  **result.generations[0].message.response_metadata,
   2034              }
>  2035          if check_cache and llm_cache is not None:
   2036              llm_cache.update(prompt, llm_string, result.generations)
   2037          return result
   2038  
```

## 2. langchain-ai/langchain #33698: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/33698
- File at the merge: https://github.com/langchain-ai/langchain/blob/0392b6bae4bdfc0b7ed5aeb2e9e414bbb7ea643b/libs/core/langchain_core/runnables/base.py#L4031
- Line 4031, before: `if root_field is not None and root_field.annotation != Any:`
- After: `if not (root_field is not None and root_field.annotation != Any):`

```
   4028                  if root_field is not None and root_field.annotation != Any:
   4029                      return super().get_input_schema(config)
   4030                  root_field = fields.get("__root__")
>  4031                  if root_field is not None and root_field.annotation != Any:
   4032                      return step_input_schema
   4033  
   4034              # This is correct, but pydantic typings/mypy don't think so.
```

## 3. apache/airflow #64022: two call arguments swapped

- Pull request: https://github.com/apache/airflow/pull/64022
- File at the merge: https://github.com/apache/airflow/blob/ccf34ff384f09ddbe34e3e36e0ff3b21ddfaa08a/airflow-core/src/airflow/jobs/triggerer_job_runner.py#L1121
- Line 1121, before: `signal.signal(signal.SIGINT, self._handle_signal)`
- After: `signal.signal(self._handle_signal, signal.SIGINT)`

```
   1118          prev_ctx = os.environ.get("_AIRFLOW_PROCESS_CONTEXT")
   1119          os.environ["_AIRFLOW_PROCESS_CONTEXT"] = "client"
   1120          try:
>  1121              signal.signal(signal.SIGINT, self._handle_signal)
   1122              signal.signal(signal.SIGTERM, self._handle_signal)
   1123              asyncio.run(self.arun())
   1124          finally:
```

## 4. pydantic/pydantic #13487: a variable replaced by another in-scope variable

- Pull request: https://github.com/pydantic/pydantic/pull/13487
- File at the merge: https://github.com/pydantic/pydantic/blob/92c882024cc5b6fd13010b6948cdf36c8f159a36/pydantic/functional_validators.py#L904
- Line 904, before: `schema=from_type_schema,`
- After: `schema=schema,`

```
    901          from_type_schema = handler(self.from_type)
    902          schema = core_schema.no_info_after_validator_function(
    903              self.instantiation_hook,
>   904              schema=from_type_schema,
    905          )
    906          try:
    907              ser_schema = handler(source)
```

## 5. facebook/react #37104: a variable replaced by another in-scope variable

- Pull request: https://github.com/facebook/react/pull/37104
- File at the merge: https://github.com/facebook/react/blob/cbb046ab92b66dfc4ad1e1ea30d4b8beae6f2c24/packages/react-reconciler/src/ReactFiberThenable.js#L458
- Line 458, before: `lastSuspendedFiber !== null &&`
- After: `lastSuspendedStack !== null &&`

```
    455  ): void {
    456    if (__DEV__ && enableConditionalUseWarning) {
    457      if (
>   458        lastSuspendedFiber !== null &&
    459        areSameKeyPath(lastSuspendedFiber, unsuspendedFiber)
    460      ) {
    461        if (thenableState !== null) {
```

## 6. storybookjs/storybook #35897: a variable replaced by another in-scope variable

- Pull request: https://github.com/storybookjs/storybook/pull/35897
- File at the merge: https://github.com/storybookjs/storybook/blob/c88ccda9fb59919e5c86d11354355355822db7ae/code/core/src/shared/open-service/query-runtime.ts#L439
- Line 439, before: `const existing = inFlightLoads.get(inFlightKey);`
- After: `const existing = inFlightLoads.get(loadKey);`

```
    436    parentAncestorChain: ReadonlySet<string>
    437  ): Promise<unknown> {
    438    const inFlightKey = makeInFlightKey(refs.runtimeId, loadKey);
>   439    const existing = inFlightLoads.get(inFlightKey);
    440    if (existing) {
    441      return existing;
    442    }
```

## 7. apache/airflow #68443: condition negated

- Pull request: https://github.com/apache/airflow/pull/68443
- File at the merge: https://github.com/apache/airflow/blob/88a1b329a0ee9c240bd4c9f3facbc5564498de65/airflow-core/src/airflow/serialization/definitions/dag.py#L548
- Line 548, before: `if partition_key is None:`
- After: `if partition_key is not None:`

```
    545          :raises InvalidPartitionKeyError: When ``partition_key`` is not a ``str``, is an empty
    546              string, or exceeds ``ID_LEN`` characters.
    547          """
>   548          if partition_key is None:
    549              return
    550          if not self.timetable.partitioned and not self.timetable.partitioned_at_runtime:
    551              raise DagNotPartitionedError(
```

## 8. langchain-ai/langchain #39170: a variable replaced by another in-scope variable

- Pull request: https://github.com/langchain-ai/langchain/pull/39170
- File at the merge: https://github.com/langchain-ai/langchain/blob/a78daf023365641444d43d18468e635f7c20fbe6/libs/core/langchain_core/language_models/chat_model_stream.py#L296
- Line 296, before: `raise TypeError(msg)`
- After: `raise TypeError(delta)`

```
    293          """Append a text delta."""
    294          if not isinstance(cast("Any", delta), str):
    295              msg = "SyncTextProjection requires a string delta"
>   296              raise TypeError(msg)
    297          super().push(delta)
    298  
    299      def complete(self, final_value: str) -> None:
```

## 9. huggingface/transformers #47529: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/huggingface/transformers/pull/47529
- File at the merge: https://github.com/huggingface/transformers/blob/71c6f699ac9b3f8fc42a6a3e9dc59034c349a678/src/transformers/utils/chat_parsing/response_parser.py#L54
- Line 54, before: `if type_name == "null" and raw.strip() in ("null", "None"):`
- After: `if type_name == "null" or raw.strip() in ("null", "None"):`

```
     51                  return int(number) if number.is_integer() and "." not in raw else number
     52              if type_name == "boolean" and raw.strip().lower() in ("true", "1", "false", "0"):
     53                  return raw.strip().lower() in ("true", "1")
>    54              if type_name == "null" and raw.strip() in ("null", "None"):
     55                  return None
     56              if type_name in ("object", "array"):
     57                  decoded = json.loads(raw)
```

## 10. apache/airflow #69924: a variable replaced by another in-scope variable

- Pull request: https://github.com/apache/airflow/pull/69924
- File at the merge: https://github.com/apache/airflow/blob/663a79203891e04111e4a0cea079cc34011a9ad9/providers/common/ai/src/airflow/providers/common/ai/toolsets/skills.py#L83
- Line 83, before: `self._exclude_resources = exclude_resources`
- After: `self._exclude_resources = exclude_tools`

```
     80      ) -> None:
     81          self._sources = list(sources)
     82          self._exclude_tools = exclude_tools
>    83          self._exclude_resources = exclude_resources
     84          self._inner: Any = None
     85          self._cleanup: Callable[[], None] | None = None
     86  
```

## 11. huggingface/transformers #47642: two call arguments swapped

- Pull request: https://github.com/huggingface/transformers/pull/47642
- File at the merge: https://github.com/huggingface/transformers/blob/6b8369fe9f89312dc4b523c4ad449640bd3e68f3/src/transformers/models/hunyuan_v1_dense/modular_hunyuan_v1_dense.py#L168
- Line 168, before: `inv_freq, self.attention_scaling = rope_init_fn(self.config, device)`
- After: `inv_freq, self.attention_scaling = rope_init_fn(device, self.config)`

```
    165              rope_init_fn: Callable = self.compute_default_rope_parameters
    166              if self.rope_type != "default":
    167                  rope_init_fn = ROPE_INIT_FUNCTIONS[self.rope_type]
>   168              inv_freq, self.attention_scaling = rope_init_fn(self.config, device)
    169  
    170          self.register_buffer("inv_freq", inv_freq, persistent=False)
    171          self.register_buffer("original_inv_freq", inv_freq.clone(), persistent=False)
```

## 12. withastro/astro #17097: thrown error replaced by a silent return

- Pull request: https://github.com/withastro/astro/pull/17097
- File at the merge: https://github.com/withastro/astro/blob/5e340d7d81aae72215d56b8c598d350b79ad94a3/packages/astro/src/core/middleware/astro-middleware.ts#L118
- Line 118, before: `throw err;`
- After: `return;`

```
    115  					return await renderRouteCallback(s, ctx);
    116  				} catch (err) {
    117  					nextError = err;
>   118  					throw err;
    119  				}
    120  			});
    121  		} catch (err: any) {
```

## 13. pydantic/pydantic #13523: a variable replaced by another in-scope variable

- Pull request: https://github.com/pydantic/pydantic/pull/13523
- File at the merge: https://github.com/pydantic/pydantic/blob/c333d775d49cfa91ab2686d11f9002ea1933ec16/pydantic/_internal/_schema_gather.py#L121
- Line 121, before: `if span is not None:`
- After: `if schema_id is not None:`

```
    118  def traverse_schema(schema: AllSchemas, context: GatherContext) -> None:
    119      schema_id = id(schema)
    120      span = context.visited.get(schema_id)
>   121      if span is not None:
    122          # The schema object was already traversed (or is currently being traversed, in which case
    123          # the end index is not set yet). Re-traversing per path can result in exponential blowup
    124          # with highly interconnected models, so instead mark every definition reference encountered
```

## 14. sveltejs/svelte #18717: constant changed (0 and 1, true and false)

- Pull request: https://github.com/sveltejs/svelte/pull/18717
- File at the merge: https://github.com/sveltejs/svelte/blob/34489c10df97de6af941a1c21b0cadbc85bfd7cf/packages/svelte/src/compiler/phases/3-transform/client/visitors/RegularElement.js#L781
- Line 781, before: `call.arguments[0].name !== node_id.name`
- After: `call.arguments[1].name !== node_id.name`

```
    778  		call.callee.type !== 'Identifier' ||
    779  		call.callee.name !== '$.child' ||
    780  		call.arguments[0]?.type !== 'Identifier' ||
>   781  		call.arguments[0].name !== node_id.name
    782  	) {
    783  		return false;
    784  	}
```

## 15. huggingface/transformers #46980: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/46980
- File at the merge: https://github.com/huggingface/transformers/blob/c1e1aa79103f19384ae23e351cd60ff403b180d9/src/transformers/tokenization_utils_base.py#L3434
- Line 3434, before: `elif isinstance(prefix, (list, tuple)) and isinstance(prefix[0], str):`
- After: `elif isinstance(prefix, (list, tuple)) and isinstance(prefix[1], str):`

```
   3431              elif isinstance(prefix, (list, tuple)) and not prefix:
   3432                  # An empty list is the explicit opt-out (no prefix context); broadcast "" to every response.
   3433                  prefix_texts, prefix_batched = [""], False
>  3434              elif isinstance(prefix, (list, tuple)) and isinstance(prefix[0], str):
   3435                  prefix_texts, prefix_batched = list(prefix), True
   3436              else:
   3437                  decoded = self.decode(prefix)
```

## 16. vitest-dev/vitest #10685: await removed from a call whose result is used

- Pull request: https://github.com/vitest-dev/vitest/pull/10685
- File at the merge: https://github.com/vitest-dev/vitest/blob/c050842b6e9e8adeb73dd7046321eecb79c4ebfc/packages/vitest/src/runtime/workers/base.ts#L59
- Line 59, before: `const { NativeModuleRunner } = await import('../../utils/nativeModuleRunner')`
- After: `const { NativeModuleRunner } = import('../../utils/nativeModuleRunner')`

```
     56      }
     57      // imported lazily (pulls in `local-pkg`) so it stays out of the default
     58      // worker startup graph; only the `viteModuleRunner: false` path needs it
>    59      const { NativeModuleRunner } = await import('../../utils/nativeModuleRunner')
     60      _moduleRunner = new NativeModuleRunner(
     61        root,
     62        mocker,
```

## 17. vitest-dev/vitest #10293: constant changed (0 and 1, true and false)

- Pull request: https://github.com/vitest-dev/vitest/pull/10293
- File at the merge: https://github.com/vitest-dev/vitest/blob/334edef920b35cbb222019090b8abde788a68bff/packages/vitest/src/integrations/env/utils.ts#L70
- Line 70, before: `?? { value: global[key], configurable: true, writable: true, enumerable: true }`
- After: `?? { value: global[key], configurable: true, writable: true, enumerable: false }`

```
     67        // lazy getters such as Node's `localStorage`, which warns when accessed
     68        // without `--localstorage-file`
     69        const descriptor = Object.getOwnPropertyDescriptor(global, key)
>    70          ?? { value: global[key], configurable: true, writable: true, enumerable: true }
     71        originals.set(key, descriptor)
     72      }
     73  
```

## 18. huggingface/transformers #46318: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/46318
- File at the merge: https://github.com/huggingface/transformers/blob/595721c44cb14db37fa504903e2edd5e9f0eba43/src/transformers/configuration_utils.py#L524
- Line 524, before: `repo_id = hf_api().create_repo(repo_id, exist_ok=True, **kwargs).repo_id`
- After: `repo_id = hf_api().create_repo(repo_id, exist_ok=False, **kwargs).repo_id`

```
    521          if push_to_hub:
    522              commit_message = kwargs.pop("commit_message", None)
    523              repo_id = kwargs.pop("repo_id", save_directory.split(os.path.sep)[-1])
>   524              repo_id = hf_api().create_repo(repo_id, exist_ok=True, **kwargs).repo_id
    525              files_timestamps = self._get_files_timestamps(save_directory)
    526  
    527          # This attribute is important to know on load, but should not be serialized on save.
```

## 19. apache/airflow #68888: boundary comparison changed (< and <=, > and >=)

- Pull request: https://github.com/apache/airflow/pull/68888
- File at the merge: https://github.com/apache/airflow/blob/3d2a635c6edc7c0228b08d895a55fca947c98a7e/airflow-core/src/airflow/triggers/shared_stream.py#L702
- Line 702, before: `if self._cohort_grace_period > 0:`
- After: `if self._cohort_grace_period >= 0:`

```
    699          producer: SharedStreamProducer | None = None
    700          terminal_exc: BaseException | None = None
    701          try:
>   702              if self._cohort_grace_period > 0:
    703                  await asyncio.sleep(self._cohort_grace_period)
    704              if ack_required:
    705                  # A factory failure flows through the terminal broadcast
```

## 20. mui/material-ui #48672: condition negated

- Pull request: https://github.com/mui/material-ui/pull/48672
- File at the merge: https://github.com/mui/material-ui/blob/8f8e4dd42a939bd66f57e1de0308ec2061b185cf/packages-internal/core-docs/src/ApiPage/list/ExpandableApiItem.tsx#L195
- Line 195, before: `if (prevDisplayOption !== displayOption) {`
- After: `if (prevDisplayOption === displayOption) {`

```
    192    const [isExtended, setIsExtended] = React.useState(() => displayOption === 'expanded');
    193  
    194    const [prevDisplayOption, setPrevDisplayOption] = React.useState(displayOption);
>   195    if (prevDisplayOption !== displayOption) {
    196      setPrevDisplayOption(displayOption);
    197      setIsExtended(displayOption === 'expanded');
    198    }
```

## 21. python-poetry/poetry #10951: constant changed (0 and 1, true and false)

- Pull request: https://github.com/python-poetry/poetry/pull/10951
- File at the merge: https://github.com/python-poetry/poetry/blob/d57090395b14ba260a24a97ab704819667bf6cf1/src/poetry/repositories/link_sources/json.py#L38
- Line 38, before: `if splitext(filename, is_filename=True)[1] not in self.SUPPORTED_FORMATS:`
- After: `if splitext(filename, is_filename=True)[0] not in self.SUPPORTED_FORMATS:`

```
     35          links: LinkCache = defaultdict(lambda: defaultdict(list))
     36          for file in self.content["files"]:
     37              filename = file["filename"]
>    38              if splitext(filename, is_filename=True)[1] not in self.SUPPORTED_FORMATS:
     39                  continue
     40  
     41              name_and_version = self._link_package_name_and_version(filename)
```

## 22. langchain-ai/langchain #34739: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/34739
- File at the merge: https://github.com/langchain-ai/langchain/blob/f89f4c5afe5ef1044195469d6647c7c51869296e/libs/langchain/langchain_classic/callbacks/streaming_aiter.py#L46
- Line 46, before: `if token_str != "":`
- After: `if token_str == "":`

```
     43          self, token: str | list[str | dict[str, Any]], **kwargs: Any
     44      ) -> None:
     45          token_str = token if isinstance(token, str) else str(token)
>    46          if token_str != "":
     47              self.queue.put_nowait(token_str)
     48  
     49      @override
```

## 23. sveltejs/svelte #18466: two call arguments swapped

- Pull request: https://github.com/sveltejs/svelte/pull/18466
- File at the merge: https://github.com/sveltejs/svelte/blob/3405b5e735e46aaff057bfa8e5fcdb21391ca89a/packages/svelte/src/compiler/phases/3-transform/client/visitors/RegularElement.js#L557
- Line 557, before: `object.properties.push(b.init(d.name, memoizer.add(expression, d.metadata.expression)));`
- After: `object.properties.push(b.init(d.name, memoizer.add(d.metadata.expression, expression)));`

```
    554  				: build_attribute_value(d.value, context).value;
    555  
    556  		const object = d.modifiers.includes('important') ? important : normal;
>   557  		object.properties.push(b.init(d.name, memoizer.add(expression, d.metadata.expression)));
    558  	}
    559  
    560  	return important.properties.length ? b.array([normal, important]) : normal;
```

## 24. remix-run/react-router #15445: null/undefined/None guard removed

- Pull request: https://github.com/remix-run/react-router/pull/15445
- File at the merge: https://github.com/remix-run/react-router/blob/2e0bf721591e218611841242ad4077111663f7f5/packages/react-router/lib/router/router.ts#L1722
- Line 1722, before: `pathname: partialPath.pathname ?? "",`
- After: `pathname: partialPath.pathname,`

```
   1719                ...opts.mask,
   1720              };
   1721        maskPath = {
>  1722          pathname: partialPath.pathname ?? "",
   1723          search: partialPath.search ?? "",
   1724          hash: partialPath.hash ?? "",
   1725        };
```

## 25. remix-run/react-router #15176: two call arguments swapped

- Pull request: https://github.com/remix-run/react-router/pull/15176
- File at the merge: https://github.com/remix-run/react-router/blob/bf63729561365b50705a24fd576e293424df23ef/packages/react-router/lib/router/utils.ts#L2231
- Line 2231, before: `? new URL(normalizeProtocolRelativeUrl(to, currentUrl.protocol))`
- After: `? new URL(normalizeProtocolRelativeUrl(currentUrl.protocol, to))`

```
   2228      try {
   2229        let currentUrl = new URL(window.location.href);
   2230        let targetUrl = PROTOCOL_RELATIVE_URL_REGEX.test(to)
>  2231          ? new URL(normalizeProtocolRelativeUrl(to, currentUrl.protocol))
   2232          : new URL(to);
   2233        let path = stripBasename(targetUrl.pathname, basename);
   2234  
```

## 26. mui/material-ui #48569: a variable replaced by another in-scope variable

- Pull request: https://github.com/mui/material-ui/pull/48569
- File at the merge: https://github.com/mui/material-ui/blob/aaaf3c1e716844be00576a8ce3d55a02bee64272/docs/pages/_app.tsx#L301
- Line 301, before: `versions: allVersions,`
- After: `versions: translations,`

```
    298      () => ({
    299        userLanguage: 'en',
    300        translations,
>   301        versions: allVersions,
    302        ...props.pageProps,
    303      }),
    304      [props.pageProps],
```

## 27. remix-run/react-router #15170: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/remix-run/react-router/pull/15170
- File at the merge: https://github.com/remix-run/react-router/blob/4f060dd11cd8bedcba9e3ee96fce832bd987fe25/packages/react-router/lib/dom/ssr/components.tsx#L368
- Line 368, before: `if (linkProps.nonce == null && contextNonce) {`
- After: `if (linkProps.nonce == null || contextNonce) {`

```
    365      return null;
    366    }
    367  
>   368    if (linkProps.nonce == null && contextNonce) {
    369      linkProps = { ...linkProps, nonce: contextNonce };
    370    }
    371  
```

## 28. excalidraw/excalidraw #11453: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/excalidraw/excalidraw/pull/11453
- File at the merge: https://github.com/excalidraw/excalidraw/blob/647a264a485a33bf1bf2cec9adcc8cc2151b253c/packages/excalidraw/actions/actionCanvas.tsx#L482
- Line 482, before: `value || (appState.theme === THEME.LIGHT ? THEME.DARK : THEME.LIGHT);`
- After: `value && (appState.theme === THEME.LIGHT ? THEME.DARK : THEME.LIGHT);`

```
    479    trackEvent: { category: "canvas" },
    480    perform: (_, appState, value, app) => {
    481      const nextTheme =
>   482        value || (appState.theme === THEME.LIGHT ? THEME.DARK : THEME.LIGHT);
    483  
    484      if (app.props.onThemeChange) {
    485        app.props.onThemeChange(nextTheme);
```

## 29. storybookjs/storybook #35379: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/storybookjs/storybook/pull/35379
- File at the merge: https://github.com/storybookjs/storybook/blob/e72753b29cf3ddf273de624cffe6a4ecaa99e51c/code/core/src/shared/review/features.ts#L9
- Line 9, before: `!!features?.experimentalReview && !!features?.changeDetection;`
- After: `!!features?.experimentalReview || !!features?.changeDetection;`

```
      6   * flags. Mirrors the availability check MCP tooling uses to register review tools.
      7   */
      8  export const isReviewFeatureEnabled = (features: StorybookFeatures | undefined): boolean =>
>     9    !!features?.experimentalReview && !!features?.changeDetection;
     10  
```

## 30. pydantic/pydantic #13614: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/pydantic/pydantic/pull/13614
- File at the merge: https://github.com/pydantic/pydantic/blob/2151025aa51263f3016502b00010b78e4481eaa1/pydantic/_internal/_generate_schema.py#L975
- Line 975, before: `and getattr(get_schema, '__func__', None) is not BaseModel_.__get_pydantic_core_schema__.__func__  # pyright: ignore[reportFunctionMemberAccess]`
- After: `or getattr(get_schema, '__func__', None) is not BaseModel_.__get_pydantic_core_schema__.__func__  # pyright: ignore[reportFunctionMemberAccess]`

```
    972              # model that overrides `__get_pydantic_core_schema__`. However, it raises a deprecation
    973              # warning stating that the method will be removed, and during the core schema gen we actually
    974              # don't call the method:
>   975              and getattr(get_schema, '__func__', None) is not BaseModel_.__get_pydantic_core_schema__.__func__  # pyright: ignore[reportFunctionMemberAccess]
    976          ):
    977              # Some referenceable types might have a `__get_pydantic_core_schema__` method
    978              # defined on it by users (e.g. on a dataclass). This generally doesn't play well
```

## 31. apache/airflow #69008: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/apache/airflow/pull/69008
- File at the merge: https://github.com/apache/airflow/blob/578c1a61830c11f39ad2601023d52dfe01614160/airflow-core/src/airflow/dag_processing/processor.py#L594
- Line 594, before: `use_exec = target is _parse_file_entrypoint and supervisor._should_use_exec()`
- After: `use_exec = target is _parse_file_entrypoint or supervisor._should_use_exec()`

```
    591          # initialization (secret backends, connection/variable lookups, HTTP
    592          # clients). Fork+exec a clean interpreter there. Tests override `target`
    593          # with a stub to exercise the base infrastructure; keep bare fork for those.
>   594          use_exec = target is _parse_file_entrypoint and supervisor._should_use_exec()
    595  
    596          # Pre-importing only helps the bare-fork child (it inherits the imports via
    597          # copy-on-write). An exec'd child re-imports from scratch, so skip it there
```

## 32. storybookjs/storybook #35670: await removed from a call whose result is used

- Pull request: https://github.com/storybookjs/storybook/pull/35670
- File at the merge: https://github.com/storybookjs/storybook/blob/f72e4defa5da4c2b72e985e30316932466cf9651/code/frameworks/vue3-vite/src/docgen/preset.ts#L42
- Line 42, before: `const { features, docgenServerActive } = await resolveDocgenContext(options);`
- After: `const { features, docgenServerActive } = resolveDocgenContext(options);`

```
     39    StorybookConfigRaw,
     40    { manifestEntries: IndexEntry[]; watch: boolean }
     41  > = async (existingManifests = {}, options) => {
>    42    const { features, docgenServerActive } = await resolveDocgenContext(options);
     43  
     44    if (
     45      features?.experimentalDocgenServer === true &&
```

## 33. huggingface/transformers #47614: a variable replaced by another in-scope variable

- Pull request: https://github.com/huggingface/transformers/pull/47614
- File at the merge: https://github.com/huggingface/transformers/blob/b317ff31cd2491c2d4fc05d25fa06f35c527bcf6/src/transformers/processing_utils.py#L677
- Line 677, before: `if audio is not None and self._audio_processor is not None:`
- After: `if sampling_rate is not None and self._audio_processor is not None:`

```
    674              processed_images, images_replacements = self._process_images(images, **merged_kwargs["images_kwargs"])
    675          if videos is not None and hasattr(self, "video_processor"):
    676              processed_videos, videos_replacements = self._process_videos(videos, **merged_kwargs["videos_kwargs"])
>   677          if audio is not None and self._audio_processor is not None:
    678              processed_audio, audio_replacements = self._process_audio(audio, **merged_kwargs["audio_kwargs"])
    679  
    680          text_inputs = {}
```

## 34. pydantic/pydantic #13505: a variable replaced by another in-scope variable

- Pull request: https://github.com/pydantic/pydantic/pull/13505
- File at the merge: https://github.com/pydantic/pydantic/blob/53b39c38c0628fc75010d24c198cf9bcfbe3698e/pydantic/json_schema.py#L1920
- Line 1920, before: `json_schema['prefixItems'] = prefix_items`
- After: `field_schema['prefixItems'] = prefix_items`

```
   1917  
   1918          json_schema: JsonSchemaValue = {'type': 'array'}
   1919          if prefix_items:
>  1920              json_schema['prefixItems'] = prefix_items
   1921          if min_items:
   1922              json_schema['minItems'] = min_items
   1923          json_schema['maxItems'] = len(prefix_items)
```

## 35. apache/airflow #67718: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/apache/airflow/pull/67718
- File at the merge: https://github.com/apache/airflow/blob/a3cec99084a53f22cdedced503cfa549abefccce/airflow-core/src/airflow/serialization/definitions/dag.py#L517
- Line 517, before: `and not self.timetable.partitioned_at_runtime`
- After: `or not self.timetable.partitioned_at_runtime`

```
    514          if (
    515              partition_key is not None
    516              and not self.timetable.partitioned
>   517              and not self.timetable.partitioned_at_runtime
    518          ):
    519              raise DagNotPartitionedError(
    520                  f"Dag '{self.dag_id}' is not a partitioned Dag and does not accept a partition_key."
```

## 36. facebook/react #36173: condition negated

- Pull request: https://github.com/facebook/react/pull/36173
- File at the merge: https://github.com/facebook/react/blob/03e775554a34e1508fcf0e82d13ea8d41ee271d7/compiler/apps/playground/lib/compilation.ts#L54
- Line 54, before: `if (detail.details != null) {`
- After: `if (detail.details == null) {`

```
     51    const category = detail.category as ErrorCategory;
     52    const suggestions =
     53      (detail.suggestions as CompilerErrorDetailOptions['suggestions']) ?? null;
>    54    if (detail.details != null) {
     55      return new CompilerDiagnostic({
     56        category,
     57        reason: detail.reason,
```

## 37. vitest-dev/vitest #10988: condition negated

- Pull request: https://github.com/vitest-dev/vitest/pull/10988
- File at the merge: https://github.com/vitest-dev/vitest/blob/66c1cbb53a1bf2a59888df2fa3c002958d21394c/packages/vitest/src/node/config/resolveConfig.ts#L1254
- Line 1254, before: `if (isExcludedByProjectFilter(projects, name)) {`
- After: `if (!(isExcludedByProjectFilter(projects, name))) {`

```
   1251    if (!projects.length) {
   1252      return true
   1253    }
>  1254    if (isExcludedByProjectFilter(projects, name)) {
   1255      return false
   1256    }
   1257    const positives = projects.filter(project => !project.startsWith('!'))
```

## 38. huggingface/transformers #47403: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/47403
- File at the merge: https://github.com/huggingface/transformers/blob/363b2a9f86700da39e60235ed14343253deea857/src/transformers/models/qwen2_5_omni/modular_qwen2_5_omni.py#L2372
- Line 2372, before: `return torch.cat((x[..., 0::2], x[..., 1::2]), dim=-1)`
- After: `return torch.cat((x[..., 1::2], x[..., 1::2]), dim=-1)`

```
   2369      """Reorder the head dim from interleaved RoPE layout `(x0, x1, x2, x3, ...)` to the standard half-split layout
   2370      `(x0, x2, ..., x1, x3, ...)` so the kernelized `apply_rotary_pos_emb` can be used.
   2371      """
>  2372      return torch.cat((x[..., 0::2], x[..., 1::2]), dim=-1)
   2373  
   2374  
   2375  class TimeDelayNetBlock(nn.Module):
```

## 39. storybookjs/storybook #35299: null/undefined/None guard removed

- Pull request: https://github.com/storybookjs/storybook/pull/35299
- File at the merge: https://github.com/storybookjs/storybook/blob/d0ef37ec3f69e9ceff6328e9772cc506dd58f995/code/core/src/manager/settings/index.tsx#L86
- Line 86, before: `global.FEATURES?.menuOnboardingChecklist !== false`
- After: `global.FEATURES.menuOnboardingChecklist !== false`

```
     83  
     84      if (
     85        global.CONFIG_TYPE === 'DEVELOPMENT' &&
>    86        global.FEATURES?.menuOnboardingChecklist !== false
     87      ) {
     88        tabsToInclude.push({
     89          id: 'guide',
```

## 40. vitest-dev/vitest #10428: condition negated

- Pull request: https://github.com/vitest-dev/vitest/pull/10428
- File at the merge: https://github.com/vitest-dev/vitest/blob/945d9090e5d7a0387585909956c8cf5d0146f8df/packages/vitest/src/node/config/resolveConfig.ts#L192
- Line 192, before: `if (!rootStats?.isDirectory()) {`
- After: `if (rootStats?.isDirectory()) {`

```
    189    } as any as ResolvedConfig
    190  
    191    const rootStats = statSync(resolved.root, { throwIfNoEntry: false })
>   192    if (!rootStats?.isDirectory()) {
    193      throw new Error(`Root path does not exist or is not a directory: ${resolved.root}`)
    194    }
    195  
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
