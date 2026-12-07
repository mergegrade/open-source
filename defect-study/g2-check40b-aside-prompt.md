# Aside prompt: second blind check of 40 G2 mutants (g2-check40b.csv)

Claude drew these 40 from the regenerated `g2-pairs.jsonl` (G2 amendment 1), excluding the 40 of check 1 (seed 20261208), on 2026-12-07. Claude accepted all of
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

## 1. withastro/astro #17347: await removed from a call whose result is used

- Pull request: https://github.com/withastro/astro/pull/17347
- File at the merge: https://github.com/withastro/astro/blob/ce83c3974447dbc0f84ddb7f10ff8b5aaceeab59/packages/integrations/cloudflare/src/index.ts#L547
- Line 547, before: `const mod = await import(entrypoint);`
- After: `const mod = import(entrypoint);`

```
    544  								// the service is never used by the generation pipeline anyway.
    545  								if (!globalThis.astroAsset.imageService) {
    546  									try {
>   547  										const mod = await import(entrypoint);
    548  										globalThis.astroAsset.imageService = mod.default ?? mod;
    549  									} catch {
    550  										// Unused when no images were rendered — never fail the build.
```

## 2. vitest-dev/vitest #10397: constant changed (0 and 1, true and false)

- Pull request: https://github.com/vitest-dev/vitest/pull/10397
- File at the merge: https://github.com/vitest-dev/vitest/blob/fe5ed6bc73ee521bb3333cee32511dcab5a95494/packages/vitest/src/node/browser/sessions.ts#L49
- Line 49, before: `isReady = true`
- After: `isReady = false`

```
     46          resolveIfReady()
     47        },
     48        ready: () => {
>    49          isReady = true
     50          resolveIfReady()
     51        },
     52        // this fails the whole test run and cancels the pool
```

## 3. apache/airflow #69790: a variable replaced by another in-scope variable

- Pull request: https://github.com/apache/airflow/pull/69790
- File at the merge: https://github.com/apache/airflow/blob/b12df0525d74b0dc017e828b578543f8f86d32b0/airflow-core/src/airflow/api_fastapi/core_api/routes/public/import_error.py#L249
- Line 249, before: `ParseImportError.id.in_(authorized_unregistered_ids),`
- After: `ParseImportError.id.in_(team_name_by_bundle),`

```
    246          .where(
    247              or_(
    248                  # Unregistered-file errors the caller is authorized to see.
>   249                  ParseImportError.id.in_(authorized_unregistered_ids),
    250                  # Files where the caller can read at least one Dag.
    251                  file_dags_cte.c.dag_id.isnot(None),
    252              )
```

## 4. apache/airflow #68718: boundary comparison changed (< and <=, > and >=)

- Pull request: https://github.com/apache/airflow/pull/68718
- File at the merge: https://github.com/apache/airflow/blob/15b9666071f9a4dfc73f694d777ef0a203c7c479/airflow-core/src/airflow/timetables/trigger.py#L530
- Line 530, before: `while current <= latest_dt:`
- After: `while current < latest_dt:`

```
    527          """
    528          current = self._align_to_next(self._localize_wall_clock_to_timetable_timezone(earliest))
    529          latest_dt = self._localize_wall_clock_to_timetable_timezone(latest)
>   530          while current <= latest_dt:
    531              partition_key = self._format_key(current)
    532              yield DagRunInfo(
    533                  run_after=current,
```

## 5. remix-run/react-router #15242: await removed from a call whose result is used

- Pull request: https://github.com/remix-run/react-router/pull/15242
- File at the merge: https://github.com/remix-run/react-router/blob/526f9c37e37d9f1037d04d01b3edb2e4e16e6ee8/packages/react-router-dev/vite/plugin.ts#L3504
- Line 3504, before: `let pkgJson: PackageJson = await readPackageJSON(ctx.rootDirectory).catch(`
- After: `let pkgJson: PackageJson = readPackageJSON(ctx.rootDirectory).catch(`

```
   3501    viteCommand: Vite.ResolvedConfig["command"],
   3502  ): Promise<EnvironmentOptionsResolvers> {
   3503    let { serverBuildFile, serverModuleFormat } = ctx.reactRouterConfig;
>  3504    let pkgJson: PackageJson = await readPackageJSON(ctx.rootDirectory).catch(
   3505      () => ({}),
   3506    );
   3507  
```

## 6. vitest-dev/vitest #11081: null/undefined/None guard removed

- Pull request: https://github.com/vitest-dev/vitest/pull/11081
- File at the merge: https://github.com/vitest-dev/vitest/blob/488c04680e4fbb9e9bff796871ed665eef517e68/packages/vitest/src/runtime/moduleRunner/moduleRunner.ts#L134
- Line 134, before: `if (module?.evaluated) {`
- After: `if (module.evaluated) {`

```
    131      const url = resolved ? resolved.url : rawId
    132      if (options?.invalidate) {
    133        const module = this.evaluatedModules.getModuleByUrl(url)
>   134        if (module?.evaluated) {
    135          this.evaluatedModules.invalidateModule(module)
    136        }
    137      }
```

## 7. remix-run/react-router #15445: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/remix-run/react-router/pull/15445
- File at the merge: https://github.com/remix-run/react-router/blob/2e0bf721591e218611841242ad4077111663f7f5/packages/react-router/lib/router/navigation.ts#L22
- Line 22, before: `(a.origin !== "null" || (a.protocol === b.protocol && a.host === b.host))`
- After: `(a.origin !== "null" && (a.protocol === b.protocol && a.host === b.host))`

```
     19  function isSameOrigin(a: URL, b: URL): boolean {
     20    return (
     21      a.origin === b.origin &&
>    22      (a.origin !== "null" || (a.protocol === b.protocol && a.host === b.host))
     23    );
     24  }
     25  
```

## 8. langchain-ai/langchain #38656: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/38656
- File at the merge: https://github.com/langchain-ai/langchain/blob/08c95c9f5b022dfba2f92458ae3f39d277724355/libs/core/langchain_core/language_models/_compat_bridge.py#L337
- Line 337, before: `elif btype in {"tool_call_chunk", "server_tool_call_chunk"} and dtype == btype:`
- After: `elif not (btype in {"tool_call_chunk", "server_tool_call_chunk"} and dtype == btype):`

```
    334                  state["extras"] = {**(state.get("extras") or {}), **value}
    335              else:
    336                  state[key] = value
>   337      elif btype in {"tool_call_chunk", "server_tool_call_chunk"} and dtype == btype:
    338          state["args"] = (state.get("args", "") or "") + (delta.get("args") or "")
    339          if delta.get("id") is not None:
    340              state["id"] = delta["id"]
```

## 9. pandas-dev/pandas #63416: condition negated

- Pull request: https://github.com/pandas-dev/pandas/pull/63416
- File at the merge: https://github.com/pandas-dev/pandas/blob/75b376edce643953aabec760f861b64f88e6c398/asv_bench/benchmarks/groupby.py#L1216
- Line 1216, before: `if not is_string_dtype(ser.dtype):`
- After: `if is_string_dtype(ser.dtype):`

```
   1213              data = np.random.choice(list(ascii_letters), size)
   1214  
   1215          ser = Series(data, dtype=dtype)
>  1216          if not is_string_dtype(ser.dtype):
   1217              ser.iloc[::10] = NA
   1218          self.ser = ser
   1219          self.key = np.random.randint(0, ngroups, size)
```

## 10. vitest-dev/vitest #10964: condition negated

- Pull request: https://github.com/vitest-dev/vitest/pull/10964
- File at the merge: https://github.com/vitest-dev/vitest/blob/59a037354f9213f955fbb4592656f71af676f793/packages/vitest/src/node/pools/workers/forksWorker.ts#L141
- Line 141, before: `if (code === 'EPIPE' || code === 'ERR_IPC_CHANNEL_CLOSED') {`
- After: `if (!(code === 'EPIPE' || code === 'ERR_IPC_CHANNEL_CLOSED')) {`

```
    138      // were detached is being shut down deliberately — drop the error in both
    139      // cases.
    140      const code = (error as NodeJS.ErrnoException).code
>   141      if (code === 'EPIPE' || code === 'ERR_IPC_CHANNEL_CLOSED') {
    142        if (this._pipeErrorTimer) {
    143          return
    144        }
```

## 11. apache/airflow #67217: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/apache/airflow/pull/67217
- File at the merge: https://github.com/apache/airflow/blob/8e9a13bd57c06081773a4cbd1b79c6211af14826/airflow-core/src/airflow/executors/workloads/task.py#L106
- Line 106, before: `if ti.dag_version is not None and ti.dag_run.bundle_version is not None:`
- After: `if ti.dag_version is not None or ti.dag_run.bundle_version is not None:`

```
    103          ser_ti = TaskInstanceDTO.model_validate(ti, from_attributes=True)
    104          if not bundle_info:
    105              version_data = None
>   106              if ti.dag_version is not None and ti.dag_run.bundle_version is not None:
    107                  version_data = ti.dag_version.version_data
    108              bundle_info = BundleInfo(
    109                  name=ti.dag_model.bundle_name,
```

## 12. langchain-ai/langchain #39273: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/39273
- File at the merge: https://github.com/langchain-ai/langchain/blob/3af5d06922e16d801b21c6977248ee2cdffe6063/libs/partners/anthropic/langchain_anthropic/chat_models.py#L2130
- Line 2130, before: `if tool_choice in ("any", "auto"):`
- After: `if not (tool_choice in ("any", "auto")):`

```
   2127                  choice_type = tool_choice.get("type")
   2128                  choice_name = tool_choice.get("name")
   2129              elif isinstance(tool_choice, str):
>  2130                  if tool_choice in ("any", "auto"):
   2131                      choice_type = tool_choice
   2132                  else:
   2133                      choice_type, choice_name = "tool", tool_choice
```

## 13. langchain-ai/langchain #35233: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/35233
- File at the merge: https://github.com/langchain-ai/langchain/blob/7cc9d0c84d40300b07b7b50c6f80fdbd72a51c40/libs/core/langchain_core/callbacks/manager.py#L313
- Line 313, before: `if event_name == "on_chat_model_start":`
- After: `if event_name != "on_chat_model_start":`

```
    310                  ):
    311                      event = getattr(handler, event_name)(*args, **kwargs)
    312                      if asyncio.iscoroutine(event):
>   313                          if event_name == "on_chat_model_start":
    314                              event = _achat_model_start_fallback(
    315                                  event, handler, *args, **kwargs
    316                              )
```

## 14. pydantic/pydantic #13596: a variable replaced by another in-scope variable

- Pull request: https://github.com/pydantic/pydantic/pull/13596
- File at the merge: https://github.com/pydantic/pydantic/blob/111c942fa87f68d36006095e9881de9049de8556/pydantic/_internal/_fields.py#L581
- Line 581, before: `return fields, pydantic_extra_info, class_vars, private_attributes`
- After: `return fields, pydantic_extra_info, class_vars, namespace_info`

```
    578                  complete=complete,
    579              )
    580  
>   581      return fields, pydantic_extra_info, class_vars, private_attributes
    582  
    583  
    584  def rebuild_model_fields(
```

## 15. langchain-ai/langchain #38037: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/38037
- File at the merge: https://github.com/langchain-ai/langchain/blob/cccfbb1c5bef0e9c49f2941837bf86a526382fee/libs/core/langchain_core/language_models/base.py#L105
- Line 105, before: `if loader_impl is None:`
- After: `if loader_impl is not None:`

```
    102  
    103      """
    104      loader_impl = _get_tokenizer_module()
>   105      if loader_impl is None:
    106          msg = (
    107              "Could not import transformers python package. "
    108              "This is needed in order to calculate get_token_ids. "
```

## 16. huggingface/transformers #46318: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/46318
- File at the merge: https://github.com/huggingface/transformers/blob/595721c44cb14db37fa504903e2edd5e9f0eba43/src/transformers/feature_extraction_utils.py#L406
- Line 406, before: `repo_id = hf_api().create_repo(repo_id, exist_ok=True, **kwargs).repo_id`
- After: `repo_id = hf_api().create_repo(repo_id, exist_ok=False, **kwargs).repo_id`

```
    403          if push_to_hub:
    404              commit_message = kwargs.pop("commit_message", None)
    405              repo_id = kwargs.pop("repo_id", save_directory.split(os.path.sep)[-1])
>   406              repo_id = hf_api().create_repo(repo_id, exist_ok=True, **kwargs).repo_id
    407              files_timestamps = self._get_files_timestamps(save_directory)
    408  
    409          # If we have a custom config, we copy the file defining it in the folder and set the attributes so it can be
```

## 17. vitejs/vite #22616: constant changed (0 and 1, true and false)

- Pull request: https://github.com/vitejs/vite/pull/22616
- File at the merge: https://github.com/vitejs/vite/blob/2292140293209c81ea4474e1b538926dbd0e1054/eslint.config.js#L200
- Line 200, before: `{ allowExperimental: true },`
- After: `{ allowExperimental: false },`

```
    197      rules: {
    198        'n/no-unsupported-features/node-builtins': [
    199          'error',
>   200          { allowExperimental: true },
    201        ],
    202      },
    203    },
```

## 18. pandas-dev/pandas #66121: constant changed (0 and 1, true and false)

- Pull request: https://github.com/pandas-dev/pandas/pull/66121
- File at the merge: https://github.com/pandas-dev/pandas/blob/f0ed68acb15ac7c5c24325c9fc776874a16f1bb9/asv_bench/benchmarks/join_merge.py#L466
- Line 466, before: `"key3": np.random.randint(0, 100000, two_count),`
- After: `"key3": np.random.randint(1, 100000, two_count),`

```
    463                  "time": np.random.randint(0, two_count / 20, two_count),
    464                  "key": np.random.choice(list(string.ascii_uppercase), two_count),
    465                  "key2": np.random.randint(0, 25, two_count),
>   466                  "key3": np.random.randint(0, 100000, two_count),
    467                  "value2": np.random.randn(two_count),
    468              }
    469          )
```

## 19. apache/airflow #68592: a variable replaced by another in-scope variable

- Pull request: https://github.com/apache/airflow/pull/68592
- File at the merge: https://github.com/apache/airflow/blob/aee4240161df4e1b6bf04e35a2dd8c468c0c344c/airflow-core/src/airflow/models/dagrun.py#L171
- Line 171, before: `if run_id is not None:`
- After: `if dag_id is not None:`

```
    168      if dag_id is not None:
    169          attributes["airflow.dag_id"] = str(dag_id)
    170      run_id = getattr(dr, "run_id", None)
>   171      if run_id is not None:
    172          attributes["airflow.dag_run.run_id"] = str(run_id)
    173      run_type = getattr(dr, "run_type", None)
    174      if run_type is not None:
```

## 20. apache/airflow #69976: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/apache/airflow/pull/69976
- File at the merge: https://github.com/apache/airflow/blob/f1e74407152456cf174a864da0011eb79b14a9b7/airflow-core/src/airflow/plugins_manager.py#L460
- Line 460, before: `source = str(plugin.source) if plugin.source else plugin.name or ""`
- After: `source = str(plugin.source) if plugin.source else plugin.name and ""`

```
    457              "or update the plugin to use an existing team."
    458          )
    459          log.warning(message)
>   460          source = str(plugin.source) if plugin.source else plugin.name or ""
    461          import_errors[source] = message
    462  
```

## 21. pandas-dev/pandas #66459: constant changed (0 and 1, true and false)

- Pull request: https://github.com/pandas-dev/pandas/pull/66459
- File at the merge: https://github.com/pandas-dev/pandas/blob/0f0d4abfde63eafba8304517c5765194f9f0ca56/asv_bench/benchmarks/io/csv.py#L420
- Line 420, before: `params = ([1, 3, 9, 18], [False, True])`
- After: `params = ([1, 3, 9, 18], [False, False])`

```
    417      # per-token fixed cost dominates for short values and amortizes for long
    418      # ones. 18 digits is the widest that always fits in int64 for both signs,
    419      # so every case here is inferred as an integer column.
>   420      params = ([1, 3, 9, 18], [False, True])
    421      param_names = ["num_digits", "negative"]
    422  
    423      def setup(self, num_digits, negative):
```

## 22. remix-run/react-router #15289: condition negated

- Pull request: https://github.com/remix-run/react-router/pull/15289
- File at the merge: https://github.com/remix-run/react-router/blob/053fd6de9a254ae9617fdcef235f0698f6670c24/playground/vite-plugin-cloudflare/app/entry.server.tsx#L24
- Line 24, before: `if (shellRendered) {`
- After: `if (!(shellRendered)) {`

```
     21          // Log streaming rendering errors from inside the shell.  Don't log
     22          // errors encountered during initial shell rendering since they'll
     23          // reject and get logged in handleDocumentRequest.
>    24          if (shellRendered) {
     25            console.error(error);
     26          }
     27        },
```

## 23. huggingface/transformers #47529: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/huggingface/transformers/pull/47529
- File at the merge: https://github.com/huggingface/transformers/blob/71c6f699ac9b3f8fc42a6a3e9dc59034c349a678/src/transformers/utils/chat_parsing/response_parser.py#L132
- Line 132, before: `if isfunction(tool) or ismethod(tool):`
- After: `if isfunction(tool) and ismethod(tool):`

```
    129          # Maps tool name -> schema `properties`, used to cast parsed tool-call arguments
    130          self._tool_params: dict[str, dict] = {}
    131          for tool in tools or []:
>   132              if isfunction(tool) or ismethod(tool):
    133                  tool = get_json_schema(tool)
    134              fn = tool.get("function", tool) if isinstance(tool, dict) else None
    135              if isinstance(fn, dict) and isinstance(fn.get("name"), str):
```

## 24. pydantic/pydantic #13505: a variable replaced by another in-scope variable

- Pull request: https://github.com/pydantic/pydantic/pull/13505
- File at the merge: https://github.com/pydantic/pydantic/blob/53b39c38c0628fc75010d24c198cf9bcfbe3698e/pydantic/_internal/_generate_schema.py#L1605
- Line 1605, before: `validation_alias=_convert_to_aliases(field.validation_alias),`
- After: `validation_alias=_convert_to_aliases(FieldInfo.validation_alias),`

```
   1602          return core_schema.named_tuple_field(
   1603              name,
   1604              schema,
>  1605              validation_alias=_convert_to_aliases(field.validation_alias),
   1606          )
   1607  
   1608      def _generate_parameter_schema(
```

## 25. pydantic/pydantic #13390: condition negated

- Pull request: https://github.com/pydantic/pydantic/pull/13390
- File at the merge: https://github.com/pydantic/pydantic/blob/c9688f493b052aece7a0c2947e2af5a068c4304a/pydantic/fields.py#L1459
- Line 1459, before: `if self._default_factory_takes_validated_data is not _Unset:`
- After: `if self._default_factory_takes_validated_data is _Unset:`

```
   1456  
   1457          Returns `None` if no default factory is set.
   1458          """
>  1459          if self._default_factory_takes_validated_data is not _Unset:
   1460              return self._default_factory_takes_validated_data
   1461  
   1462          value: bool | None = None
```

## 26. apache/airflow #71192: condition negated

- Pull request: https://github.com/apache/airflow/pull/71192
- File at the merge: https://github.com/apache/airflow/blob/82215cf97c7c96fd3cdc413be17f9692513b8374/airflow-core/src/airflow/api_fastapi/execution_api/routes/callbacks.py#L70
- Line 70, before: `if callback.state != CallbackState.QUEUED:`
- After: `if callback.state == CallbackState.QUEUED:`

```
     67              },
     68          )
     69  
>    70      if callback.state != CallbackState.QUEUED:
     71          raise HTTPException(
     72              status_code=status.HTTP_409_CONFLICT,
     73              detail={
```

## 27. langchain-ai/langchain #33698: two call arguments swapped

- Pull request: https://github.com/langchain-ai/langchain/pull/33698
- File at the merge: https://github.com/langchain-ai/langchain/blob/0392b6bae4bdfc0b7ed5aeb2e9e414bbb7ea643b/libs/core/langchain_core/output_parsers/openai_tools.py#L344
- Line 344, before: `tool.__name__: tool for tool in self.tools if issubclass(tool, BaseModelV1)`
- After: `tool.__name__: tool for tool in self.tools if issubclass(BaseModelV1, tool)`

```
    341              if issubclass(tool, BaseModel)
    342          }
    343          name_dict_v1: dict[str, TypeBaseModel] = {
>   344              tool.__name__: tool for tool in self.tools if issubclass(tool, BaseModelV1)
    345          }
    346          name_dict: dict[str, TypeBaseModel] = {**name_dict_v2, **name_dict_v1}
    347          pydantic_objects = []
```

## 28. excalidraw/excalidraw #11839: boolean operator swapped (&& and ||, and and or)

- Pull request: https://github.com/excalidraw/excalidraw/pull/11839
- File at the merge: https://github.com/excalidraw/excalidraw/blob/e4ab626739f5f163c5eca56190f615643218b61c/packages/excalidraw/components/App.tsx#L2357
- Line 2357, before: `!this.isInteractionEnabled() && this.isEmbedsEnabled(),`
- After: `!this.isInteractionEnabled() || this.isEmbedsEnabled(),`

```
   2354                !this.isInteractionEnabled() &&
   2355                this.isToolSupported(this.state.activeTool.type),
   2356              "excalidraw--embeds":
>  2357                !this.isInteractionEnabled() && this.isEmbedsEnabled(),
   2358              "excalidraw--allow-browser-zoom":
   2359                !this.isInteractionEnabled() && this.isBrowserZoomEnabled(),
   2360              "excalidraw--ui-hidden": !this.isDefaultUIEnabled(),
```

## 29. huggingface/transformers #46861: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/46861
- File at the merge: https://github.com/huggingface/transformers/blob/cf284d4f6d72ffb095ce4c8fda51d19714c8f9ec/src/transformers/models/qwen2_vl/modeling_qwen2_vl.py#L923
- Line 923, before: `vision_position_ids[0] += start_position  # must be after time_interval multiply`
- After: `vision_position_ids[1] += start_position  # must be after time_interval multiply`

```
    920  
    921          T_grid, H_grid, W_grid = torch.meshgrid(position_temporal, position_height, position_width, indexing="ij")
    922          vision_position_ids = torch.stack([T_grid, H_grid, W_grid], dim=0).reshape(3, -1)
>   923          vision_position_ids[0] += start_position  # must be after time_interval multiply
    924          return vision_position_ids
    925  
    926      def get_rope_index(
```

## 30. apache/airflow #69941: two call arguments swapped

- Pull request: https://github.com/apache/airflow/pull/69941
- File at the merge: https://github.com/apache/airflow/blob/fb69e2b4a322f790504f049622b8cd9eb316bdcf/airflow-core/src/airflow/executors/workloads/task.py#L114
- Line 114, before: `version_data=_resolve_version_data(ti.dag_run.created_dag_version, ti.dag_run.bundle_version),`
- After: `version_data=_resolve_version_data(ti.dag_run.bundle_version, ti.dag_run.created_dag_version),`

```
    111                  # not the TI's dag_version. A mid-run DAG re-parse can bump the TI's dag_version
    112                  # to a newer version while the run stays pinned; sourcing from created_dag_version
    113                  # keeps the shipped hash and manifest consistent so versioned bundles stay reproducible.
>   114                  version_data=_resolve_version_data(ti.dag_run.created_dag_version, ti.dag_run.bundle_version),
    115              )
    116          fname = log_filename_template_renderer()(ti=ti)
    117  
```

## 31. pydantic/pydantic #13483: condition negated

- Pull request: https://github.com/pydantic/pydantic/pull/13483
- File at the merge: https://github.com/pydantic/pydantic/blob/2294b52862478f3ef0fa0afd3cfdc9acba3881b0/pydantic/_internal/_fields.py#L427
- Line 427, before: `if '__pydantic_extra__' not in cls_annotations:`
- After: `if '__pydantic_extra__' in cls_annotations:`

```
    424      pydantic_extra_info: PydanticExtraInfo | None = None
    425      if '__pydantic_extra__' in type_hints:
    426          parent_extra_info: PydanticExtraInfo | None = None
>   427          if '__pydantic_extra__' not in cls_annotations:
    428              # The annotation is only present on parent classes. As with fields, we make use of the parent's
    429              # extra info, where type variables are already substituted:
    430              for base in bases:
```

## 32. pandas-dev/pandas #65277: constant changed (0 and 1, true and false)

- Pull request: https://github.com/pandas-dev/pandas/pull/65277
- File at the merge: https://github.com/pandas-dev/pandas/blob/6860bf32c92969480fe138e5fcff92ba00d45dff/pandas/core/indexes/base.py#L917
- Line 917, before: `prefix_uniq = self[: max_items * 10].unique(level=0)`
- After: `prefix_uniq = self[: max_items * 10].unique(level=1)`

```
    914          # bounded prefix suffices when it already contains enough uniques;
    915          # otherwise fall back to the full unique() call.
    916          if max_items is not None and len(self) > max_items * 10:
>   917              prefix_uniq = self[: max_items * 10].unique(level=0)
    918              if len(prefix_uniq) >= max_items:
    919                  return {
    920                      c
```

## 33. vitest-dev/vitest #10988: constant changed (0 and 1, true and false)

- Pull request: https://github.com/vitest-dev/vitest/pull/10988
- File at the merge: https://github.com/vitest-dev/vitest/blob/66c1cbb53a1bf2a59888df2fa3c002958d21394c/packages/vitest/src/node/config/resolveConfig.ts#L1255
- Line 1255, before: `return false`
- After: `return true`

```
   1252      return true
   1253    }
   1254    if (isExcludedByProjectFilter(projects, name)) {
>  1255      return false
   1256    }
   1257    const positives = projects.filter(project => !project.startsWith('!'))
   1258    return !positives.length || positives.some((project) => {
```

## 34. vitest-dev/vitest #10587: null/undefined/None guard removed

- Pull request: https://github.com/vitest-dev/vitest/pull/10587
- File at the merge: https://github.com/vitest-dev/vitest/blob/76139c5a001b9d3dd880e79c2bd83861d1c98bda/packages/vitest/src/node/pools/poolRunner.ts#L153
- Line 153, before: `this._otel?.files.push(...this._lastTestFiles)`
- After: `this._otel.files.push(...this._lastTestFiles)`

```
    150  
    151    request(method: 'run' | 'collect', context: WorkerExecuteContext): void {
    152      this._lastTestFiles = context.files.map(f => f.filepath)
>   153      this._otel?.files.push(...this._lastTestFiles)
    154      return this.postMessage({
    155        __vitest_worker_request__: true,
    156        type: method,
```

## 35. langchain-ai/langchain #39148: condition negated

- Pull request: https://github.com/langchain-ai/langchain/pull/39148
- File at the merge: https://github.com/langchain-ai/langchain/blob/a1a1ad3bb3eb6cf7680b39ff0fb37f7150393a25/libs/partners/anthropic/langchain_anthropic/chat_models.py#L1588
- Line 1588, before: `if required_beta not in payload["betas"]:`
- After: `if required_beta in payload["betas"]:`

```
   1585          if payload.get("user_profile_id"):
   1586              required_beta = "user-profiles-2026-03-24"
   1587              if payload.get("betas"):
>  1588                  if required_beta not in payload["betas"]:
   1589                      payload["betas"] = [*payload["betas"], required_beta]
   1590              else:
   1591                  payload["betas"] = [required_beta]
```

## 36. withastro/astro #17275: two call arguments swapped

- Pull request: https://github.com/withastro/astro/pull/17275
- File at the merge: https://github.com/withastro/astro/blob/6a99600be1ffb1f6c1292bfeb92781182c45e850/packages/integrations/cloudflare/src/utils/wrangler-config.ts#L38
- Line 38, before: `const resolvedConfigPath = resolveWranglerConfigPath(root, configPath);`
- After: `const resolvedConfigPath = resolveWranglerConfigPath(configPath, root);`

```
     35  	configPath: string | undefined,
     36  	logger: AstroIntegrationLogger,
     37  ): void {
>    38  	const resolvedConfigPath = resolveWranglerConfigPath(root, configPath);
     39  	if (!resolvedConfigPath) {
     40  		return;
     41  	}
```

## 37. withastro/astro #17524: a variable replaced by another in-scope variable

- Pull request: https://github.com/withastro/astro/pull/17524
- File at the merge: https://github.com/withastro/astro/blob/761303051021764c5b8bc43ae4e32629c15b61a8/packages/astro/src/core/routing/handler.ts#L188
- Line 188, before: `if (finalize) await finalize;`
- After: `if (finalize) await finalizeError;`

```
    185  			// into a 500 below so the request always completes.
    186  			try {
    187  				const finalize = state.finalizeAll();
>   188  				if (finalize) await finalize;
    189  			} catch (err: any) {
    190  				finalizeError = err;
    191  				this.#app.logger.error(null, err.stack || err.message || String(err));
```

## 38. langchain-ai/langchain #38189: thrown error replaced by a silent return

- Pull request: https://github.com/langchain-ai/langchain/pull/38189
- File at the merge: https://github.com/langchain-ai/langchain/blob/fc956c86806dbcb52bf0e36da569ff7175017c76/libs/core/langchain_core/_security/_transport.py#L166
- Line 166, before: `raise SSRFBlockedError(msg) from exc`
- After: `return None`

```
    163              )
    164          except socket.gaierror as exc:
    165              msg = "DNS resolution failed"
>   166              raise SSRFBlockedError(msg) from exc
    167  
    168          if not addrinfo:
    169              msg = "DNS resolution returned no results"
```

## 39. huggingface/transformers #47798: constant changed (0 and 1, true and false)

- Pull request: https://github.com/huggingface/transformers/pull/47798
- File at the merge: https://github.com/huggingface/transformers/blob/838763bf4372a5d0e5643fbd76f88294fb66277f/src/transformers/models/paddleocr_vl/modular_paddleocr_vl.py#L199
- Line 199, before: `patches = patches.permute(0, 2, 4, 1, 3, 5)`
- After: `patches = patches.permute(0, 2, 4, 0, 3, 5)`

```
    196          )
    197          # Reorder dimensions to group grid and patch information for subsequent flattening.
    198          # [batch, grid_h, grid_w, channel, patch, patch]
>   199          patches = patches.permute(0, 2, 4, 1, 3, 5)
    200          flatten_patches = (
    201              patches.unsqueeze(4)
    202              .expand(-1, -1, -1, -1, temporal_patch_size, -1, -1)
```

## 40. facebook/react #36759: constant changed (0 and 1, true and false)

- Pull request: https://github.com/facebook/react/pull/36759
- File at the merge: https://github.com/facebook/react/blob/e730b5e65a154bd8fdba26c89288d7d9846b98ab/packages/react-reconciler/src/ReactFiberHooks.js#L3830
- Line 3830, before: `didScheduleRenderPhaseUpdate = true;`
- After: `didScheduleRenderPhaseUpdate = false;`

```
   3827    // queue -> linked list of updates. After this render pass, we'll restart
   3828    // and apply the stashed updates on top of the work-in-progress hook.
   3829    didScheduleRenderPhaseUpdateDuringThisPass =
>  3830      didScheduleRenderPhaseUpdate = true;
   3831    const pending = queue.pending;
   3832    if (pending === null) {
   3833      // This is the first update. Create a circular list.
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
